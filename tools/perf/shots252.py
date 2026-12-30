import json
from playwright.sync_api import sync_playwright

OUT = "/home/user/smart-chemistry-lab/docs/screenshots"
def nav_click(page, name):
    page.evaluate("""(n) => { [...document.querySelectorAll('.nav-item')].find(e=>e.textContent.includes(n))?.click(); }""", name)

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader"])
    page = b.new_page(viewport={"width":1440,"height":900})
    errors=[]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:5173/", wait_until="load")
    page.wait_for_selector(".sidebar", timeout=60000)
    page.wait_for_timeout(6000)

    # seed a realistic chat session for assistant shots
    page.evaluate("""() => {
      const sid = 'shots-session';
      localStorage.setItem('scl-chat-sessions-v2', JSON.stringify([{id: sid, title: 'pH titration', createdAt: new Date().toISOString()}]));
      localStorage.setItem('scl-chat-messages-v2', JSON.stringify({[sid]: [
        {id:'m1', role:'user', content:'اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم pH چقدر می‌شود؟'},
        {id:'m2', role:'assistant', content:'بر اساس داده موتور علمی آزمایشگاه:\\n\\n| حجم باز افزوده (mL) | pH |\\n|---|---|\\n| ۲٫۰ | ۱٫۰۷۰ |\\n| ۴٫۰ | ۱٫۱۴۰ |\\n\\nنقطه هم‌ارزی در ۲۵ mL است؛ برای رسیدن به آن ۲۱ mL دیگر لازم است.'},
      ]}));
    }""")
    page.reload(wait_until="load")
    page.wait_for_selector(".sidebar", timeout=60000)
    page.wait_for_timeout(4000)

    page.screenshot(path=f"{OUT}/v252_dashboard.png")

    nav_click(page, "آزمایشگاه مجازی")
    page.wait_for_selector("canvas:visible", timeout=120000)
    page.wait_for_timeout(4000)
    page.screenshot(path=f"{OUT}/v252_lab.png")

    nav_click(page, "نمایشگر مولکولی")
    page.wait_for_selector("canvas:visible", timeout=120000)
    page.wait_for_timeout(4000)
    page.screenshot(path=f"{OUT}/v252_molecule.png")

    nav_click(page, "دستیار هوشمند")
    page.wait_for_selector(".chat-input-bar", timeout=120000)
    page.wait_for_timeout(3000)
    page.screenshot(path=f"{OUT}/v252_assistant_dark.png")

    # light theme via titlebar toggle (moon icon in dark mode)
    page.evaluate("() => { document.querySelector('.lucide-moon')?.closest('button')?.click(); }")
    page.wait_for_timeout(1200)
    # collapse sidebar
    page.keyboard.press("Control+b")
    page.wait_for_timeout(900)
    page.screenshot(path=f"{OUT}/v252_assistant_light_collapsed.png")

    # command palette
    page.keyboard.press("Control+k")
    page.wait_for_timeout(1000)
    page.screenshot(path=f"{OUT}/v252_command_palette.png")
    page.keyboard.press("Escape")
    page.keyboard.press("Control+b")

    print(json.dumps({"errors": errors}, ensure_ascii=False))
    b.close()
