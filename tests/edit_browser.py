"""Optional gallery smoke test. Run with Playwright and system Chromium in an isolated cloud."""

import shutil, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent.parent
(root / "work").mkdir(exist_ok=True)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def copyfile(self, *args):
        try:
            super().copyfile(*args)
        except (ConnectionResetError, BrokenPipeError):
            pass


server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(root)))
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=shutil.which("chromium"), headless=True
    )
    context = browser.new_context(
        viewport={"width": 1440, "height": 960},
        permissions=["clipboard-read", "clipboard-write"],
    )
    p = context.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    import json

    p.goto(url + "site/classic.html")
    p.set_default_timeout(8000)
    assert p.locator(".frame").count() == 148
    p.evaluate("document.fonts.ready")
    p.screenshot(path=str(root / "work/edit-desktop.png"))
    for key in ["watch", "reel"]:
        p.click("#" + key)
        p.wait_for_function('document.querySelector("#clip").currentTime > .07')
        p.click("#full")
        p.wait_for_function("document.fullscreenElement !== null")
        p.evaluate("document.exitFullscreen()")
        p.click("#preview .x")
    p.click("#filters button[data-category=Typography]")
    assert p.locator(".frame").count() == 28
    p.fill("#search", "Karaoke")
    p.locator(".frame").first.click()
    p.wait_for_function('document.querySelector("#clip").currentTime > .07')
    p.click("#add")
    p.keyboard.press("Escape")
    p.fill("#search", "")
    p.click("#filters button[data-category=All]")
    for k in ["velocity", "tear", "signal", "glitch-cut", "steel", "ramp"]:
        p.click(f'[data-key="{k}"]')
    p.click("#open")
    p.select_option("#ratio", "9:16")
    p.select_option("#language", "mn")
    p.fill("#notes", "Үүр цайтал")
    p.click("#copy")
    value = p.evaluate("navigator.clipboard.readText()")
    assert value == p.locator("#prompt").input_value()
    r = json.loads(value.split("work/recipe.json\n")[1].split("\n\nEXECUTE")[0])
    assert (
        r["effects"] == ["tear", "signal"]
        and r["language"] == "mn"
        and r["width"] == 720
        and r["height"] == 1280
        and r["typography"] == ["karaoke"]
        and r["template"] == "velocity"
    )
    (root / "work/browser-prompt.txt").write_text(value)
    p.click("#more")
    p.set_viewport_size(dict(width=375, height=812))
    p.reload()
    p.evaluate("window.scrollTo(0,0)")
    p.screenshot(path=str(root / "work/edit-mobile.png"))
    assert p.evaluate("document.documentElement.scrollWidth<=375")
    p.click("#open")
    assert p.locator("#builder").evaluate("(v)=>v.scrollWidth<=v.clientWidth")
    p.keyboard.press("Escape")
    p.set_viewport_size(dict(width=1280, height=720))
    for i, b in enumerate(p.locator(".frame").all()):
        b.click()
        p.wait_for_function('document.querySelector("#clip").currentTime > .03')
        p.click("#configure")
        assert p.locator("#prompt").input_value()
        p.click("#builder .x")
    assert not errors, errors
    print("148 previews, 2 films, fullscreen, clipboard, recipe, mobile OK")
    browser.close()
server.shutdown()
