import json
from playwright.sync_api import sync_playwright

OUT = "/home/user/smart-chemistry-lab/docs/screenshots"
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader"])
    page = b.new_page(viewport={"width":1440,"height":900})
    errors=[]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:5173/", wait_until="load")
    page.wait_for_selector(".sidebar", timeout=60000)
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
    page.wait_for_timeout(3000)
    theme0 = page.evaluate("() => document.documentElement.dataset.theme")
    # toggle theme: titlebar button holds sun icon in dark mode, moon in light
    page.evaluate("""() => {
      const btn = document.querySelector('.titlebar .lucide-sun, .titlebar .lucide-moon')?.closest('button');
      btn?.click();
    }""")
    page.wait_for_timeout(1200)
    theme1 = page.evaluate("() => document.documentElement.dataset.theme")
    page.evaluate("""() => { [...document.querySelectorAll('.nav-item')].find(e=>e.textContent.includes('دستیار هوشمند'))?.click(); }""")
    page.wait_for_selector(".chat-input-bar", timeout=120000)
    page.wait_for_timeout(2000)
    if theme1 != "light":
        page.evaluate("""() => {
          const btn = document.querySelector('.titlebar .lucide-sun, .titlebar .lucide-moon')?.closest('button');
          btn?.click();
        }""")
        page.wait_for_timeout(1200)
        theme1 = page.evaluate("() => document.documentElement.dataset.theme")
    page.keyboard.press("Control+b")
    page.wait_for_timeout(900)
    page.screenshot(path=f"{OUT}/v252_assistant_light_collapsed.png")
    print(json.dumps({"theme_before": theme0, "theme_after": theme1, "errors": errors}, ensure_ascii=False))
    b.close()
