import json, time
from playwright.sync_api import sync_playwright

def nav_click(page, name):
    page.evaluate("""(n) => {
      const els = [...document.querySelectorAll('.nav-item')];
      const el = els.find(e => e.textContent.includes(n));
      if (el) el.click();
    }""", name)

with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--use-gl=swiftshader","--enable-unsafe-swiftshader"])
    page = b.new_page(viewport={"width":1440,"height":900})
    errors=[]
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:5173/", wait_until="load")
    page.wait_for_selector(".sidebar", timeout=60000)
    page.wait_for_timeout(8000)  # let idle warmup finish

    nav_click(page, "آزمایشگاه مجازی")
    page.wait_for_selector("canvas:visible", timeout=60000)
    page.wait_for_timeout(3000)

    # canvas identity while lab is active
    id1 = page.evaluate("() => { const c=document.querySelector('canvas'); return c ? c.dataset.probeId || (c.dataset.probeId = Math.random().toString(36).slice(2)) : null; }")
    count1 = page.evaluate("() => document.querySelectorAll('canvas').length")

    # flip to dashboard and back, timing only the flip
    t0=time.time(); nav_click(page, "داشبورد"); page.wait_for_timeout(600)
    hidden_visible = page.evaluate("() => [...document.querySelectorAll('canvas')].some(c => c.offsetParent !== null && c.getBoundingClientRect().width > 0)")
    t1=time.time(); nav_click(page, "آزمایشگاه مجازی"); page.wait_for_selector("canvas:visible", timeout=30000)
    flip_ms = round((time.time()-t1)*1000)
    page.wait_for_timeout(1500)
    id2 = page.evaluate("() => { const cs=[...document.querySelectorAll('canvas')]; return cs.map(c=>c.dataset.probeId||'(new)'); }")
    page_id1_alive = page.evaluate("""(id1) => [...document.querySelectorAll('canvas')].some(c => c.dataset.probeId === id1)""", id1)

    # molecule then lab again: lab canvas must be the same element
    nav_click(page, "نمایشگر مولکولی"); page.wait_for_selector("canvas:visible", timeout=60000); page.wait_for_timeout(2500)
    count2 = page.evaluate("() => document.querySelectorAll('canvas').length")
    t2=time.time(); nav_click(page, "آزمایشگاه مجازی"); page.wait_for_selector("canvas:visible", timeout=30000)
    flip2_ms = round((time.time()-t2)*1000)
    id3_alive = page.evaluate("""(id1) => [...document.querySelectorAll('canvas')].some(c => c.dataset.probeId === id1)""", id1)

    # sidebar collapse toggle
    page.keyboard.press("Control+b"); page.wait_for_timeout(500)
    collapsed = page.evaluate("() => document.querySelector('.app-frame')?.className.includes('sidebar-collapsed')")
    sb_w = page.evaluate("() => document.querySelector('.sidebar')?.getBoundingClientRect().width")
    page.keyboard.press("Control+b"); page.wait_for_timeout(500)
    expanded = page.evaluate("() => document.querySelector('.app-frame')?.className.includes('sidebar-collapsed')")
    sb_w2 = page.evaluate("() => document.querySelector('.sidebar')?.getBoundingClientRect().width")

    # statusbar present with engine + pH
    status = page.evaluate("() => document.querySelector('.statusbar')?.textContent?.trim().slice(0,120)")

    # assistant: context menu on an existing message (seed via UI if empty -> check menu infra exists by right-clicking composer bubble area is skipped; just verify chat loads)
    nav_click(page, "دستیار هوشمند"); page.wait_for_timeout(4000)
    chat_ok = page.evaluate("() => !!document.querySelector('.chat-input-bar')")

    # palette keyboard shortcut Ctrl+1 -> lab
    page.keyboard.press("Control+1"); page.wait_for_timeout(1200)
    nav_now = page.evaluate("() => document.querySelector('.nav-item.active')?.textContent?.trim()")

    print(json.dumps({
        "lab_canvas_id": id1, "same_canvas_after_dashboard_roundtrip": page_id1_alive,
        "same_canvas_after_molecule_roundtrip": id3_alive,
        "canvas_count_lab_only": count1, "canvas_count_lab_plus_molecule": count2,
        "flip_back_ms": flip_ms, "flip_back_after_molecule_ms": flip2_ms,
        "canvas_visible_on_dashboard": hidden_visible,
        "sidebar_collapsed_class": collapsed, "sidebar_width_collapsed": sb_w,
        "sidebar_expanded_again": not expanded, "sidebar_width_expanded": sb_w2,
        "statusbar_text": status, "chat_input_present": chat_ok,
        "ctrl1_active_nav": nav_now, "page_errors": errors,
    }, ensure_ascii=False, indent=1))
    b.close()
