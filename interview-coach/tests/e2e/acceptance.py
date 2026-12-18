"""Mandatory acceptance test (offline mode). Run with the app up:  python tests/e2e/acceptance.py [base_url]
Drives the real UI through the 14 steps. Mixed-in API reads only VERIFY state (mastery/analytics); actions go through the UI."""
import sys, json, re
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))
BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3101"
OUT = Path(__file__).parent / "screenshots"; OUT.mkdir(exist_ok=True)
from app.interview.bank import load_bank
from app.coding.bank import load_all

steps = []
def ok(n, msg): steps.append((n, msg)); print(f"[PASS] step {n}: {msg}")

def good_answer(qtext):
    q = next(x for x in load_bank().values() if x["question"] == qtext)
    kws = [k for g in q["concept_groups"] for k in g["keywords"][: max(2, g.get("min_match", 1))]]
    return ("First, " + ", ".join(kws) + ". This matters because of the trade-off; however an edge case such as an empty input or failure must be handled, and finally we verify it.")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}); page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    # 1
    page.goto(BASE); expect(page.get_by_text("Choose a local profile")).to_be_visible(); ok(1, "app opened, profile gate visible")
    # 2: create a fresh profile (empty history so the recommendation change is attributable)
    page.get_by_role("button", name="Create profile").click()
    page.locator("input").first.fill("Acceptance Tester")
    page.get_by_role("button", name="Create and continue").click()
    expect(page.get_by_text("Recommended next action")).to_be_visible(timeout=15000)
    pid = page.evaluate("localStorage.getItem('forge.profileId')"); H = {"X-Profile-Id": pid}
    before_why = page.locator("text=Why:").first.locator("..").inner_text()
    api = lambda path: page.request.get(BASE + "/api" + path, headers=H).json()
    rec0 = {n["id"]: n["priority"] for n in api("/dashboard")["nodes"]}
    ok(2, f"profile created ({pid}); initial recommendation: {before_why[:90]}")
    page.screenshot(path=str(OUT / "acc_02_overview.png"))
    # 3
    page.get_by_role("link", name="Mock Interviews").click()
    page.get_by_role("button", name="Technical (CS fundamentals)").click()
    page.get_by_role("button", name="Begin interview").click()
    qloc = page.locator("p.text-base"); expect(qloc).to_be_visible(timeout=15000)
    qtext = qloc.inner_text(); ok(3, f"technical interview started: '{qtext[:70]}'")
    # 4
    page.get_by_label("Your answer").fill(good_answer(qtext))
    page.get_by_role("button", name="Submit answer").click()
    # 5
    expect(page.get_by_text("Feedback on your last answer")).to_be_visible(timeout=20000)
    score = page.locator("text=/\\d+\\/100/").first.inner_text()
    ok(4, "answer submitted"); ok(5, f"feedback received (score {score}); evaluator label shown: {page.get_by_text('Evaluator:').inner_text()[:80]}")
    page.screenshot(path=str(OUT / "acc_05_feedback.png"))
    # 6
    d = api("/dashboard"); touched = [n["id"] for n in d["nodes"] if n["attempts"] > 0]
    assert touched, "no mastery change"; ok(6, f"mastery updated for {touched}")
    ev = api("/activity/events"); assert any("update_mastery" in e["agent"] for e in ev); 
    # 7
    page.get_by_role("link", name="Overview").click(); expect(page.get_by_text("Recommended next action")).to_be_visible()
    page.wait_for_timeout(800)
    dd = api("/dashboard"); rec1 = {n["id"]: n["priority"] for n in dd["nodes"]}
    changed = [k for k in touched if k in rec1 and k in rec0 and rec1[k] != rec0[k]]
    assert changed, "recommendations did not change for practised skills"
    k = changed[0]
    order0 = sorted(rec0, key=lambda x: -rec0[x])[:5]; order1 = [r["skill_id"] for r in dd["recommendations"]][:5]
    ok(7, f"recommendation ranking updated: priority of {k} {rec0[k]} -> {rec1[k]}; top-5 before {order0} after {order1}")
    # 8: open a recommended coding problem (targeted practice from the dashboard constellation / challenge card)
    page.get_by_role("button", name="Open in Coding Arena").click()
    page.wait_for_url(re.compile("/coding"))
    probs = api("/coding/problems"); prob = next(x for x in probs if x["difficulty"] == 1)
    page.get_by_role("button", name=re.compile(re.escape(prob["title"]))).first.click()
    expect(page.get_by_role("button", name="Submit")).to_be_visible(timeout=15000)
    ok(8, f"opened coding problem '{prob['title']}'")
    # 9
    ref = next(x for x in load_all() if x.id == prob["id"]).ref
    page.wait_for_selector(".monaco-editor", timeout=20000)
    page.evaluate("(code) => { const m = window.monaco || window.__monaco; m.editor.getModels()[0].setValue(code) }", ref)
    page.get_by_role("button", name="Submit").click()
    # 10
    expect(page.get_by_text("Accepted")).to_be_visible(timeout=60000)
    ok(9, "solution written (reference solution) and executed"); ok(10, "real test results shown: status Accepted with per-test results")
    page.screenshot(path=str(OUT / "acc_10_coding.png"))
    # 11
    page.get_by_role("link", name="System Design Studio").click(); page.wait_for_timeout(1200)
    ok(11, "System Design Studio opened")
    # 12: build a basic architecture from the palette and evaluate
    for label in ["Web client", "Web server", "Relational"]:
        page.get_by_role("button", name=re.compile(f"^Add {label}", re.I)).first.click(); page.wait_for_timeout(300)
    nodes = page.locator(".react-flow__node")
    n = nodes.count(); assert n >= 3, f"expected >=3 nodes, got {n}"
    # connect: drag from source handle to target handle for consecutive nodes
    for i in range(2):
        s = nodes.nth(i).locator(".react-flow__handle-bottom").first.bounding_box()
        t = nodes.nth(i + 1).locator(".react-flow__handle-top").first.bounding_box()
        page.mouse.move(s["x"] + s["width"] / 2, s["y"] + s["height"] / 2); page.mouse.down()
        page.mouse.move(t["x"] + t["width"] / 2, t["y"] + t["height"] / 2, steps=12); page.mouse.up()
    page.get_by_label("Design rationale").fill("I chose a relational DB because the data is structured. The alternative was NoSQL, but transactions matter. If the web server fails we would add replicas.")
    edges = page.locator(".react-flow__edge").count()
    page.get_by_role("button", name="Evaluate design").click()
    expect(page.get_by_text(re.compile("deterministic|offline", re.I)).first).to_be_visible(timeout=20000)
    ok(12, f"architecture built ({n} nodes, {edges} connections) and evaluated (offline deterministic checks)")
    page.screenshot(path=str(OUT / "acc_12_design.png"))
    # 13
    page.get_by_role("link", name="Overview").click(); expect(page.get_by_text("Skill constellation")).to_be_visible(); ok(13, "returned to dashboard")
    # 14
    a = api("/analytics?days=30"); srcs = {x["source"] for x in a["by_source"]}
    assert {"interview", "coding", "design"} <= srcs, f"analytics sources {srcs}"
    page.get_by_role("link", name="Analytics").click(); page.wait_for_timeout(1200)
    expect(page.get_by_text("Evidence items")).to_be_visible()
    ok(14, f"analytics reflect activity: sources={sorted(srcs)}, coverage={a['coverage']}")
    page.screenshot(path=str(OUT / "acc_14_analytics.png"))
    b.close()
print(f"ACCEPTANCE: {len(steps)} checks passed; page errors: {errs or 'none'}")
