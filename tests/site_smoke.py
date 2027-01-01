"""Optional browser smoke test; requires Playwright and a Chromium executable."""
import os, shutil, sys, threading
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parent.parent
(root/"work").mkdir(exist_ok=True)
server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(root/"site")))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),headless=True,args=["--no-sandbox","--disable-dev-shm-usage"])
    context=browser.new_context(viewport={"width":1440,"height":1000},permissions=["clipboard-read","clipboard-write"],accept_downloads=True)
    page=context.new_page();errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url);page.wait_for_selector(".study");assert page.locator(".study").count()==6
    page.screenshot(path=str(root/"work/site-desktop.png"),full_page=True)
    page.locator('[data-style="thermal-ghost"] .choose').click()
    page.select_option("#format","9:16");page.select_option("#length","15");page.fill("#repo","https://github.com/example/motion-engine");page.fill("#concept","A city dissolves into a heat field.")
    value=page.locator("#prompt").input_value()
    for s in ("thermal-ghost","720×1280","--seconds 15","https://github.com/example/motion-engine","A city dissolves"):
        assert s in value,s
    page.click("#copy");assert page.locator("#status").inner_text()=="Prompt copied."
    assert page.evaluate("navigator.clipboard.readText()")==value
    with page.expect_download() as d:page.click("#download")
    assert d.value.suggested_filename=="MOTION-thermal-ghost-prompt.txt"
    # Test actual decoding through browser media events.
    for video in page.locator(".study video").all():
        assert video.evaluate("""v=>new Promise((res,rej)=>{v.addEventListener('loadedmetadata',()=>res(v.duration===6),{once:true});v.addEventListener('error',()=>rej(v.error.message),{once:true});v.load();setTimeout(()=>rej('video timeout'),10000)})""")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors,errors
    mobile=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,device_scale_factor=1)
    mobile.goto(url);mobile.wait_for_selector(".study")
    mobile.screenshot(path=str(root/"work/site-mobile.png"),full_page=True)
    assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
    mobile.locator('[data-style="paper-universe"] .choose').click();assert "paper-universe" in mobile.locator("#prompt").input_value()
    browser.close()
print("PASS: 6 gallery cards and video metadata, desktop/mobile layout, prompt selection/settings, clipboard and download.")
server.shutdown()
