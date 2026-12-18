"""End-to-end test of the mandatory demo flow in a real browser (Playwright + Chromium).
Requires the app to be running (run.bat). Usage:  .venv\\Scripts\\python -m pytest tests/e2e -q
Screenshots at 1440x900, 1024x700 and 390x844 are written to tests/e2e_output/."""
import json
import re
import urllib.request
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect, sync_playwright

BASE = "http://localhost:3102"
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tests" / "e2e_output"
SAMPLE = ROOT / "sample_materials" / "CN_Study_Notes_TCPIP_Subnetting_DNS_FTP.pdf"
SIZES = {"desktop": (1440, 900), "laptop": (1024, 700), "mobile": (390, 844)}


def _up():
    try:
        urllib.request.urlopen(BASE + "/api/health", timeout=3)
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _up(), reason="app is not running on port 3102 (start run.bat first)")


def _api(path, body=None, method=None):
    req = urllib.request.Request(BASE + "/api" + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"}, method=method or ("POST" if body is not None else "GET"))
    return json.loads(urllib.request.urlopen(req, timeout=30).read())


@pytest.fixture(scope="module")
def page():
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.on("console", lambda m: pg.errors.append(m.text) if m.type == "error" else None)
        yield pg
        b.close()


def shot(pg, name):
    pg.screenshot(path=str(OUT / f"{name}.png"), full_page=False)


def test_mandatory_demo_flow(page):
    # clean learner and a clean document list so the run is repeatable
    for d in _api("/subjects/cn/documents"):
        _api(f"/documents/{d['id']}", method="DELETE")
    prof = _api("/profiles", {"name": "E2E learner"})
    page.add_init_script(f"localStorage.setItem('profile','{prof['id']}'); localStorage.setItem('subject','cn'); localStorage.setItem('theme','light');")

    # 1 open
    page.goto(BASE)
    expect(page.get_by_role("heading", name="Today", exact=True)).to_be_visible()
    expect(page.get_by_test_id("mode-badge")).to_contain_text("OFFLINE DEMO MODE")
    try:
        page.wait_for_selector("canvas", timeout=10000)   # 3D hero/galaxy are lazy-loaded; let them render before the screenshot
    except Exception:
        pass
    page.wait_for_timeout(1200)
    shot(page, "01_today_desktop")
    # 2 select Computer Networks
    expect(page.get_by_label("Subject")).to_have_value("cn")
    page.get_by_label("Subject").select_option("cn")
    # 3 upload sample study document
    page.get_by_role("navigation", name="Main").get_by_role("link", name="Library", exact=True).click()
    page.get_by_test_id("file-input").set_input_files(str(SAMPLE))
    expect(page.get_by_test_id("upload-msg")).to_contain_text("Indexed", timeout=90000)
    expect(page.get_by_test_id("doc-list")).to_contain_text("CN_Study_Notes")
    shot(page, "02_library_desktop")
    # 4 ask a question about the material
    page.get_by_role("navigation", name="Main").get_by_role("link", name="Ask & Tutor", exact=True).click()
    page.get_by_test_id("question").fill("How does the TCP three-way handshake work?")
    page.get_by_test_id("ask-btn").click()
    # 5 grounded answer with source references
    ans = page.get_by_test_id("answer")
    expect(ans).to_be_visible(timeout=90000)
    expect(page.get_by_test_id("citations")).to_contain_text("CN_Study_Notes")
    expect(page.get_by_test_id("citations")).to_contain_text("page 2")
    expect(ans).to_contain_text("SYN")
    expect(page.get_by_test_id("events")).to_contain_text("Retrieval Agent")
    shot(page, "03_answer_desktop")
    # 6 generate a quiz (MCQ on topics where we want evidence), 7 answer it
    page.get_by_role("navigation", name="Main").get_by_role("link", name="Practice", exact=True).click()
    page.get_by_role("button", name="Short answer").click()              # deselect: MCQ only (default is MCQ + short)
    page.get_by_role("button", name="Subnetting and CIDR").click()
    page.get_by_role("button", name="Binary representation and bitwise operations").click()
    page.get_by_test_id("start-quiz").click()
    expect(page.get_by_test_id("q-card").first).to_be_visible(timeout=20000)
    cards = page.get_by_test_id("q-card")
    for i in range(cards.count()):
        cards.nth(i).locator("input[type=radio]").first.check()           # deliberately first option: mixed correctness
    shot(page, "04_quiz_desktop")
    page.get_by_test_id("submit-quiz").click()
    # 8 identify weak topics
    expect(page.get_by_test_id("results")).to_be_visible(timeout=60000)
    expect(page.get_by_test_id("what-changed")).to_contain_text("mastery")
    shot(page, "05_results_desktop")
    # 9 study plan updates
    page.get_by_role("navigation", name="Main").get_by_role("link", name="Study plan", exact=True).click()
    expect(page.get_by_test_id("plan-list")).to_be_visible(timeout=30000)
    assert page.get_by_test_id("plan-list").locator("li").count() > 0
    shot(page, "06_plan_desktop")
    # 10 review learning progress
    page.get_by_role("navigation", name="Main").get_by_role("link", name="Progress", exact=True).click()
    expect(page.get_by_role("heading", name="Learning progress")).to_be_visible()
    expect(page.get_by_test_id("kpis")).to_contain_text("Answers recorded")
    page.wait_for_timeout(800)
    shot(page, "07_progress_desktop")
    prog = _api(f"/progress?profile_id={prof['id']}&subject_id=cn")
    assert prog["total_attempts"] >= 2 and prog["study_minutes"] >= 0
    app_errors = [e for e in page.errors if "favicon" not in e]
    assert not app_errors, app_errors


def test_diagrams_and_map_work(page):
    page.goto(BASE + "/diagrams?d=handshake")
    expect(page.get_by_test_id("step-count")).to_contain_text("Step 1 / 3", timeout=15000)
    page.get_by_test_id("next").click()
    expect(page.get_by_test_id("narration")).to_contain_text("SYN+ACK")
    page.goto(BASE + "/diagrams?d=crc")
    expect(page.get_by_test_id("crc-lines")).to_contain_text("Generator 10011", timeout=15000)
    for _ in range(12):
        if page.get_by_test_id("next").is_disabled():
            break
        page.get_by_test_id("next").click()
    expect(page.get_by_test_id("narration")).to_contain_text("11010110111110")
    page.goto(BASE + "/diagrams?d=subnet")
    expect(page.get_by_test_id("bits")).to_be_visible(timeout=15000)
    page.goto(BASE + "/diagrams?d=congestion")
    expect(page.locator("svg.recharts-surface").first).to_be_visible(timeout=15000)
    shot(page, "08_congestion_desktop")
    page.goto(BASE + "/map")
    page.wait_for_selector("[data-testid=view-2d], [data-testid=concept-map]", timeout=15000)
    if page.get_by_test_id("view-2d").count():   # 3D galaxy is the default view; the 2D React Flow map is a toggle
        page.get_by_test_id("view-2d").click()
    expect(page.get_by_test_id("concept-map").locator(".react-flow__node").first).to_be_visible(timeout=15000)
    assert page.get_by_test_id("concept-map").locator(".react-flow__node").count() >= 25
    shot(page, "09_map_desktop")


@pytest.mark.parametrize("route", ["/", "/library", "/ask", "/practice", "/diagrams?d=routing", "/map", "/plan", "/progress", "/agents", "/about"])
@pytest.mark.parametrize("size", ["laptop", "mobile"])
def test_responsive_no_horizontal_overflow(page, route, size):
    w, h = SIZES[size]
    page.set_viewport_size({"width": w, "height": h})
    page.goto(BASE + route)
    page.wait_for_timeout(900)
    over = page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    name = re.sub(r"[^a-z0-9]+", "_", route.lower()).strip("_") or "home"
    shot(page, f"r_{name}_{size}")
    assert over <= 2, f"{route} overflows horizontally by {over}px at {size}"


def test_dark_theme_and_keyboard(page):
    page.set_viewport_size({"width": 1440, "height": 900})
    page.goto(BASE)
    page.get_by_role("button", name=re.compile("Switch to dark")).click()
    assert page.evaluate("document.documentElement.dataset.theme") == "dark"
    shot(page, "10_dark_today")
    page.get_by_role("button", name=re.compile("Switch to light")).click()
    page.goto(BASE)                       # fresh load: the first Tab stop must be the skip link
    page.keyboard.press("Tab")
    assert "Skip" in page.evaluate("document.activeElement.textContent")
