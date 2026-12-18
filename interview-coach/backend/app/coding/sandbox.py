"""Isolated subprocess runner for untrusted student code (local-demo-grade isolation, NOT production sandboxing).

Layers (best effort, see documentation/CODE_EXECUTION_SECURITY.md):
  * separate OS process, fresh temp working dir, stripped environment (no API keys, no PATH), stdin closed;
  * wall-clock limits per test and overall; the process tree is killed on expiry;
  * memory cap + no child processes via a Windows Job Object (ctypes); POSIX: RLIMIT_AS/CPU/FSIZE/NPROC;
  * stdout / result / stderr size caps;
  * Python: audit hook blocking sockets, subprocess, exec/spawn, ctypes, file writes and file reads outside the
    stdlib + temp dir, plus a deny-list of risky imports; JavaScript: Node permission model (no fs outside the
    temp dir, no child processes, no workers), blocked modules, removed network globals.
Known gaps: a determined attacker may bypass audit hooks / deny-lists; there is no network namespace and no CPU
quota other than the wall clock. Do not expose this endpoint beyond localhost.
"""
from __future__ import annotations
import json, os, queue, secrets, shutil, subprocess, sys, tempfile, threading, time
from dataclasses import dataclass, field
from pathlib import Path
from .judge import equal

HERE = Path(__file__).resolve().parent
IS_WIN = os.name == "nt"
STDOUT_CAP = 4000        # chars of user print() output kept per test
RESULT_CAP = 400000     # chars of returned JSON per test
STDERR_CAP = 4000
MAX_LINE = 1024 * 1024
MAX_TOTAL_BYTES = 16 * 1024 * 1024


@dataclass
class Spec:
    fn: str
    param_types: list[str]
    ret_type: str = "json"
    compare: str = "exact"


@dataclass
class TestCase:
    __test__ = False
    args: list
    expected: object
    label: str = ""
    hidden: bool = False


# ---------------------------------------------------------------- toolchain detection
_lang_cache: dict | None = None


def _py_exe() -> str:
    # sys._base_executable avoids the venv "trampoline" launcher (which would spawn a 2nd process).
    return getattr(sys, "_base_executable", None) or sys.executable


def _node_exe() -> str | None:
    return shutil.which("node")


def _node_flags(workdir: str | None = None) -> list[str]:
    flags = ["--max-old-space-size=160", "--stack-size=2000"]
    if _node_permission_ok():
        flags += ["--permission", f"--allow-fs-read={workdir or '.'}"]
    return flags


_perm_ok: bool | None = None


def _node_permission_ok() -> bool:
    global _perm_ok
    if _perm_ok is None:
        node = _node_exe()
        if not node:
            _perm_ok = False
        else:
            d = tempfile.mkdtemp(prefix="ic_probe_")
            try:
                (Path(d) / "p.js").write_text("require('fs').readFileSync(__filename);process.stdout.write('ok')")
                r = subprocess.run([node, "--permission", f"--allow-fs-read={d}", str(Path(d) / "p.js")],
                                   capture_output=True, timeout=10, cwd=d, env=_env())
                _perm_ok = r.returncode == 0 and r.stdout.strip() == b"ok"
            except Exception:
                _perm_ok = False
            finally:
                shutil.rmtree(d, ignore_errors=True)
    return _perm_ok


def detect_languages(refresh: bool = False) -> list[dict]:
    """Languages the runner can REALLY execute. Disabled ones carry a reason; nothing is faked."""
    global _lang_cache
    if _lang_cache is not None and not refresh:
        return _lang_cache
    out = [{"id": "python", "name": "Python 3", "enabled": True, "reason": f"Python {sys.version.split()[0]} (isolated subprocess)",
            "monaco": "python", "ext": "py"}]
    node = _node_exe()
    if node:
        try:
            v = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=10).stdout.strip()
            perm = "permission model on" if _node_permission_ok() else "permission model unavailable: weaker isolation"
            out.append({"id": "javascript", "name": "JavaScript (Node)", "enabled": True, "reason": f"Node {v}; {perm}",
                        "monaco": "javascript", "ext": "js"})
        except Exception as e:  # pragma: no cover
            out.append({"id": "javascript", "name": "JavaScript (Node)", "enabled": False, "reason": f"node failed to start: {e}",
                        "monaco": "javascript", "ext": "js"})
    else:
        out.append({"id": "javascript", "name": "JavaScript (Node)", "enabled": False, "reason": "node was not found on PATH",
                    "monaco": "javascript", "ext": "js"})
    for lid, name, tools in (("java", "Java", ["javac", "java"]), ("cpp", "C++", ["g++"])):
        found = [t for t in tools if shutil.which(t)]
        why = ("Toolchain detected (" + ", ".join(found) + ") but this build has no verified test harness for it; "
               "disabled rather than faked." if len(found) == len(tools) else "toolchain not installed: " + ", ".join(t for t in tools if t not in found))
        out.append({"id": lid, "name": name, "enabled": False, "reason": why, "monaco": "java" if lid == "java" else "cpp",
                    "ext": "java" if lid == "java" else "cpp"})
    _lang_cache = out
    return out


def _env() -> dict:
    env = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "NO_COLOR": "1"}
    if IS_WIN:
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
    else:
        env["PATH"] = "/usr/bin:/bin"
    return env


# ---------------------------------------------------------------- Windows job object
class _Job:
    """Windows Job Object: process memory cap, kill-on-close, max 1 active process (no children)."""
    def __init__(self, mem_mb: int):
        import ctypes
        from ctypes import wintypes
        self.ct = ctypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k = k
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
        k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        k.CloseHandle.argtypes = [wintypes.HANDLE]

        class BASIC(ctypes.Structure):
            _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                        ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                        ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                        ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

        class IOC(ctypes.Structure):
            _fields_ = [(n, ctypes.c_uint64) for n in ("r", "w", "o", "rb", "wb", "ob")]

        class EXT(ctypes.Structure):
            _fields_ = [("Basic", BASIC), ("Io", IOC), ("ProcessMemoryLimit", ctypes.c_size_t),
                        ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                        ("PeakJobMemoryUsed", ctypes.c_size_t)]
        self.h = k.CreateJobObjectW(None, None)
        if not self.h:
            raise OSError("CreateJobObject failed")
        info = EXT()
        # 0x100 PROCESS_MEMORY | 0x2000 KILL_ON_JOB_CLOSE | 0x8 ACTIVE_PROCESS | 0x800 DIE_ON_UNHANDLED_EXCEPTION
        info.Basic.LimitFlags = 0x100 | 0x2000 | 0x8 | 0x400
        info.Basic.ActiveProcessLimit = 1
        info.ProcessMemoryLimit = mem_mb * 1024 * 1024
        if not k.SetInformationJobObject(self.h, 9, ctypes.byref(info), ctypes.sizeof(info)):
            raise OSError("SetInformationJobObject(limits) failed")

        class UI(ctypes.Structure):
            _fields_ = [("UIRestrictionsClass", wintypes.DWORD)]
        ui = UI(0xFF)  # handles, readclipboard, writeclipboard, systemparameters, displaysettings, globalatoms, desktop, exitwindows
        k.SetInformationJobObject(self.h, 4, ctypes.byref(ui), ctypes.sizeof(ui))

    def assign(self, popen) -> None:
        if not self.k.AssignProcessToJobObject(self.h, int(popen._handle)):
            raise OSError(f"AssignProcessToJobObject failed ({self.ct.get_last_error()})")

    def close(self):
        if self.h:
            self.k.CloseHandle(self.h)
            self.h = None


def _posix_preexec(mem_mb: int, cpu_s: int):  # pragma: no cover (not exercised on this Windows dev machine)
    def f():
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (mem_mb * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        try:
            resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
        except Exception:
            pass
        os.setsid()
    return f


def _kill(proc: subprocess.Popen):
    try:
        if IS_WIN:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=10)
        else:  # pragma: no cover
            import signal
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
    except Exception:
        pass
    try:
        proc.kill()
    except Exception:
        pass


# ---------------------------------------------------------------- the runner
def _reader(stream, q: queue.Queue, tag: str, state: dict):
    try:
        for raw in iter(lambda: stream.readline(MAX_LINE), b""):
            state["bytes"] += len(raw)
            if state["bytes"] > MAX_TOTAL_BYTES:
                q.put((tag, None))  # flood
                break
            q.put((tag, raw))
    except Exception:
        pass
    q.put((tag, b""))


def run_tests(language: str, code: str, spec: Spec, tests: list[TestCase], *, per_test_s: float = 2.0,
              total_s: float = 12.0, mem_mb: int = 256) -> dict:
    """Execute `code` against `tests` in an isolated subprocess and return a structured, execution-backed report."""
    t_start = time.perf_counter()
    langs = {l["id"]: l for l in detect_languages()}
    if language not in langs or not langs[language]["enabled"]:
        raise ValueError(f"language '{language}' is not available: {langs.get(language, {}).get('reason', 'unknown')}")
    if len(code) > 60_000:
        raise ValueError("code is too large (limit 60,000 characters)")
    wd = tempfile.mkdtemp(prefix="ic_run_")
    job = None
    proc = None
    results: dict[int, dict] = {}
    fatal_note = None
    stderr_buf: list[bytes] = []
    exit_code = None
    killed_for = None
    try:
        wdp = Path(wd)
        cfg = {"fn": spec.fn, "param_types": spec.param_types, "ret_type": spec.ret_type, "stdout_cap": STDOUT_CAP,
               "result_cap": RESULT_CAP, "recursion": 6000}
        (wdp / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        (wdp / "tests.json").write_text(json.dumps([t.args for t in tests]), encoding="utf-8")
        if language == "python":
            (wdp / "solution.py").write_text(code, encoding="utf-8")
            (wdp / "harness.py").write_text((HERE / "harness_py.txt").read_text(encoding="utf-8"), encoding="utf-8")
            cmd = [_py_exe(), "-I", "-S", "-B", "-X", "utf8", "harness.py"]
        else:
            (wdp / "solution.js").write_text(code, encoding="utf-8")
            (wdp / "harness.js").write_text((HERE / "harness_js.txt").read_text(encoding="utf-8"), encoding="utf-8")
            cmd = [_node_exe(), *_node_flags(wd), "harness.js"]
        kw: dict = {}
        if IS_WIN:
            kw["creationflags"] = 0x00004000 | 0x08000000 | 0x00000200  # BELOW_NORMAL | NO_WINDOW | NEW_PROCESS_GROUP
        else:  # pragma: no cover
            kw["preexec_fn"] = _posix_preexec(mem_mb, int(total_s) + 2)
        proc = subprocess.Popen(cmd, cwd=wd, env=_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, **kw)
        isolation = ["separate process", "temp cwd", "stripped env", "wall-clock limit"]
        if IS_WIN:
            try:
                job = _Job(mem_mb if language == "python" else max(mem_mb, 768))
                job.assign(proc)
                isolation.append("job object (memory cap, no child processes)")
            except Exception as e:
                isolation.append(f"job object unavailable ({e})")
        else:  # pragma: no cover
            isolation.append("rlimits")
        if language == "python":
            isolation.append("audit-hook deny rules")
        elif _node_permission_ok():
            isolation.append("node permission model")
        q: queue.Queue = queue.Queue()
        so_state = {"bytes": 0}
        th = [threading.Thread(target=_reader, args=(proc.stdout, q, "o", so_state), daemon=True),
              threading.Thread(target=_reader, args=(proc.stderr, q, "e", {"bytes": 0}), daemon=True)]
        for t in th:
            t.start()
        token = secrets.token_hex(12)
        tok = token.encode()
        ready = False
        deadline_ready = time.perf_counter() + 15
        done = False
        cur = None
        cur_t0 = 0.0
        eof = {"o": False, "e": False}
        go_deadline = None
        while not (eof["o"] and eof["e"]) and not done:
            now = time.perf_counter()
            if not ready and now > deadline_ready:
                killed_for = "startup"
                break
            if ready:
                if cur is not None and now - cur_t0 > per_test_s:
                    killed_for = "timeout"
                    break
                if now - go_deadline > total_s:
                    killed_for = "timeout"
                    break
            try:
                tag, raw = q.get(timeout=0.05)
            except queue.Empty:
                continue
            if raw is None:
                killed_for = "flood"
                break
            if raw == b"":
                eof[tag] = True
                continue
            if tag == "e":
                if sum(len(x) for x in stderr_buf) < STDERR_CAP:
                    stderr_buf.append(raw)
                continue
            if not ready:
                if raw.strip() == b"READY":
                    ready = True
                    try:
                        proc.stdin.write(b"GO " + tok + b"\n")
                        proc.stdin.flush()
                        proc.stdin.close()
                    except Exception:
                        pass
                    go_deadline = time.perf_counter()
                continue
            if not raw.startswith(tok):
                continue  # user wrote raw bytes to the pipe; ignore
            try:
                msg = json.loads(raw[len(tok):].decode("utf-8", "replace"))
            except Exception:
                continue
            if msg.get("t") == "start":
                cur, cur_t0 = msg["i"], time.perf_counter()
            elif msg.get("t") == "res":
                results[msg["i"]] = msg
                cur = None
            elif msg.get("t") == "done":
                done = True
        if killed_for or not done:
            _kill(proc)
        try:
            exit_code = proc.wait(timeout=5)
        except Exception:
            _kill(proc)
        # drain stderr a little for crash classification
        t_end = time.perf_counter() + 0.3
        while time.perf_counter() < t_end:
            try:
                tag, raw = q.get(timeout=0.05)
                if tag == "e" and raw and sum(len(x) for x in stderr_buf) < STDERR_CAP:
                    stderr_buf.append(raw)
            except queue.Empty:
                break
        stderr = b"".join(stderr_buf).decode("utf-8", "replace")[:STDERR_CAP]
        out_tests = []
        mem_crash = ("MemoryError" in stderr or "heap out of memory" in stderr or "allocation failed" in stderr.lower()
                     or exit_code in (-1073741801, 3221225495, 134, 137))
        for i, t in enumerate(tests):
            r = results.get(i)
            item = {"index": i, "label": t.label, "hidden": t.hidden}
            if r is not None and r.get("status") == "ok":
                ok = equal(r["actual"], t.expected, spec.compare)
                item.update(status="pass" if ok else "fail", ms=r.get("ms", 0), stdout=r.get("stdout", ""))
                if not t.hidden:
                    item.update(actual=r["actual"], expected=t.expected)
            elif r is not None:
                err = r.get("error", "error")
                st = "memory" if "MemoryError" in err else "error"
                item.update(status=st, error=err, ms=0, stdout=r.get("stdout", ""))
            else:
                if cur == i:
                    if killed_for == "timeout":
                        item.update(status="timeout", error=f"Time limit exceeded (> {per_test_s:g}s on this test)")
                    elif mem_crash:
                        item.update(status="memory", error="Memory limit exceeded (process terminated)")
                    else:
                        item.update(status="error", error="The process crashed during this test"
                                    + (f" (exit code {exit_code})" if exit_code else "") + (": " + stderr.strip()[-300:] if stderr.strip() else ""))
                else:
                    item.update(status="skipped", error="Not run (an earlier test stopped execution)")
                item.setdefault("ms", 0)
                item.setdefault("stdout", "")
            if t.hidden and item["status"] in ("fail",):
                item["note"] = "Hidden test failed. Check: " + (t.label or "edge cases")
            out_tests.append(item)
        if not results and not tests == []:
            if killed_for == "startup" or stderr.strip():
                fatal_note = (stderr.strip() or "runner failed to start")[-600:]
        passed = sum(1 for x in out_tests if x["status"] == "pass")
        status = _overall(out_tests)
        report = {"status": status, "passed": passed, "total": len(tests), "tests": out_tests, "language": language,
                  "runtime_ms": round(sum(x.get("ms", 0) for x in out_tests), 3),
                  "wall_ms": round((time.perf_counter() - t_start) * 1000, 1), "stderr": stderr if status != "Accepted" else "",
                  "isolation": isolation, "limits": {"per_test_s": per_test_s, "total_s": total_s, "memory_mb": mem_mb}}
        if fatal_note:
            report["runner_error"] = fatal_note
        return report
    finally:
        if proc is not None and proc.poll() is None:
            _kill(proc)
        if job is not None:
            job.close()
        for _ in range(5):
            try:
                shutil.rmtree(wd)
                break
            except Exception:
                time.sleep(0.1)


def _overall(tests: list[dict]) -> str:
    if not tests:
        return "Accepted"
    first_bad = next((t for t in tests if t["status"] not in ("pass", "skipped")), None)
    if first_bad is None:
        return "Accepted" if all(t["status"] == "pass" for t in tests) else "Runtime Error"
    st = first_bad["status"]
    if st == "timeout":
        return "Time Limit Exceeded"
    if st == "memory":
        return "Memory Limit Exceeded"
    if st == "error":
        e = first_bad.get("error", "")
        return "Compile Error" if e.startswith("SyntaxError") else "Runtime Error"
    return "Wrong Answer"
