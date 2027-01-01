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


server = ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(Quiet, directory=str(root / "site"))
)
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
    p.goto(url + "visuals.html")
    p.set_default_timeout(5000)
    assert p.locator(".study").count() == 12
    p.screenshot(path=str(root / "work/site-desktop.png"))
    p.locator("#watch").click()
    p.wait_for_function('document.querySelector("#screen video").currentTime > 0.1')
    p.keyboard.press("Escape")
    for b in p.locator(".study").all():
        k = b.get_attribute("data-style")
        b.click()
        p.wait_for_function('document.querySelector("#clip").currentTime > 0.1')
        assert p.locator("#clip").evaluate("(v)=> v.duration") == 6
        assert (
            p.locator("#prompt").input_value().strip()
            == (root / "prompts" / (k + ".txt")).read_text().strip()
        )
        p.locator("#copy").click()
        assert (
            p.evaluate("navigator.clipboard.readText()")
            == p.locator("#prompt").input_value()
        )
        p.keyboard.press("Escape")
    p.locator("#categories button").get_by_text("Abstract").click()
    assert p.locator(".study:visible").count() == 3
    p.fill("#search", "thermal")
    assert p.locator(".study:visible").count() == 1
    p.locator(".study:visible").click()
    p.select_option("#ratio", "9:16")
    p.select_option("#duration", "15")
    p.select_option("#mood", "dark")
    p.fill("#concept", "A city dissolves into a heat field.")
    p.locator("#copy").click()
    value = p.evaluate("navigator.clipboard.readText()")
    assert all(
        v in value
        for v in [
            "thermal-ghost",
            "heat field",
            "720x1280",
            "--seconds 15",
            "--mood dark",
            "maraljinmendee-netizen/motion-engine",
        ]
    )
    p.screenshot(path=str(root / "work/studio.png"))
    p.keyboard.press("Escape")
    p.locator("#master").click()
    assert (
        p.evaluate("navigator.clipboard.readText()").strip()
        == (root / "prompts/visual-master.txt").read_text().strip()
    )
    p.set_viewport_size({"width": 375, "height": 812})
    p.reload()
    p.evaluate("window.scrollTo(0,0)")
    p.screenshot(path=str(root / "work/site-phone.png"))
    assert p.evaluate("document.documentElement.scrollWidth<=375")
    p.locator(".study").first.click()
    assert p.locator("#studio").evaluate("(v)=>v.scrollWidth<=v.clientWidth")
    p.locator("#copy").click()
    p.locator("#studio button.close").click()
    assert not errors, errors
    browser.close()
server.shutdown()
print(
    "12 clip playbacks and preset prompts, film playback, filters, settings, clipboard, master and mobile layout passed."
)
