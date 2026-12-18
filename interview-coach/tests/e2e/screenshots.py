"""Screenshot every page at 3 viewports; reports horizontal overflow and console errors."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE = "http://127.0.0.1:3101"
OUT = Path(__file__).parent / "screenshots"; OUT.mkdir(exist_ok=True)
PAGES = ["/", "/interviews", "/coding", "/algorithms", "/design", "/library", "/resume", "/roadmap", "/analytics", "/activity", "/settings"]
SIZES = {"desktop": (1440, 900), "tablet": (1024, 700), "mobile": (390, 844)}
issues = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, (w, h) in SIZES.items():
        ctx = b.new_context(viewport={"width": w, "height": h}); page = ctx.new_page()
        errs = []
        page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errs.append(str(e)))
        page.goto(BASE); page.get_by_text("Priyanka C. K.").first.click(); page.wait_for_timeout(800)
        for path in PAGES:
            page.goto(BASE + path); page.wait_for_timeout(1500)
            ov = page.evaluate("() => { const m=document.querySelector('main'); return [document.documentElement.scrollWidth - innerWidth, m ? m.scrollWidth - m.clientWidth : 0] }")
            if ov[0] > 2 or ov[1] > 2: issues.append(f"{name} {path} overflow {ov}")
            page.screenshot(path=str(OUT / f"{name}{path.replace('/', '_') or '_root'}.png"))
        issues += [f"{name} console: {e[:150]}" for e in dict.fromkeys(errs)]
        ctx.close()
    b.close()
print("\n".join(issues) or "no issues")
