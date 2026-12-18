"""Hybrid retriever: sentence-transformers (all-MiniLM-L6-v2) + ChromaDB when available, always with a
BM25 keyword retriever. If the embedding model cannot be loaded the system falls back to BM25 only and
reports this honestly in `status()`."""
from __future__ import annotations

import math
import re
import threading
from collections import Counter

from .. import config, db

STOP = set("""a an the of and or to in on for with by from at as is are was were be been being it its this that these those
what which who whom how why when where do does did can could should would will shall may might must about into than then
so such not no yes if else i you he she we they them his her our your their me my explain describe define tell give
between difference use used using work works""".split())


def tokenize(text: str) -> list[str]:
    toks = re.findall(r"[a-z0-9]+(?:\.[0-9]+)*", text.lower())
    out = []
    for t in toks:
        if t in STOP or len(t) < 2:
            continue
        for suf in ("ing", "es", "ed", "s"):
            if len(t) > len(suf) + 3 and t.endswith(suf):
                t = t[: -len(suf)]
                break
        out.append(t)
    return out


class _BM25:
    def __init__(self, docs: list[list[str]], k1=1.4, b=0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.N = len(docs)
        self.avg = (sum(len(d) for d in docs) / self.N) if self.N else 0
        df: Counter = Counter()
        for d in docs:
            df.update(set(d))
        self.idf = {t: math.log(1 + (self.N - n + 0.5) / (n + 0.5)) for t, n in df.items()}
        self.tf = [Counter(d) for d in docs]

    def score(self, q: list[str], i: int) -> float:
        d, tf = self.docs[i], self.tf[i]
        s = 0.0
        for t in q:
            f = tf.get(t, 0)
            if f:
                s += self.idf.get(t, 0) * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / (self.avg or 1)))
        return s


class Retriever:
    def __init__(self):
        self._embedder = None
        self._embed_error: str | None = None
        self._tried = False
        self._chroma = None
        self._coll = None
        self._bm: dict[str, tuple[int, _BM25, list[dict]]] = {}
        self._lock = threading.RLock()

    # ------------------------------------------------------------ embeddings
    def _load_embedder(self):
        with self._lock:
            if self._tried:
                return self._embedder
            self._tried = True
            if config.DISABLE_EMBEDDINGS:
                self._embed_error = "disabled by SYNAPSE_DISABLE_EMBEDDINGS=1"
                return None
            try:
                from sentence_transformers import SentenceTransformer
                self._embedder = SentenceTransformer(config.EMBED_MODEL)
            except Exception as e:  # noqa: BLE001 - any failure means fallback
                self._embed_error = f"{type(e).__name__}: {str(e)[:160]}"
                self._embedder = None
            return self._embedder

    def embed(self, texts: list[str]):
        m = self._load_embedder()
        if m is None:
            return None
        return m.encode(texts, normalize_embeddings=True, show_progress_bar=False, batch_size=32)

    def status(self) -> dict:
        m = self._embedder if self._tried else None
        return {
            "method": "semantic+keyword" if m else ("keyword-bm25-fallback" if self._tried else "not-yet-loaded"),
            "embedding_model": config.EMBED_MODEL if m else None,
            "fallback_reason": self._embed_error,
            "vector_store": "chromadb (persistent)" if m else "none (BM25 over SQLite)",
        }

    @property
    def semantic(self) -> bool:
        return self._load_embedder() is not None

    # ------------------------------------------------------------ chroma
    def _collection(self):
        if self._coll is None:
            import chromadb
            from chromadb.config import Settings
            self._chroma = chromadb.PersistentClient(path=str(config.CHROMA_DIR), settings=Settings(anonymized_telemetry=False))
            self._coll = self._chroma.get_or_create_collection("synapse_chunks", metadata={"hnsw:space": "cosine"},
                                                               embedding_function=None)
        return self._coll

    def reset_store(self):
        with self._lock:
            try:
                if self._chroma is not None:
                    self._chroma.delete_collection("synapse_chunks")
            except Exception:  # noqa: BLE001
                pass
            self._coll = None

    def ensure_embedded(self, subject_id: str) -> int:
        """Embed any chunk of the subject that is not yet in ChromaDB (idempotent upsert, no duplicates)."""
        if not self.semantic:
            return 0
        with self._lock:
            rows = db.q("SELECT id, text, doc_id, page, subject_id, source FROM chunks WHERE subject_id=?", (subject_id,))
            if not rows:
                return 0
            coll = self._collection()
            have = set()
            ids = [r["id"] for r in rows]
            for i in range(0, len(ids), 500):
                have.update(coll.get(ids=ids[i:i + 500], include=[])["ids"])
            todo = [r for r in rows if r["id"] not in have]
            for i in range(0, len(todo), 64):
                batch = todo[i:i + 64]
                vecs = self.embed([r["text"] for r in batch])
                coll.upsert(ids=[r["id"] for r in batch], embeddings=[v.tolist() for v in vecs],
                            documents=[r["text"] for r in batch],
                            metadatas=[{"subject_id": r["subject_id"], "doc_id": r["doc_id"], "page": r["page"] or 0,
                                        "source": r["source"]} for r in batch])
            return len(todo)

    def delete_doc(self, doc_id: str):
        self._bm.clear()
        if self._tried and self._embedder is None:
            return
        try:
            ids = [r["id"] for r in db.q("SELECT id FROM chunks WHERE doc_id=?", (doc_id,))]
            if ids and (self._coll is not None or (config.CHROMA_DIR / "chroma.sqlite3").exists()):
                self._collection().delete(ids=ids)
        except Exception:  # noqa: BLE001 - store cleanup must not block deletion
            pass

    def invalidate(self):
        self._bm.clear()

    # ------------------------------------------------------------ bm25
    def _bm25(self, subject_id: str):
        n = db.q1("SELECT COUNT(*) c FROM chunks WHERE subject_id=?", (subject_id,))["c"]
        cached = self._bm.get(subject_id)
        if cached and cached[0] == n:
            return cached[1], cached[2]
        rows = db.q("SELECT * FROM chunks WHERE subject_id=?", (subject_id,))
        bm = _BM25([tokenize((r["heading"] or "") + " " + r["text"]) for r in rows])
        self._bm[subject_id] = (n, bm, rows)
        return bm, rows

    # ------------------------------------------------------------ search
    def search(self, subject_id: str, query: str, k: int = 5, source: str = "all") -> dict:
        """source: 'user' | 'builtin' | 'all'. Returns hits with real scores and a relevance flag."""
        qt = tokenize(query)
        bm, rows = self._bm25(subject_id)
        if not rows or not qt:
            return {"hits": [], "method": self.status()["method"], "relevant": False}
        raw = [bm.score(qt, i) for i in range(len(rows))]
        mx = max(raw) or 1.0
        qset = set(qt)
        cand: dict[str, dict] = {}
        for i, r in enumerate(rows):
            if source != "all" and r["source"] != source:
                continue
            if raw[i] <= 0:
                continue
            toks = set(bm.docs[i])
            cov = len(qset & toks) / len(qset)
            cand[r["id"]] = {**r, "bm25": raw[i], "bm25_norm": raw[i] / mx, "coverage": cov, "semantic": None}
        method = "keyword-bm25-fallback"
        if self.semantic:
            try:
                self.ensure_embedded(subject_id)
                qv = self.embed([query])[0].tolist()
                where = {"subject_id": subject_id} if source == "all" else {"$and": [{"subject_id": subject_id}, {"source": source}]}
                res = self._collection().query(query_embeddings=[qv], n_results=min(max(k * 3, 10), len(rows)), where=where)
                id2row = {r["id"]: r for r in rows}
                for cid, dist in zip(res["ids"][0], res["distances"][0]):
                    sim = 1 - float(dist)
                    if cid in cand:
                        cand[cid]["semantic"] = sim
                    elif cid in id2row:
                        r = id2row[cid]
                        cand[cid] = {**r, "bm25": 0.0, "bm25_norm": 0.0, "coverage": 0.0, "semantic": sim}
                method = "semantic+keyword"
            except Exception as e:  # noqa: BLE001
                self._embed_error = f"query failed: {type(e).__name__}"
        hits = []
        for c in cand.values():
            sem = c["semantic"] if c["semantic"] is not None else 0.0
            score = (0.65 * sem + 0.35 * c["bm25_norm"]) if method == "semantic+keyword" else c["bm25_norm"]
            hits.append({**c, "score": round(score, 4), "semantic": None if c["semantic"] is None else round(c["semantic"], 4)})
        hits.sort(key=lambda h: h["score"], reverse=True)
        hits = hits[:k]
        if method == "semantic+keyword":
            relevant = any((h["semantic"] or 0) >= 0.38 or h["coverage"] >= 0.6 for h in hits)
        else:
            relevant = any(h["coverage"] >= 0.5 for h in hits)
        for h in hits:
            h["snippet"] = h["text"][:300] + ("..." if len(h["text"]) > 300 else "")
        return {"hits": hits, "method": method, "relevant": bool(relevant)}


retriever = Retriever()
