"""Optional live Chromium test using ephemeral local fixtures."""
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect
from test_desk import fixture, Store, create_server


def smoke():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        db = Store(tmp, lambda b, decrypt=False:b)
        db.init()
        backend, base = fixture()
        server, url = create_server(db)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(url)
            expect(page.locator('#num')).to_have_text('0')
            page.get_by_text('Ollama',exact=True).click()
            page.fill('#url',base)
            page.click('#query')
            expect(page.locator('.model')).to_have_count(2)
            page.check('#all')
            page.click('#save')
            expect(page.locator('#num')).to_have_text('2')
            page.get_by_text('Unsloth Studio',exact=True).click()
            page.fill('#url',base+'/v1')
            page.fill('#key',backend.fixture_key)
            page.click('#query')
            expect(page.locator('.model')).to_have_count(2)
            page.check('#all')
            page.click('#save')
            expect(page.locator('#num')).to_have_text('4')
            page.on('dialog',lambda d:d.accept())
            page.click('#undo')
            expect(page.locator('#num')).to_have_text('2')
            browser.close()
        finally:
            for s in (backend,server):
                s.shutdown()
                s.server_close()


if __name__=='__main__':
    smoke()
