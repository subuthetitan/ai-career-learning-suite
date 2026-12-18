# Resume & Projects (module doc)

Files: `backend/app/resume/parser.py` (pure), `backend/app/routers/resume.py`, `frontend/src/modules/resume/index.tsx`; tables `resume_profiles`, `resume_projects`.

- **Upload**: PDF only (extension + content-type + `%PDF-` header), <= 5 MB, <= 8 pages, non-encrypted, text PDFs only. Parsed with pypdf from memory; the file is never written to disk. Nothing is stored by `/parse`; the user approves fields which are saved via `PUT /profile`.
- **Extraction** is heuristic and offline: section headers, vocabulary matching (languages/technologies), bullet grouping for projects, date regex for experience. Contact details are deliberately not extracted. It is approximate; the UI makes the user edit before saving.
- **AI refinement** only in live mode and only after an explicit consent dialog showing the exact text; `POST /refine` refuses without `consent:true`, returns 409 offline, and sends exactly the submitted text (tested with a fake provider). Results are suggestions merged into the review form, not saved automatically.
- **Questions** (`GET /api/resume/questions?project_id=&type=project|resume&limit=`): offline templates filled from the user's fields (name, technologies, responsibilities, challenges, results). Result/challenge questions appear only if the user entered those fields, so no achievement is invented. Each item: `id, type, question, category, skill_ids (valid taxonomy ids), difficulty 1-3, intent, project`. For IC-A's engine (resume-based / project-based).
- **Privacy**: `DELETE /api/resume/profile` removes all saved resume data and projects.
