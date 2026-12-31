#!/usr/bin/env python3
"""Opens the site in headless Chromium, takes the preview screenshots and checks behaviour.

    python3 scripts/check_page.py                # everything, one part after another
    python3 scripts/check_page.py desktop phone  # just these parts

Parts: desktop, walls, phone, sizes, speed. They share nothing, so they can run side by side, except
`speed`, which measures frame rate and wants the machine to itself. Screenshots go to _preview/;
any failure exits non-zero.

Needs numpy, Pillow, playwright and /usr/bin/chromium.
"""
from __future__ import annotations

import functools
import http.server
import io
import sys
import threading
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_preview"
FPS = """(ms) => new Promise((done) => {
  const gaps = []; let last = performance.now(); const end = last + ms;
  const step = (now) => { gaps.push(now - last); last = now; now < end ? requestAnimationFrame(step) : done(gaps.slice(1)); };
  requestAnimationFrame(step);
})"""
failures = []


def check(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        failures.append(what)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def frames(page, label, ms=2500):
    gaps = sorted(page.evaluate(FPS, ms))
    mean, p95 = sum(gaps) / len(gaps), gaps[int(len(gaps) * 0.95)]
    print(f"      {label}: {1000 / mean:.0f} fps, 95th percentile frame {p95:.1f} ms")
    return 1000 / mean


def yaw_ink(page, toy):
    """A cheap fingerprint of what a toy's canvas shows."""
    return page.evaluate("""(id) => { const from = document.querySelector(`[data-toy="${id}"]`).closest('li').querySelectorAll('canvas')[1];
      const c = Object.assign(document.createElement('canvas'), { width: from.width, height: from.height });
      const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(from, 0, 0);
      return g.getImageData(0, 0, c.width, c.height).data.reduce((a, v, i) => (a * 31 + v * (i % 97)) % 1000003, 7); }""", toy)


PHONE = {"viewport": {"width": 390, "height": 844}, "device_scale_factor": 3, "is_mobile": True, "has_touch": True}


def desktop(visit):
    page = visit(viewport={"width": 1440, "height": 900})
    page.screenshot(path=OUT / "desktop_top.png")
    total = page.locator(".toy").count()
    near = page.locator("#toys .near").count()
    height = page.evaluate("document.documentElement.scrollHeight")
    check(total == 27, f"{total} toys on a {height}px shelf")
    check(near < total, f"only {near} of {total} are live at the top")
    check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "no sideways scroll")
    far = yaw_ink(page, "resume")
    page.wait_for_timeout(400)
    check(far == yaw_ink(page, "resume"), "off-screen toys are not redrawn")
    page.mouse.move(1420, 450)
    page.mouse.wheel(0, 700)
    page.wait_for_timeout(900)
    check(page.evaluate("scrollY") > 600, "mouse wheel scrolls")
    page.screenshot(path=OUT / "desktop_scrolled.png")
    page.evaluate("scrollTo(0, 1e6)")
    page.wait_for_timeout(1500)
    page.screenshot(path=OUT / "desktop_bottom.png")
    page.evaluate("scrollTo(0, 0)")
    page.wait_for_timeout(300)

    # hover, wheel over a toy, drag, click
    box = page.locator('[data-toy="nom"]').bounding_box()
    cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    page.mouse.move(cx, cy)
    page.wait_for_timeout(500)
    check(page.locator("#tip.on strong").inner_text() == "nom", "hover shows the balloon")
    page.screenshot(path=OUT / "desktop_hover.png")
    check(page.locator("#tip-preview.on").count() == 0, "no preview window for a toy without a picture")
    page.locator('[data-toy="mirror"]').hover()
    page.wait_for_selector("#tip-preview.on img")
    page.wait_for_timeout(300)
    page.screenshot(path=OUT / "desktop_preview.png")
    tip, peek = page.locator("#tip").bounding_box(), page.locator("#tip-preview").bounding_box()
    check(tip["x"] + tip["width"] <= peek["x"] or peek["x"] + peek["width"] <= tip["x"], "the preview sits beside the balloon")
    page.mouse.move(cx, cy)
    page.wait_for_timeout(300)
    page.mouse.down()
    for i in range(12):
        page.mouse.move(cx + i * 9, cy)
        page.wait_for_timeout(12)
    check(page.locator(".toy.held").count() == 1 and page.evaluate("scrollY") == 0, "mouse drag spins and does not scroll")
    page.mouse.up()
    page.wait_for_timeout(200)
    check(len(page.context.pages) == 1, "a drag does not open the link")
    page.context.route("https://**", lambda r: r.fulfill(body="ok"))
    with page.context.expect_page() as opened:
        page.mouse.click(cx, cy)
    check(opened.value.url == "https://github.com/matchcase/nom", "a click does")
    opened.value.close()
    page.mouse.move(cx, cy)
    page.mouse.wheel(0, 500)
    page.wait_for_timeout(900)
    check(page.evaluate("scrollY") > 400, "the wheel scrolls with the pointer on a toy")
    page.mouse.move(2, 500)
    page.locator('[data-toy="resume"]').focus()
    page.wait_for_timeout(500)
    seen = page.locator('[data-toy="resume"]').bounding_box()
    check(0 < seen["y"] < 900, "keyboard focus scrolls a toy into view")

    # pause means no work
    page.evaluate("document.activeElement.blur(); scrollTo(0, 0)")
    page.locator("#spin").click()
    page.mouse.move(2, 500)
    page.wait_for_timeout(5000)
    still = yaw_ink(page, "nom")
    page.wait_for_timeout(500)
    check(still == yaw_ink(page, "nom"), "paused toys are not redrawn")
    page.locator("#spin").click()
    check(page.problems == [], f"desktop console clean {page.problems}")


def walls(visit):
    page = visit(viewport={"width": 1440, "height": 900})
    # wallpapers: a look at each, then bare walls must repeat exactly at an odd scroll offset
    sizes = {"teal": 32, "sky": 64, "meadow": 48, "lace": 32}
    for wall in sizes:
        page.locator(f'.swatch[data-wall="{wall}"]').click()
        page.wait_for_timeout(300)
        page.screenshot(path=OUT / f"wall_{wall}.png")
    page.add_style_tag(content="body > * { opacity: 0 !important }")
    page.evaluate("scrollTo(0, 777)")
    for wall, size in sizes.items():
        page.evaluate("(w) => { document.documentElement.dataset.wall = w; }", wall)
        page.wait_for_timeout(200)
        shot = Image.open(io.BytesIO(page.screenshot(clip={"x": 0, "y": 0, "width": 1400, "height": 900}))).convert("RGB")
        px, step = np.asarray(shot), size * 3
        check((px[step:] == px[:-step]).all() and (px[:, step:] == px[:, :-step]).all(), f"{wall} wallpaper is seamless while scrolled")
    check(page.problems == [], f"wallpaper console clean {page.problems}")


def phone(visit):
    page = visit(**PHONE)
    page.screenshot(path=OUT / "mobile_top.png")
    cdp = page.context.new_cdp_session(page)

    def swipe(x, y, dx, dy, hold=0):
        touch = lambda kind, px, py: cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": [] if kind == "touchEnd" else [{"x": px, "y": py}]})
        touch("touchStart", x, y)
        page.wait_for_timeout(hold)
        for i in range(1, 13):
            touch("touchMove", x + dx * i / 12, y + dy * i / 12)
            page.wait_for_timeout(16)
        held = page.locator(".toy.held").count()
        touch("touchEnd", 0, 0)
        page.wait_for_timeout(700)
        return held

    def middle(toy):
        b = page.locator(f'[data-toy="{toy}"]').bounding_box()
        return b["x"] + b["width"] / 2, b["y"] + b["height"] / 2

    held = swipe(*middle("buildq"), 0, -260)
    moved = page.evaluate("scrollY")
    check(held == 0 and moved > 150, f"swiping up on a toy scrolls ({moved:.0f}px)")
    page.evaluate("scrollTo(0, 0)")
    page.wait_for_timeout(300)
    held = swipe(*middle("nom"), 120, 6)
    check(held == 1 and page.evaluate("scrollY") == 0, "swiping sideways spins the toy")
    held = swipe(*middle("nom"), 10, -120, hold=350)
    check(held == 1 and page.evaluate("scrollY") == 0, "a held toy tumbles freely")
    check(len(page.context.pages) == 1, "neither opens a link")
    page.evaluate("scrollTo(0, 1100)")
    page.wait_for_timeout(1500)
    page.screenshot(path=OUT / "mobile_scrolled.png")
    page.evaluate("scrollTo(0, 1e6)")
    page.wait_for_timeout(1200)
    page.screenshot(path=OUT / "mobile_bottom.png")
    check(page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "no sideways scroll on a phone")
    check(page.problems == [], f"phone console clean {page.problems}")


def sizes(visit):
    for w, h in ((1920, 1080), (1280, 720), (820, 1180), (320, 568), (2560, 1440)):
        page = visit(viewport={"width": w, "height": h})
        page.screenshot(path=OUT / f"size_{w}.png")
        check(page.problems == [] and page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{w}x{h}")


def speed(visit):
    page = visit(viewport={"width": 1440, "height": 900})
    frames(page, "desktop idle")
    cdp = page.context.new_cdp_session(page)
    for rate in (1, 4):
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": rate})
        page.evaluate("scrollTo(0, 0)")
        page.evaluate("(() => { let n = 0; const go = () => { scrollBy(0, 9); if (n++ < 200) requestAnimationFrame(go); }; go(); })()")
        fps = frames(page, f"desktop while scrolling, {rate}x slower CPU")
        check(fps > 50, f"scrolls at a steady rate at {rate}x")
    page = visit(**PHONE)
    page.context.new_cdp_session(page).send("Emulation.setCPUThrottlingRate", {"rate": 4})
    check(frames(page, "phone, 4x slower CPU") > 50, "a slow phone keeps up")


PARTS = {"desktop": desktop, "walls": walls, "phone": phone, "sizes": sizes, "speed": speed}


def main() -> None:
    parts = sys.argv[1:] or list(PARTS)
    if unknown := set(parts) - set(PARTS):
        sys.exit(f"unknown: {', '.join(unknown)} (pick from {', '.join(PARTS)})")
    OUT.mkdir(exist_ok=True)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/chromium", ignore_default_args=["--hide-scrollbars"])

        def visit(**options):
            page = browser.new_context(**options).new_page()
            page.problems = []
            page.on("console", lambda m: page.problems.append(m.text) if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: page.problems.append(str(e)))
            page.on("requestfailed", lambda r: page.problems.append(r.url))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.wait_for_selector("html.live")
            page.wait_for_timeout(2500)
            return page

        for part in parts:
            PARTS[part](visit)
        browser.close()
    server.shutdown()
    if failures:
        sys.exit(f"{len(failures)} failed")


if __name__ == "__main__":
    main()
