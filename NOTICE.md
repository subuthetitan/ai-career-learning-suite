# Third-party notices

This project is MIT licensed (see `LICENSE`). It depends on the following third-party software, which is
installed from public package registries by `SETUP.bat` and is **not** redistributed in this repository.
Each package remains under its own licence; consult the package metadata for the exact text.

## Python (backend)
| Package | Licence |
|---|---|
| FastAPI, Starlette, Pydantic, uvicorn, httpx, python-multipart | MIT / BSD-3-Clause |
| LangGraph | MIT |
| ChromaDB | Apache-2.0 |
| sentence-transformers | Apache-2.0 |
| PyTorch (installed as a dependency of sentence-transformers) | BSD-3-Clause |
| pypdf, python-docx, reportlab, python-frontmatter, markdown-it-py | BSD / MIT |
| networkx (tests only, if installed) | BSD-3-Clause |
| pytest, Playwright (tests) | MIT / Apache-2.0 |

## JavaScript (frontend)
| Package | Licence |
|---|---|
| React, React DOM, React Router | MIT |
| Vite, Tailwind CSS, TypeScript | MIT / Apache-2.0 |
| three.js, @react-three/fiber, @react-three/drei | MIT |
| React Flow (reactflow) | MIT |
| Monaco Editor, @monaco-editor/react | MIT |
| Recharts, framer-motion, lucide-react, react-markdown, jsPDF, html-to-image | MIT |

## Fonts (self-hosted through @fontsource, bundled into the built UI)
Inter, JetBrains Mono, Space Grotesk, Fraunces, Figtree and Source Serif 4 are licensed under the SIL Open Font License 1.1.

## Models and data
* `sentence-transformers/all-MiniLM-L6-v2` (Apache-2.0), downloaded from Hugging Face at first use into the git-ignored `learning-assistant/.cache/`.
* No third-party datasets are included. Interview questions, coding problems, library topics, Computer Networks notes and the question bank were written for this project. The demo learner and demo student histories are synthetic.

## Reference material
The faculty reference repositories named in the assignment brief could not be accessed while building this project. No code was copied from them.
