# برنامه مهاجرت — QML به Tauri + React

تاریخ: 2026-12-29
مبدأ: شاخه `qml-rebuild` کامیت `85685d57d0a7f8b9e74ea237421574903211aafd`
مقصد: شاخه `tauri-react` در همان مخزن

## ۱. قاعده مهاجرت

رابط نمایش جایگزین می‌شود، منطق علمی نه. شاخه‌های `main` و `qml-rebuild`
تا سبز شدن بیلد Tauri در GitHub Actions دست نخورده می‌مانند. پوشه‌های
`desktop` و `legacy` در شاخه جدید برای مرجع و بازگشت باقی می‌مانند؛ محصول
نهایی از `src/` و `src-tauri/` اجرا می‌شود.

## ۲. نگاشت صفحه‌به‌صفحه QML به React

| صفحه QML در `desktop/qml/pages/` | صفحه React | وضعیت انتقال |
| --- | --- | --- |
| `DashboardPage.qml` | `src/pages/DashboardPage.tsx` | شاخص‌ها، آزمایش جاری، نمودار و اخیرها از `dashboard` |
| `LabPage.qml` | `src/pages/VirtualLabPage.tsx` | اسید، باز، شناساگر، دما، همزن، افزودن باز و ذخیره |
| `PubChemPage.qml` | `src/pages/PubChemPage.tsx` | جست‌وجوی واقعی، جزئیات کامل و افزودن ماده |
| `MaterialsPage.qml` | `src/pages/SavedMaterialsPage.tsx` | جست‌وجو، فیلتر، ویرایش، حذف، وارد/خروجی |
| `MoleculePage.qml` | `src/pages/MoleculePage.tsx` | Ball-and-Stick، Space-Filling و Stick از SDF |
| `AssistantPage.qml` | `src/pages/AssistantPage.tsx` | گفت‌وگوی تمام‌عرض، Markdown، فرمول، Copy/Retry |
| `HistoryPage.qml` | `src/pages/HistoryPage.tsx` | فهرست، جزئیات، نمودار نقاط و بازیابی |
| `ReportsPage.qml` | `src/pages/ReportsPage.tsx` | پیش‌نمایش و JSON/CSV/Excel/PDF/PNG/Markdown |
| `SettingsPage.qml` | `src/pages/SettingsPage.tsx` | زبان، تم، AI، PubChem و تست موتور |

## ۳. نگاشت معماری

| لایه قدیم | جایگزین جدید | سرنوشت |
| --- | --- | --- |
| `desktop/src/engine_client.cpp` | `src-tauri/src/lib.rs` | بازنویسی روی همان پروتکل JSON-Lines |
| `desktop/src/app_bridge.cpp` | `src/services/engine.ts` | قرارداد TypeScript با دو پیاده‌سازی Tauri و مرورگر |
| `desktop/qml/` | `src/` | جایگزینی کامل رابط |
| نمودار Canvas در QML | `TitrationChart` با ECharts | تعویض نمایش، داده از همان `curve` موتور |
| صحنه Qt Quick 3D | صحنه‌های React Three Fiber | هندسه رویه‌ای داخلی، بدون مدل خارجی |
| `engine/engine_main.py` | همان فایل + `materials.importRows` | حفظ کامل به‌علاوه یک متد افزایشی |
| `modules/` و `database/` | بدون تغییر | هسته علمی و SQLite دست‌نخورده |

## ۴. مراحل اجرا و وضعیت

| مرحله | کار | وضعیت |
| --- | --- | --- |
| ۱ | حسابرسی `qml-rebuild` و ثبت کامیت مرجع | انجام شد؛ `docs/REPOSITORY_AUDIT.md` |
| ۲ | فهرست قابلیت‌ها و وضعیت واقعی هرکدام | انجام شد در گزارش حسابرسی |
| ۳ | تحقیق فناوری و مجوزها | انجام شد؛ `docs/TECHNOLOGY_RESEARCH.md` |
| ۴ | معماری Tauri و قرارداد Engine | انجام شد؛ `docs/ARCHITECTURE.md` |
| ۵ | Design System و پوسته اصلی | انجام شد؛ `docs/DESIGN_SYSTEM.md` |
| ۶ | پیاده‌سازی هر ۹ صفحه | انجام شد |
| ۷ | اتصال موتور Python و SQLite از طریق Rust | انجام شد در کد Rust؛ تأیید با بیلد ویندوز CI |
| ۸ | سه‌بعدی آزمایشگاه و مولکول و نمودارها | انجام شد با اجرای واقعی مرورگر |
| ۹ | ساخت فرانت‌اند و تست TypeScript/Python | انجام شد؛ `docs/TEST_REPORT.md` |
| ۱۰ | اسکرین‌شات واقعی و اصلاح بصری | انجام شد؛ `docs/UI_QUALITY_REPORT.md` |
| ۱۱ | بیلد دسکتاپ ویندوز در GitHub Actions | انجام شد؛ اجرای موفق 52551783155 با Artifact نصب‌کننده ویندوز |
| ۱۲ | انتقال به شاخه اصلی | آماده انتقال پس از تأیید صاحب مخزن؛ شاخه `main` تا آن لحظه دست‌نخورده می‌ماند |

## ۵. ریسک‌ها و کنترل آن‌ها

| ریسک | کنترل |
| --- | --- |
| شکست Sidecar منجمد Python در ویندوز | اسموک تست جداگانه قبل و بعد از بیلد Tauri در CI؛ فال‌بک اسکریپتی فقط برای توسعه |
| تفاوت رفتار مرورگر و دسکتاپ | یک قرارداد `engineCall` برای هر دو؛ مسیر دسکتاپ مرجع حقیقت است |
| از دست رفتن داده SQLite | فایل دیتابیس و اسکیما بدون تغییر؛ مسیر در پوشه داده برنامه ثابت می‌ماند |
| سنگین شدن بار اولیه | بارگذاری تنبل هر نه صفحه و جداسازی چانک‌های Three و ECharts |
| شاخه `qml` با نام فرضی مأموریت وجود نداشت | شاخه واقعی `qml-rebuild` مبنا قرار گرفت و `main` نیز بررسی شد |

## ۶. معیار انتقال به شاخه اصلی

- سبز شدن `Frontend and Engine CI`
- سبز شدن `Tauri Windows Build` شامل اسموک Sidecar و تولید نصب‌کننده
- بازبینی اسکرین‌شات‌های نهایی در `docs/screenshots/`
- تأیید اینکه `main` و `qml-rebuild` تا لحظه انتقال دست‌نخورده‌اند
