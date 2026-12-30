import json, time, sys
from playwright.sync_api import sync_playwright

# page: (nav label, ready selector)
PAGES = [
    ("آزمایشگاه مجازی", "canvas:visible"),
    ("بانک مواد PubChem", "text=بانک مواد شیمیایی"),
    ("مواد ذخیره‌شده", "text=مدیریت مواد موجود"),
    ("نمایشگر مولکولی", "canvas:visible"),
    ("دستیار هوشمند", ".chat-layout"),
    ("تاریخچه آزمایش‌ها", "text=تاریخچه آزمایش‌ها"),
    ("گزارش و خروجی", "_echarts"),
    ("تنظیمات", "text=زبان و ظاهر"),
    ("داشبورد", "text=نمای کلی آزمایشگاه"),
]


def nav_click(page, label):
    page.evaluate("""(label) => {
      const els = [...document.querySelectorAll('span')];
      const el = els.find(e => e.textContent.trim() === label);
      (el?.closest('button') || el)?.click();
    }""", label)

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    t0 = time.time()
    page.goto("http://127.0.0.1:5173/", wait_until="load", timeout=120000)
    page.wait_for_selector("text=نمای کلی آزمایشگاه", timeout=60000)
    t_interactive = (time.time() - t0) * 1000
    nav_timing = page.evaluate("""() => {
      const n = performance.getEntriesByType('navigation')[0];
      return n ? {duration: n.duration, domInteractive: n.domInteractive, load: n.loadEventEnd, transfer: n.transferSize} : null;
    }""")
    print(f"cold_start_to_dashboard_interactive_ms={t_interactive:.0f}")
    print("navigation_timing=", json.dumps(nav_timing))

    visits = {}
    for round_no in (1, 2):
        for label, sel in PAGES:
            t = time.time()
            nav_click(page, label)
            if sel == "_echarts":
                page.wait_for_selector("canvas:visible", timeout=30000)
            else:
                page.wait_for_selector(sel, timeout=30000)
            page.wait_for_timeout(400)
            ms = (time.time() - t) * 1000
            visits[f"r{round_no}:{label}"] = round(ms)
            print(f"visit{round_no} {label}: {ms:.0f} ms")

    # Lab FPS over 3s (headless software GL caveat)
    nav_click(page, "آزمایشگاه مجازی")
    page.wait_for_selector("canvas:visible", timeout=30000)
    page.wait_for_timeout(2500)
    fps = page.evaluate("""() => new Promise((resolve) => {
      let frames = 0; const start = performance.now();
      function tick(){ frames++; if (performance.now() - start < 3000) requestAnimationFrame(tick); else resolve(frames/3); }
      requestAnimationFrame(tick);
    })""")
    print(f"lab_fps_3s_avg={fps:.1f}")
    print("page_errors:", errs[:5])
    browser.close()
print("PERF_DONE")
