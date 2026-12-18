# Code execution security (Coding Arena)

**Honest summary: this is local-demo-grade isolation for the owner's own machine, not production sandboxing. Do not expose the API beyond localhost.**

Each Run/Submit spawns a fresh OS process (`backend/app/coding/sandbox.py`):

| Layer | Python | JavaScript |
|---|---|---|
| Process | separate process, own temp working dir (deleted afterwards), launched with `-I -S -B` (isolated mode, no site-packages, no user site, no env vars read), real interpreter (not the venv trampoline) | `node --permission --allow-fs-read=<tempdir>` (Node permission model: no other fs access, no child processes, no workers) |
| Environment | stripped: only `SYSTEMROOT`/`PATH` basics; API keys and the user's environment are not inherited | same |
| stdin | closed after handshake | same |
| Wall clock | 2 s per test and 12 s total; the whole process tree is killed (`taskkill /T /F`) | same |
| Memory | Windows Job Object: process memory cap (256 MB; 768 MB for Node because V8 reserves), `ActiveProcessLimit=1` (no child processes), kill-on-close, UI restrictions. Created and the process assigned **before** user code is released (handshake: child waits for `GO <token>`) | same Job Object + `--max-old-space-size` |
| Output | per-test stdout capped at 4,000 chars, returned value at 400,000 chars, stderr 4,000, total pipe bytes 16 MB; line-length cap | same |
| In-language guards | `sys.addaudithook` denies sockets, subprocess, `os.system/exec/spawn/fork/kill`, ctypes, file writes, deletes/renames, and file reads outside the stdlib and temp dir; deny-list of risky imports (socket, subprocess, ctypes, multiprocessing, urllib, http, shutil, pickle, ...) | `require` of fs/child_process/net/http/vm/os/... blocked for the solution; `fetch`, `WebSocket` removed; user code runs in a script without `require` |
| Result channel | results are written to a duplicated stdout fd prefixed with a per-run random token; lines without the token are ignored | same |
| Scoring | comparison happens in the parent process, never in the sandbox | same |

Tests proving the above live in `tests/backend/test_coding_sandbox.py` (escape attempts for both languages, memory bomb, infinite loop, output flood, forged result line, environment leakage).

## Known gaps
* Audit hooks and deny-lists are defence in depth, not a security boundary: determined code could find bypasses (e.g. via objects already imported by the harness). The Job Object / permission model are the stronger fences.
* The result token lives in the same process as the student code (readable via introspection). A malicious solution could forge its own results; this affects only the attacker's own score.
* No network namespace: on Windows, socket creation is blocked by the audit hook (Python) and the missing modules (Node), not by the OS.
* No CPU quota other than the wall-clock limit; a busy loop uses one core for up to the time limit. At most 3 runs execute concurrently (others get HTTP 429 after 20 s).
* POSIX path (rlimits `AS/CPU/FSIZE/NPROC`, `setsid`) is implemented but untested here.
* Java and C++ are intentionally disabled.
