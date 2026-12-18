"""Problem bank integrity: every reference solution must pass public + hidden tests THROUGH THE SANDBOX,
agree with hand-written public outputs and with a brute-force cross-check."""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
import pytest
from app.coding.bank import load_all
from app.coding.models import compile_fn, ref_call
from app.coding.judge import equal
from app.coding.sandbox import run_tests, detect_languages

PROBLEMS = load_all()
BY_ID = {p.id: p for p in PROBLEMS}
JS = any(l["id"] == "javascript" and l["enabled"] for l in detect_languages())


def test_bank_size_and_coverage():
    assert len(PROBLEMS) >= 30
    tags = {t for p in PROBLEMS for t in p.tags}
    for need in ["arrays", "strings", "hashing", "two-pointers", "sliding-window", "stacks", "queues", "linked-lists", "binary-search",
                 "trees", "graphs", "recursion", "backtracking", "dp", "greedy"]:
        assert need in tags, need
    assert {p.difficulty for p in PROBLEMS} == {1, 2, 3}
    for p in PROBLEMS:
        assert len(p.public) >= 2 and len(p.edge) >= 2 and p.gen is not None
        assert len(p.hints) == 3 and len(p.explanation) > 80 and len(p.statement) > 80
        assert p.starter("python") and p.starter("javascript")


@pytest.mark.parametrize("p", PROBLEMS, ids=lambda p: p.id)
def test_reference_matches_public_and_bruteforce(p):
    ref = compile_fn(p.ref, p.fn)
    brute = compile_fn(p.brute, p.fn) if p.brute else None
    for a, e in p.public:
        assert equal(ref_call(ref, p, copy.deepcopy(a)), e, p.compare), (p.id, a)
        if brute:
            assert equal(ref_call(brute, p, copy.deepcopy(a)), e, p.compare), (p.id, "brute", a)
    for ex in p.examples:
        assert equal(ref_call(ref, p, copy.deepcopy(ex["args"])), ex["output"], p.compare), (p.id, "example", ex["args"])
    if brute:
        for h in p.hidden_tests():
            if "performance" in h.label or len(json.dumps(h.args)) > 1500:
                continue
            try:
                b = ref_call(brute, p, copy.deepcopy(h.args))
            except RecursionError:
                continue
            assert equal(b, h.expected, p.compare), (p.id, h.label)


@pytest.mark.parametrize("p", PROBLEMS, ids=lambda p: p.id)
def test_reference_passes_all_tests_in_sandbox(p):
    tests = p.public_tests() + p.hidden_tests()
    r = run_tests("python", p.ref, p.spec("python"), tests)
    assert r["status"] == "Accepted", [(t["label"], t["status"], t.get("error")) for t in r["tests"] if t["status"] != "pass"]
    assert r["passed"] == len(tests)


@pytest.mark.parametrize("p", PROBLEMS, ids=lambda p: p.id)
def test_starter_code_fails_cleanly(p):
    r = run_tests("python", p.starter("python"), p.spec("python"), p.public_tests())
    assert r["status"] in ("Wrong Answer", "Accepted"), r["status"]  # starter returns None: must never crash the runner
    assert r["total"] == len(p.public)


def test_performance_tests_discriminate_bruteforce():
    # O(n^2) brute force must be rejected by the large hidden test (time limit), the reference accepted.
    p = BY_ID["coupon-pair"]
    r = run_tests("python", p.brute, p.spec(), p.public_tests() + p.hidden_tests(), per_test_s=2.0)
    assert r["status"] == "Time Limit Exceeded"


JS_REFS = {
    "trail-peak-gain": "function maxClimb(a){let best=0,low=Infinity;for(const x of a){if(low!==Infinity)best=Math.max(best,x-low);low=Math.min(low,x);}return best;}",
    "reverse-chain": "function reverseChain(h){let p=null;while(h){const n=h.next;h.next=p;p=h;h=n;}return p;}",
    "layer-sweep": "function layerSweep(r){if(!r)return [];const out=[];let lv=[r];while(lv.length){out.push(lv.map(n=>n.val));const nx=[];for(const n of lv){if(n.left)nx.push(n.left);if(n.right)nx.push(n.right);}lv=nx;}return out;}",
    "cycle-entry": "function cycleEntry(h){let s=h,f=h;while(f&&f.next){s=s.next;f=f.next.next;if(s===f){let p=h;while(p!==s){p=p.next;s=s.next;}return p;}}return null;}",
    "fast-power-mod": "function powerMod(b,e,m){let r=1n%BigInt(m);let base=BigInt(b)%BigInt(m);let ex=BigInt(e);const M=BigInt(m);while(ex>0n){if(ex&1n)r=r*base%M;base=base*base%M;ex>>=1n;}return Number(r);}",
    "merge-bookings": "function mergeBookings(b){const s=[...b].sort((x,y)=>x[0]-y[0]||x[1]-y[1]);const o=[];for(const [a,e] of s){if(o.length&&a<=o[o.length-1][1])o[o.length-1][1]=Math.max(o[o.length-1][1],e);else o.push([a,e]);}return o;}",
}


@pytest.mark.skipif(not JS, reason="node unavailable")
@pytest.mark.parametrize("pid", sorted(JS_REFS))
def test_javascript_reference_passes_in_sandbox(pid):
    p = BY_ID[pid]
    tests = p.public_tests() + p.hidden_tests()
    if pid == "fast-power-mod":  # arguments up to 10^18 exceed JS safe integers: JS runner is documented as unsuitable
        tests = [t for t in tests if t.args[1] <= 2**53]
    r = run_tests("javascript", JS_REFS[pid], p.spec("javascript"), tests)
    assert r["status"] == "Accepted", [(t["label"], t["status"], t.get("error")) for t in r["tests"] if t["status"] != "pass"][:3]
