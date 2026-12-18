"""Document ingestion: validation, safe storage, text extraction with page numbers, chunking."""
from __future__ import annotations

import hashlib
import io
import re
import uuid
from pathlib import Path

from .. import config, db
from . import knowledge
from .retrieval import retriever


class IngestError(ValueError):
    pass


def safe_name(name: str) -> str:
    name = Path(name or "upload").name
    name = re.sub(r"[^\w.\- ]", "_", name).strip(" .")
    return name[:120] or "upload"


def extract(data: bytes, ext: str) -> list[dict]:
    """Return a list of {page, heading, text} blocks."""
    if ext == ".pdf":
        from pypdf import PdfReader
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise IngestError("Encrypted PDFs are not supported")
            pages = [{"page": i + 1, "text": (p.extract_text() or "")} for i, p in enumerate(reader.pages[:400])]
        except IngestError:
            raise
        except Exception as e:  # noqa: BLE001
            raise IngestError("Could not read this PDF (corrupt or unsupported)") from e
        if not any(p["text"].strip() for p in pages):
            raise IngestError("The PDF has no extractable text (scanned images need OCR, which is not included)")
        return pages
    if ext in (".txt", ".md"):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = data.decode("latin-1")
        # pseudo-pages: split on form feed, otherwise treat as a single page
        parts = text.split("\f") if "\f" in text else [text]
        return [{"page": i + 1, "text": p} for i, p in enumerate(parts) if p.strip()]
    if ext == ".docx":
        try:
            import docx
            d = docx.Document(io.BytesIO(data))
        except Exception as e:  # noqa: BLE001
            raise IngestError("Could not read this DOCX file") from e
        lines = []
        for p in d.paragraphs:
            if p.style is not None and p.style.name.lower().startswith("heading"):
                lines.append("# " + p.text)
            else:
                lines.append(p.text)
        return [{"page": 1, "text": "\n".join(lines)}]
    raise IngestError(f"Unsupported file type {ext}")


def _heading(line: str) -> str | None:
    s = line.strip()
    if re.match(r"^#{1,4}\s+\S", s):
        return s.lstrip("# ").strip()[:80]
    if re.match(r"^(\d+(\.\d+)*[.)]?\s+)[A-Z][^.!?]{2,70}$", s):
        return s[:80]
    if 3 < len(s) < 60 and s.isupper() and not s.endswith("."):
        return s.title()
    return None


def chunk_pages(pages: list[dict], target: int = 800, overlap: int = 120) -> list[dict]:
    chunks: list[dict] = []
    heading = None
    for pg in pages:
        buf = ""
        buf_head = heading
        paras = [p for p in re.split(r"\n\s*\n|\r\n\s*\r\n", pg["text"]) if p.strip()]
        for para in paras:
            lines = para.strip().splitlines()
            h = _heading(lines[0]) if lines else None
            if h:
                if buf.strip():
                    chunks.append({"page": pg["page"], "heading": buf_head, "text": buf.strip()})
                    buf = ""
                heading = buf_head = h
                para = "\n".join(lines[1:]) if len(lines) > 1 else ""
                if not para.strip():
                    continue
            para = re.sub(r"\s+", " ", para).strip()
            while len(para) > target * 1.5:  # split long paragraphs on sentence boundary
                cut = para.rfind(". ", 0, target) + 1 or target
                if buf:
                    buf += " "
                buf += para[:cut]
                chunks.append({"page": pg["page"], "heading": buf_head, "text": buf.strip()})
                buf = para[max(0, cut - overlap):cut][-overlap:] if overlap else ""
                para = para[cut:].strip()
            if len(buf) + len(para) > target and buf.strip():
                chunks.append({"page": pg["page"], "heading": buf_head, "text": buf.strip()})
                buf = buf[-overlap:] if overlap else ""
            buf = (buf + " " + para).strip()
        if buf.strip():
            chunks.append({"page": pg["page"], "heading": buf_head, "text": buf.strip()})
    return [c for c in chunks if len(c["text"]) > 25]


def add_document(subject_id: str, filename: str, data: bytes) -> dict:
    if not db.q1("SELECT 1 FROM subjects WHERE id=?", (subject_id,)):
        raise IngestError("Unknown subject")
    fname = safe_name(filename)
    ext = Path(fname).suffix.lower()
    if ext not in config.ALLOWED_EXT:
        raise IngestError(f"File type {ext or '(none)'} is not allowed. Use PDF, TXT, MD or DOCX.")
    if not data:
        raise IngestError("The file is empty")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise IngestError(f"File is larger than {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
    if ext == ".pdf" and not data.startswith(b"%PDF"):
        raise IngestError("This file is not a valid PDF")
    sha = hashlib.sha256(data).hexdigest()
    dup = db.q1("SELECT * FROM documents WHERE subject_id=? AND sha256=?", (subject_id, sha))
    if dup:
        dup["duplicate"] = True
        return dup
    pages = extract(data, ext)
    chunks = chunk_pages(pages)
    if not chunks:
        raise IngestError("No usable text found in the file")
    did = "d" + uuid.uuid4().hex[:10]
    stored = f"{did}{ext}"
    (config.UPLOAD_DIR / stored).write_bytes(data)
    with db.tx() as c:
        c.execute("INSERT INTO documents(id,subject_id,filename,stored_name,ext,size,pages,chunk_count,sha256,status,indexer,created) "
                  "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                  (did, subject_id, fname, stored, ext, len(data), len(pages), len(chunks), sha, "indexed", "pending", db.now()))
        for i, ch in enumerate(chunks):
            c.execute("INSERT INTO chunks(id,subject_id,doc_id,doc_name,page,idx,heading,text,source) VALUES(?,?,?,?,?,?,?,?,'user')",
                      (f"{did}:{i}", subject_id, did, fname, ch["page"], i, ch["heading"], ch["text"]))
    retriever.invalidate()
    method = "keyword-bm25"
    try:
        if retriever.semantic:
            retriever.ensure_embedded(subject_id)
            method = "semantic (all-MiniLM-L6-v2) + keyword"
    except Exception:  # noqa: BLE001 - indexing must not fail the upload
        method = "keyword-bm25 (embedding failed)"
    db.x("UPDATE documents SET indexer=? WHERE id=?", (method, did))
    if not db.q1("SELECT builtin FROM subjects WHERE id=?", (subject_id,))["builtin"]:
        knowledge.derive_topics(subject_id)
    return db.q1("SELECT * FROM documents WHERE id=?", (did,)) | {"duplicate": False}


def list_documents(subject_id: str) -> list[dict]:
    return db.q("SELECT id, subject_id, filename, ext, size, pages, chunk_count, status, indexer, created FROM documents "
                "WHERE subject_id=? ORDER BY created DESC", (subject_id,))


def delete_document(doc_id: str) -> bool:
    d = db.q1("SELECT * FROM documents WHERE id=?", (doc_id,))
    if not d:
        return False
    retriever.delete_doc(doc_id)
    db.x("DELETE FROM chunks WHERE doc_id=?", (doc_id,))
    db.x("DELETE FROM documents WHERE id=?", (doc_id,))
    p = (config.UPLOAD_DIR / (d["stored_name"] or "")).resolve()
    if p.is_file() and config.UPLOAD_DIR.resolve() in p.parents:
        p.unlink()
    retriever.invalidate()
    return True


def reindex_document(doc_id: str) -> dict | None:
    d = db.q1("SELECT * FROM documents WHERE id=?", (doc_id,))
    if not d:
        return None
    p = (config.UPLOAD_DIR / (d["stored_name"] or "")).resolve()
    if not p.is_file() or config.UPLOAD_DIR.resolve() not in p.parents:
        raise IngestError("Stored file is missing; re-upload the document")
    data = p.read_bytes()
    retriever.delete_doc(doc_id)
    chunks = chunk_pages(extract(data, d["ext"]))
    with db.tx() as c:
        c.execute("DELETE FROM chunks WHERE doc_id=?", (doc_id,))
        for i, ch in enumerate(chunks):
            c.execute("INSERT INTO chunks(id,subject_id,doc_id,doc_name,page,idx,heading,text,source) VALUES(?,?,?,?,?,?,?,?,'user')",
                      (f"{doc_id}:{i}", d["subject_id"], doc_id, d["filename"], ch["page"], i, ch["heading"], ch["text"]))
        c.execute("UPDATE documents SET chunk_count=? WHERE id=?", (len(chunks), doc_id))
    retriever.invalidate()
    method = "keyword-bm25"
    if retriever.semantic:
        retriever.ensure_embedded(d["subject_id"])
        method = "semantic (all-MiniLM-L6-v2) + keyword"
    db.x("UPDATE documents SET indexer=? WHERE id=?", (method, doc_id))
    return db.q1("SELECT * FROM documents WHERE id=?", (doc_id,))
