import json
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader"])
    page = b.new_page(viewport={"width":1440,"height":900})
    errors=[]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:5173/", wait_until="load")
    page.wait_for_selector(".sidebar", timeout=60000)
    page.evaluate("""() => {
      const sid = 'probe-session-1';
      localStorage.setItem('scl-chat-sessions-v2', JSON.stringify([{id: sid, title: 'probe', createdAt: new Date().toISOString()}]));
      localStorage.setItem('scl-chat-messages-v2', JSON.stringify({[sid]: [
        {id:'m1', role:'user', content:'سلام، pH اسید هیدروکلریک ۰٫۱ مولار چقدر است؟'},
        {id:'m2', role:'assistant', content:'pH آن برابر ۱٫۰۰ است.\\n\\n```scl-actions\\n{\"actions\":[]}\\n```'},
      ]}));
    }""")
    page.reload(wait_until="load")
    page.wait_for_selector(".sidebar", timeout=60000)
    page.evaluate("""() => { [...document.querySelectorAll('.nav-item')].find(e=>e.textContent.includes('دستیار هوشمند'))?.click(); }""")
    page.wait_for_selector(".chat-row", timeout=120000)
    page.wait_for_timeout(1000)
    box = page.locator(".chat-row.assistant").first.bounding_box()
    page.mouse.click(box["x"]+60, box["y"]+15, button="right")
    page.wait_for_timeout(800)
    menu = page.evaluate("() => { const m=document.querySelector('.ctx-menu'); return m ? m.textContent.trim().slice(0,80) : null; }")
    # click copy item
    page.locator(".ctx-menu button").first.click()
    page.wait_for_timeout(500)
    after = page.evaluate("() => !!document.querySelector('.ctx-menu')")
    print(json.dumps({"ctx_menu_text": menu, "closed_after_copy": not after, "page_errors": errors}, ensure_ascii=False))
    b.close()
