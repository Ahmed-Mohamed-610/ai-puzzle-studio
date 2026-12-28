"""Optional end-to-end browser check; requires Python Playwright and Chromium."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
@contextmanager
def server():
    handler=partial(SimpleHTTPRequestHandler,directory=str(ROOT/'demo'))
    httpd=ThreadingHTTPServer(('127.0.0.1',0),handler)
    thread=Thread(target=httpd.serve_forever,daemon=True);thread.start()
    try:yield f'http://127.0.0.1:{httpd.server_port}/'
    finally:httpd.shutdown();httpd.server_close();thread.join()

with server() as url, sync_playwright() as p:
    executable=os.environ.get("CHROMIUM_PATH")
    opts={"headless":True,"args":["--no-sandbox"]}
    if executable:opts["executable_path"]=executable
    browser=p.chromium.launch(**opts)
    for width,height in [(1440,1100),(390,844)]:
        page=browser.new_page(viewport={"width":width,"height":height},device_scale_factor=1)
        errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(url,wait_until="networkidle")
        page.locator("#compare").click()
        page.locator("#puzzle-status").get_by_text("A* Search solved in 3 moves", exact=False).wait_for(timeout=20000)
        assert page.locator("#comparison tr").count()==3
        page.get_by_role("button",name="Replay Breadth-first").click()
        assert page.locator("#puzzle-status").get_by_text("Breadth-first solved in 3 moves",exact=False).count()==1
        assert page.locator("#puzzle-metrics strong").nth(1).inner_text()=="11"
        page.get_by_role("button",name="Replay A* Search").click()
        page.locator("#next").click();assert page.locator("#step").inner_text()=="Step 1 / 3"
        page.locator("#progress").fill("3");assert page.locator("#step").inner_text()=="Step 3 / 3"
        assert page.locator("#puzzle-board .tile.correct").count()==9
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if width==1440:
            page.screenshot(path=str(ROOT/'docs/screenshots/01-search.png'),full_page=True)
            page.set_viewport_size({"width":1440,"height":900})
            page.evaluate("window.scrollTo(0, 420)")
            page.screenshot(path=str(ROOT/'docs/screenshots/04-cover.png'))
            page.set_viewport_size({"width":1440,"height":1100})
        page.locator("#bad").click();page.locator("#run-puzzle").click()
        page.locator("#puzzle-status").get_by_text("Unsolvable parity",exact=False).wait_for()
        # Start and stop in one browser event loop: no stale result can replace status.
        page.locator("#reset").click()
        page.evaluate("document.querySelector('#compare').click(); document.querySelector('#stop-puzzle').click()")
        assert "Search stopped" in page.locator("#puzzle-status").inner_text()
        # Keyboard tab navigation and concurrency: an independent Sudoku reset
        # must not cancel the puzzle run.
        page.evaluate("document.querySelector('#compare').click(); document.querySelector('#tab-sudoku').click(); document.querySelector('[data-preset=classic]').click()")
        page.locator("#puzzle-status").get_by_text("A* Search solved in 3 moves",exact=False).wait_for(state="attached",timeout=20000)
        page.locator("#tab-sudoku").focus();page.keyboard.press("ArrowLeft")
        assert page.locator("#tab-puzzle").get_attribute("aria-selected")=="true"
        page.keyboard.press("ArrowRight")
        assert page.locator("#tab-sudoku").get_attribute("aria-selected")=="true"
        page.locator("#check-uniqueness").check();page.locator("#run-sudoku").click()
        page.locator("#sudoku-status").get_by_text("Valid solution found",exact=False).wait_for(timeout=20000)
        assert page.locator("#sudoku-board .solved").count()==51
        assert "exactly one solution" in page.locator("#uniqueness").inner_text()
        assert "No branches needed" in page.locator("#branch-trace").inner_text()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        if width==1440:page.screenshot(path=str(ROOT/'docs/screenshots/02-sudoku.png'),full_page=True)
        else:page.screenshot(path=str(ROOT/'docs/screenshots/03-mobile.png'),full_page=True)
        page.locator("#clear-sudoku").click();page.locator("#run-sudoku").click()
        page.locator("#uniqueness").get_by_text("Multiple solutions exist",exact=False).wait_for(timeout=20000)
        assert "MRV" in page.locator("#branch-trace").inner_text()
        page.locator("[data-preset=challenge]").click()
        cell=page.locator("#sudoku-board input")
        cell.nth(0).fill("9");cell.nth(1).fill("9")
        page.locator("#run-sudoku").click()
        assert "Conflicting givens" in page.locator("#sudoku-status").inner_text()
        assert cell.nth(0).get_attribute("aria-invalid")=="true"
        assert cell.nth(1).get_attribute("aria-invalid")=="true"
        cell.nth(0).focus();page.keyboard.press("ArrowRight")
        assert cell.nth(1).evaluate("el => document.activeElement === el")
        assert not errors,errors
        print(f"PASS browser {width}x{height}: compare and strategy replay, stop, independent solver jobs, keyboard navigation, Sudoku uniqueness and conflicts, no overflow or page errors")
        page.close()
    browser.close()
