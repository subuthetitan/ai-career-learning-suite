"""Browser E2E for System Design Studio, Resume & Projects and Knowledge Library (offline mode).
Usage: python tests/e2e/test_icc_modules.py [base_url]   (needs the app running; default http://127.0.0.1:3101)
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:3101"
OUT = Path(__file__).parent / "screenshots_icc"; OUT.mkdir(exist_ok=True)
SIZES = {"desktop": (1440, 900), "tablet": (1024, 700), "mobile": (390, 844)}
errors, issues = [], []


def overflow(page, tag):
    ov = page.evaluate("() => document.documentElement.scrollWidth - innerWidth")
    if ov > 2:
        issues.append(f"{tag}: horizontal overflow {ov}px")


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1440, "height": 900}); page = ctx.new_page()
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE)
    page.get_by_text("Priyanka C. K.").first.click()
    page.wait_for_timeout(800)

    pid = page.evaluate("localStorage.getItem('forge.profileId')")
    page.request.delete(BASE + "/api/resume/profile", headers={"X-Profile-Id": pid})  # clean slate for reruns

    # ---------------- Knowledge Library
    page.goto(BASE + "/library"); page.wait_for_selector("text=Time and Space Complexity")
    page.get_by_role("textbox", name="Search library").fill("deadlock")
    page.wait_for_selector("text=Deadlocks"); page.get_by_role("button", name="Deadlocks").first.click()
    page.wait_for_selector("h2:has-text('Deadlocks')")
    assert page.locator(".md-body table, .md-body pre, .md-body h2").count() > 0
    page.get_by_role("button", name="I knew it").first.click()
    page.wait_for_selector("text=Model answer")
    if page.get_by_role("button", name="Studied (undo)").count():
        page.get_by_role("button", name="Studied (undo)").click(); page.wait_for_selector("text=Mark as studied")
    page.get_by_role("button", name="Mark as studied").click()
    page.wait_for_selector("text=Studied (undo)")
    page.goto(BASE + "/library?t=dsa/sorting"); page.wait_for_selector("pre code")
    assert page.locator("pre code .hljs-keyword, pre code span").count() > 0, "syntax highlighting missing"
    page.screenshot(path=str(OUT / "library_desktop.png"))

    # ---------------- Resume & Projects
    page.goto(BASE + "/resume"); page.wait_for_selector("text=Import (optional)")
    sample = """Skills\nLanguages: Python, Java, SQL\nFrameworks: React, FastAPI\n\nProjects\nCampus Bus Tracker | React, FastAPI, SQLite\n- Built live bus map used by 300 students\n- Reduced lookup time by 40%\n\nExpense Splitter\n- Android app in Java with Firebase\n"""
    page.get_by_label("...or paste resume text").fill(sample)
    page.get_by_role("button", name="Extract fields").click()
    page.wait_for_selector("text=2. Review and edit")
    assert page.get_by_role("button", name="Refine with AI").is_disabled()
    page.get_by_role("button", name="Approve and save selected").click()
    page.wait_for_selector("text=Saved profile"); page.wait_for_timeout(500)
    page.get_by_role("tab", name="Interview questions").click()
    page.wait_for_selector("text=Campus Bus Tracker", timeout=5000)
    assert page.locator("ol > li").count() >= 10
    page.screenshot(path=str(OUT / "resume_desktop.png"))
    page.get_by_role("tab", name="Projects (2)").click()
    page.get_by_role("button", name="Add project").click()
    page.get_by_label("Project name").fill("Manual Project"); page.get_by_role("button", name="Save project").click()
    page.wait_for_selector("text=Manual Project")

    # ---------------- System Design Studio
    page.goto(BASE + "/design?scenario=url-shortener"); page.wait_for_selector("text=System Design Studio")
    page.wait_for_selector("text=Functional requirements")
    for label in ["Web client", "Load balancer", "App server", "Cache", "Relational DB"]:
        page.get_by_role("button", name=f"Add {label}").click()
    assert page.locator(".react-flow__node").count() == 5
    # connect first nodes by dragging handles (client right -> LB left) via programmatic mouse events
    nodes = page.locator(".react-flow__node")
    def handle(n, side):
        return n.locator(f".react-flow__handle-{side}")
    def connect(i, j):
        a = handle(nodes.nth(i), "right").bounding_box(); t = handle(nodes.nth(j), "left").bounding_box()
        page.mouse.move(a["x"] + a["width"] / 2, a["y"] + a["height"] / 2); page.mouse.down()
        page.mouse.move(t["x"] + t["width"] / 2, t["y"] + t["height"] / 2, steps=8); page.mouse.up()
    # nodes are placed in a grid row; drag each to avoid overlap if needed
    for i, j in [(0, 1), (1, 2), (2, 3), (2, 4)]:
        connect(i, j)
    page.wait_for_timeout(300)
    n_edges = page.locator(".react-flow__edge").count()
    assert n_edges >= 3, f"expected edges, got {n_edges}"
    page.get_by_label("Design rationale").fill("I cache reads because redirects dominate and the alternative of hitting SQL every time costs latency. TTL may serve stale data briefly. Timeouts and retries protect the database.")
    page.get_by_role("button", name="Evaluate design").click()
    page.wait_for_selector("text=Design score", timeout=10000)
    page.wait_for_selector("text=Offline / simulated")
    page.wait_for_selector("text=System design mastery updated")
    page.screenshot(path=str(OUT / "design_desktop.png"))
    page.get_by_role("button", name="Save", exact=True).click(); page.wait_for_selector("text=Saved")
    with page.expect_download() as d:
        page.get_by_role("button", name="JSON").click()
    assert d.value.suggested_filename.endswith(".json")
    with page.expect_download(timeout=15000) as d2:
        page.get_by_role("button", name="PNG").click()
    assert d2.value.suggested_filename.endswith(".png")
    # reference loads and evaluates well
    page.once("dialog", lambda dlg: dlg.accept())
    page.get_by_role("button", name="Reference").click(); page.wait_for_timeout(500)
    page.get_by_role("button", name="Evaluate design").click(); page.wait_for_selector("text=Design score")
    ctx.close()

    # ---------------- responsive screenshots + overflow
    for name, (w, h) in SIZES.items():
        c = b.new_context(viewport={"width": w, "height": h}); pg = c.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)))
        pg.goto(BASE); pg.get_by_text("Priyanka C. K.").first.click(); pg.wait_for_timeout(600)
        for path in ["/design", "/library?t=os/paging", "/resume"]:
            pg.goto(BASE + path); pg.wait_for_timeout(1500)
            overflow(pg, f"{name} {path}")
            pg.screenshot(path=str(OUT / f"{name}{path.split('?')[0].replace('/', '_')}.png"), full_page=(name == "mobile"))
        c.close()
    b.close()

real_errors = [e for e in dict.fromkeys(errors) if "favicon" not in e]
print("ISSUES:", issues or "none"); print("CONSOLE ERRORS:", real_errors or "none")
sys.exit(1 if issues or real_errors else 0)
