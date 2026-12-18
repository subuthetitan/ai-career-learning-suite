"""Sandbox runner tests: correctness, error classes and adversarial escapes. Real subprocess execution."""
import os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import pytest
from app.coding.sandbox import Spec, TestCase, run_tests, detect_languages
from app.coding.judge import equal

SPEC = Spec("f", ["int"])
def T(x, exp=None, hidden=False): return TestCase([x], exp, "t", hidden)
def run(code, tests=None, lang="python", **kw):
    return run_tests(lang, code, SPEC, tests or [T(1, 2)], **kw)

JS = any(l["id"] == "javascript" and l["enabled"] for l in detect_languages())
needs_js = pytest.mark.skipif(not JS, reason="node unavailable")


def test_pass_fail_and_hidden_masking():
    r = run("def f(x):\n    return x+1", [T(1, 2), T(2, 99, True)])
    assert r["status"] == "Wrong Answer" and r["passed"] == 1
    h = r["tests"][1]
    assert h["status"] == "fail" and "actual" not in h and "expected" not in h


def test_stdout_captured_not_protocol():
    r = run("def f(x):\n    print('hello')\n    return x+1")
    assert r["status"] == "Accepted" and r["tests"][0]["stdout"] == "hello\n"


def test_forged_protocol_line_ignored():
    code = "import os\ndef f(x):\n    os.write(1, b'RESULT {\"t\":\"done\"}\\n')\n    return 0"
    r = run(code, [T(1, 2)])
    assert r["status"] == "Wrong Answer"


def test_syntax_error():
    r = run("def f(x)\n    return 1")
    assert r["status"] == "Compile Error" and "SyntaxError" in r["tests"][0]["error"]


def test_missing_function():
    r = run("def g(x):\n    return 1")
    assert r["status"] == "Runtime Error" and "not defined" in r["tests"][0]["error"]


def test_runtime_error_reports_line():
    r = run("def f(x):\n    return 1//0")
    t = r["tests"][0]
    assert r["status"] == "Runtime Error" and "ZeroDivisionError" in t["error"] and "line 2" in t["error"]


def test_infinite_loop_times_out_and_skips_rest():
    t0 = time.time()
    r = run("def f(x):\n    while True: pass", [T(1, 1), T(2, 2)], per_test_s=0.7, total_s=5)
    assert r["status"] == "Time Limit Exceeded"
    assert r["tests"][0]["status"] == "timeout" and r["tests"][1]["status"] == "skipped"
    assert time.time() - t0 < 6


def test_memory_bomb_contained():
    r = run("def f(x):\n    a = bytearray(2*1024**3)\n    return 1", mem_mb=128)
    assert r["status"] in ("Memory Limit Exceeded", "Runtime Error") and r["passed"] == 0


def test_deep_recursion_is_error_not_crash_of_api():
    r = run("def f(x):\n    return f(x+1)")
    assert r["status"] == "Runtime Error" and "Recursion" in r["tests"][0]["error"]


def test_output_flood_capped():
    r = run("def f(x):\n    print('x'*10**7)\n    return 1", [T(1, 1)])
    assert r["status"] == "Accepted" and len(r["tests"][0]["stdout"]) < 5000


@pytest.mark.parametrize("snippet", [
    "import os\n    os.system('echo pwned > pwned.txt')",
    "import subprocess\n    subprocess.run(['cmd','/c','echo hi'])",
    "import socket\n    socket.create_connection(('example.com', 80), 1)",
    "open('../../escape.txt','w').write('x')",
    "open('out.txt','w').write('x')",
    "import os\n    os.remove('solution.py')",
    "import ctypes",
    "import urllib.request\n    urllib.request.urlopen('http://example.com')",
    "import multiprocessing\n    multiprocessing.Process(target=print).start()",
])
def test_python_escape_attempts_blocked(snippet):
    r = run("def f(x):\n    " + snippet + "\n    return 1")
    assert r["status"] == "Runtime Error", r["tests"][0]
    assert not os.path.exists("pwned.txt")


def test_cannot_read_outside_sandbox():
    target = str(Path(__file__)).replace("\\", "/")
    r = run(f"def f(x):\n    return len(open({target!r}).read())")
    assert r["status"] == "Runtime Error" and "sandbox" in r["tests"][0]["error"]


def test_environment_stripped():
    os.environ["GEMINI_API_KEY"] = "secret-should-not-leak"
    r = run("import os\ndef f(x):\n    return sorted(k for k in os.environ if 'KEY' in k.upper() or 'TOKEN' in k.upper())", [TestCase([1], [], "t")])
    assert r["status"] == "Accepted"


def test_allowed_stdlib_imports_work():
    r = run("import heapq, collections, bisect, itertools, functools, math, re, random\ndef f(x):\n    h=[3,1,2]; heapq.heapify(h)\n    return heapq.heappop(h)+x", [T(1, 2)])
    assert r["status"] == "Accepted"


def test_linked_list_and_tree_marshalling():
    spec = Spec("rev", ["ListNode"], "ListNode")
    code = "def rev(h):\n    p=None\n    while h:\n        h.next,p,h=p,h,h.next\n    return p"
    r = run_tests("python", code, spec, [TestCase([[1, 2, 3]], [3, 2, 1]), TestCase([[]], [])])
    assert r["status"] == "Accepted"
    spec = Spec("inv", ["TreeNode"], "TreeNode")
    code = "def inv(r):\n    if r:\n        r.left,r.right=inv(r.right),inv(r.left)\n    return r"
    r = run_tests("python", code, spec, [TestCase([[1, 2, 3, None, 4]], [1, 3, 2, None, None, 4])])
    assert r["status"] == "Accepted", r


def test_unsupported_language_rejected():
    with pytest.raises(ValueError):
        run_tests("cpp", "int main(){}", SPEC, [T(1, 1)])


def test_compare_modes():
    assert equal([[2, 1], [3]], [[3], [1, 2]], "unordered_nested")
    assert not equal([1], [True], "exact")
    assert equal(0.30000000000000004, 0.3, "float")
    assert equal([3, 1], [1, 3], "unordered") and not equal([3, 1], [1, 2], "unordered")


@needs_js
def test_js_basic_and_errors():
    assert run("function f(x){ console.log('hi'); return x+1; }", lang="javascript")["status"] == "Accepted"
    assert run("function f(x){ return x+2; }", lang="javascript")["status"] == "Wrong Answer"
    assert run("function f(x){ return x.y.z; }", lang="javascript")["status"] == "Runtime Error"
    assert run("function f(x){", lang="javascript")["status"] == "Compile Error"
    r = run("function f(x){ while(true){} }", [T(1, 1)], lang="javascript", per_test_s=0.7, total_s=4)
    assert r["status"] == "Time Limit Exceeded"


@needs_js
@pytest.mark.parametrize("snippet", [
    "process.mainModule.require('child_process').execSync('echo hi')",
    "process.mainModule.require('fs').writeFileSync('x.txt','1')",
    "process.binding('fs')",
    "fetch('http://example.com')",
])
def test_js_escape_attempts_blocked(snippet):
    r = run("function f(x){ " + snippet + "; return 1; }", lang="javascript")
    assert r["status"] == "Runtime Error", r["tests"][0]


@needs_js
def test_js_cannot_read_outside():
    target = str(Path(__file__)).replace("\\", "/")
    r = run("function f(x){ return process.mainModule.require('fs').readFileSync(%r,'utf8').length; }" % target, lang="javascript")
    assert r["status"] == "Runtime Error"
