"""Record the title cards and the app flow with Playwright at 1920x1080.
Writes video/out/raw/<name>.webm and video/out/raw/marks.json (scene start offsets in seconds)."""
import json
import shutil
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8765"
OUT = Path(__file__).resolve().parent / "out" / "raw"
OUT.mkdir(parents=True, exist_ok=True)
VIEW = {"width": 1920, "height": 1080}
D = json.loads((OUT.parent / "durations.json").read_text())  # scene -> clip seconds
marks = {}


def new(browser, name):
    ctx = browser.new_context(viewport=VIEW, record_video_dir=str(OUT / name), record_video_size=VIEW, device_scale_factor=1)
    page = ctx.new_page()
    return ctx, page, time.monotonic()


def finish(ctx, page, name):
    path = page.video.path()
    ctx.close()
    shutil.move(path, OUT / f"{name}.webm")
    shutil.rmtree(OUT / name, ignore_errors=True)


def mark(name, t0):
    marks[name] = round(time.monotonic() - t0, 3)


def smooth(page, selector, block="center"):
    page.locator(selector).first.evaluate(f"el => el.scrollIntoView({{behavior:'smooth', block:'{block}'}})")


def alpine(page, js):
    return page.evaluate(f"(() => {{ const a = Alpine.$data(document.body); {js} }})()")


with sync_playwright() as p:
    browser = p.chromium.launch()

    for card, scene in (() if "--app-only" in sys.argv else (("c2", "s2"),) if "--s2-only" in sys.argv else (("c1", "s1"), ("c2", "s2"), ("c3", "s8"))):
        ctx, page, t0 = new(browser, scene)
        page.goto(f"{BASE}/video/cards.html#{card}")
        page.wait_for_function("window.ready === true")
        mark(scene, t0)
        page.wait_for_timeout(int(D[scene] * 1000) + 300)
        marks[scene + "_file"] = scene
        finish(ctx, page, scene)

    if "--s2-only" in sys.argv:
        browser.close()
        old = json.loads((OUT / "marks.json").read_text()); old["s2"] = marks["s2"]
        (OUT / "marks.json").write_text(json.dumps(old, indent=1)); sys.exit(0)
    ctx, page, t0 = new(browser, "app")
    page.goto(BASE + "/")
    page.wait_for_function("window.Alpine && Alpine.$data(document.body).demos.length === 3")
    page.wait_for_timeout(800)

    # Scene 3: hero
    mark("s3", t0)
    page.wait_for_timeout(int(D["s3"] * 1000))

    # Scene 4: Demo 1 reveal, slowed so lights-out lands on "four twenty-two"
    mark("s4", t0)
    page.wait_for_timeout(1300)
    page.click(".demo-card >> nth=0")
    page.wait_for_function("Alpine.$data(document.body).tl")
    alpine(page, "a.tl.timeScale(0.34);")
    page.wait_for_function("Alpine.$data(document.body).stamped === true", timeout=30000)
    page.wait_for_timeout(2600)
    smooth(page, "article.finding:has-text('Panel string voltage')")
    page.wait_for_timeout(int(D["s4"] * 1000) - 0)  # padded; cut to length in the edit

    # Scene 5: show the working on the string-voltage finding
    voc = "article.finding:has-text('Panel string voltage')"
    page.locator(voc).scroll_into_view_if_needed()
    smooth(page, voc, "start")
    page.wait_for_timeout(900)
    mark("s5", t0)
    page.wait_for_timeout(1200)
    page.locator(voc).get_by_role("button", name="Show the working").click()
    page.wait_for_timeout(int(D["s5"] * 1000))

    # Scene 6: Demo 2 range, questions, vendor reply
    page.evaluate("window.scrollTo({top: 0})")
    page.wait_for_timeout(400)
    smooth(page, ".demo-card:nth-of-type(2)")
    page.wait_for_timeout(700)
    mark("s6", t0)
    page.click(".demo-card >> nth=1")
    page.wait_for_function("Alpine.$data(document.body).tl")
    page.wait_for_timeout(2800)
    alpine(page, "a.skipReveal();")
    page.wait_for_timeout(1000)
    smooth(page, "#send")
    page.wait_for_timeout(2600)
    smooth(page, "#reply")
    page.wait_for_timeout(900)
    page.get_by_role("button", name="Use the sample vendor reply").click()
    page.wait_for_timeout(700)
    page.get_by_role("button", name="Update the audit").click()
    page.wait_for_timeout(int(D["s6"] * 1000))

    # Scene 7: back to Demo 1, find the fix, WhatsApp, share card
    page.evaluate("window.scrollTo({top: 0})")
    page.click(".demo-card >> nth=0")
    page.wait_for_function("Alpine.$data(document.body).tl")
    page.wait_for_timeout(300)
    alpine(page, "a.skipReveal();")
    page.wait_for_timeout(800)
    smooth(page, "#fix")
    page.wait_for_timeout(1200)
    mark("s7", t0)
    page.wait_for_timeout(500)
    page.locator("#fix").get_by_role("button", name="Find the fix").click()
    page.wait_for_timeout(4300)
    smooth(page, "#send")
    page.wait_for_timeout(2300)
    page.get_by_label("Make a share card").click()
    page.wait_for_timeout(int(D["s7"] * 1000))
    alpine(page, "return a.fix && a.fix.label")
    finish(ctx, page, "app")
    browser.close()

old = json.loads((OUT / "marks.json").read_text()) if (OUT / "marks.json").exists() else {}
old.update(marks)
marks = old
(OUT / "marks.json").write_text(json.dumps(marks, indent=1))
print(json.dumps(marks))
