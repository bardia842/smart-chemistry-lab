# معماری نرم‌افزار — Smart Chemistry Lab

## ۱. اصول طراحی
- **جداسازی مسئولیت‌ها (SoC):** هر لایه فقط وظیفه خود را می‌داند؛ رابط گرافیکی
  هیچ منطق شیمیایی یا شبکه‌ای در خود ندارد.
- **ماژولار بودن:** افزودن ماده، واکنش یا فرمول جدید بدون بازنویسی هسته.
- **عدم اجرای شبکه در نخ اصلی UI:** تمام درخواست‌های شبکه/محاسبات سنگین در
  Worker threadها (Qt `QThread`/`QRunnable`) اجرا می‌شوند.
- **کش و آفلاین:** پاسخ‌های PubChem در لایه کش (SQLite) ذخیره می‌شوند؛ بدون
  اینترنت، داده‌های قبلاً دریافت‌شده و محاسبات محلی همچنان کار می‌کنند.
- **اعتبارسنجی سخت‌گیرانه:** ورودی کاربر، پاسخ API و خروجی مدل زبانی همگی
  اعتبارسنجی می‌شوند؛ مقدار نامعلوم هرگز به‌عنوان قطعی ذخیره نمی‌شود.

## ۲. نمودار لایه‌ها

```
┌─────────────────────────────────────────────────────────────┐
│                          app/ (PySide6 UI)                    │
│  main_window · navigation · panels/* · widgets/* · styles/*  │
│  controllers/*  ← فقط هماهنگ‌کننده بین UI و لایه‌های زیرین   │
└───────────┬──────────────┬──────────────┬───────────────────┘
            │              │              │
   ┌────────▼─────┐ ┌──────▼───────┐ ┌────▼──────────────┐
   │  modules/     │ │  modules/     │ │  modules/          │
   │ chemical_     │ │ chemistry_    │ │ virtual_lab/       │
   │ database/     │ │ engine/       │ │ visualization/     │
   │ (PubChem +    │ │ (pH, eq,      │ │ (مولکول ۳بعدی،     │
   │  SQLite کش)   │ │  titration)   │ │  نمودارها، آزمایش) │
   └───────┬───────┘ └──────┬───────┘ └───────┬────────────┘
           │                │                │
   ┌───────▼────────────────▼────────────────▼───────────────┐
   │  modules/ai_assistant/ (providers, assistant, context)    │
   │  modules/safety/ · modules/reporting/                     │
   └───────────────────────────┬──────────────────────────────┘
                               │
                  ┌────────────▼────────────┐
                  │  database/ (SQLite ORM)  │
                  └──────────────────────────┘
```

## ۳. جریان داده — مثال جست‌وجوی ماده
1. کاربر نام «sulfuric acid» را در `panels/search_panel` وارد می‌کند.
2. `controllers/database_controller` یک `QRunnable` اجرا می‌کند.
3. `ChemicalManager.search()` ابتدا کش (SQLite) را چک می‌کند؛ در صورت نبودن،
   `PubChemClient` درخواست PUG REST ارسال می‌کند.
4. `parser` پاسخ JSON را به مدل `Chemical` نگاشت می‌کند؛ CAS از synonyms استخراج
   می‌شود.
5. نتیجه در کش ذخیره و به UI (با سیگنال Qt) برمی‌گردد؛ UI فریز نمی‌شود.

## ۴. لایه هوش مصنوعی (Providerهای قابل تعویض)
```
AIProvider (abstract)
 ├─ OpenAICompatibleProvider   (سرویس رسمی OpenAI-compatible)
 └─ GuestChatGPTProvider        (مسیر آزمایشی اندروید مهمان / SSE)
```
- تنظیمات (URL، مدل، کلید) فقط از متغیرهای محیطی خوانده می‌شوند.
- `Assistant` پیام را از ۴ بخش می‌سازد: system + experiment context + user + output contract.
- پاسخ JSON اعتبارسنجی (نحوی + ساختاری) می‌شود؛ در صورت نقص، وضعیت `incomplete`.
- اتصال به موتور شیمی: مقدار pH توسط `chemistry_engine` محاسبه می‌شود، نه مدل.

## ۵. نمایش سه‌بعدی مولکول
- ورودی: CID، نام، فرمول، SMILES، InChI یا InChIKey.
- دریافت SDF سه‌بعدی از PubChem (`/record/SDF?record_type=3d`).
- `molecular_view` اتم‌ها (عنصر، مختصات) و پیوندها را پارس می‌کند.
- رندر تعاملی مولکول با QPainter در `app/widgets/molecule_viewer.py` و صحنه آزمایشگاه با OpenGL اختصاصی در `app/widgets/lab_scene_gl.py` (شیدر GLSL 330، شیشه نیمه‌شفاف، سطح/رنگ مایع، نورپردازی و دوربین مداری)؛ چرخش با کشیدن،
  زوم با اسکرول و انتخاب اتم با کلیک.
- حالت‌های Ball-and-Stick / Space-Filling / Stick.

## ۶. مدیریت پروژه و داده
هر آزمایش یک پروژه مستقل است:
```
Project_Name/
 ├─ project.json        (فراداده)
 ├─ materials.json      (مواد تعریف‌شده)
 ├─ measurements.csv    (اندازه‌گیری‌های pH/حجم)
 ├─ reports/            (گزارش‌های تولیدی)
 ├─ figures/            (تصاویر نمودار/مولکول)
 ├─ ai_analysis/        (تاریخچه گفتگو با مدل)
 └─ backups/            (نسخه‌های پشتیبان)
```

## ۷. استراتژی تست و CI/CD
- `tests/unit` : منطق خالص (واحدهای بی‌وابستگی به GUI).
- `tests/scientific` : اعتبارسنجی محاسبات شیمی در برابر مقادیر مرجع.
- `tests/integration` : ارتباط واقعی با PubChem (فقط روی runner با نت).
- `tests/gui` : smoke test رابط با pytest-qt (offscreen).
- GitHub Actions: `ci` (lint+compile+unit), `tests` (scientific+integration),
  `gui-tests` (pytest-qt روی windows-latest), `windows-build` (PyInstaller EXE),
  `release` (انتشار artifact).

## ۸. انتخاب کتابخانه‌ها (با دلیل)
| نیاز | انتخاب | دلیل |
|------|--------|------|
| UI | PySide6 | رسمی Qt برای پایتون، پایدار، مناسب مسابقات |
| محاسبات | numpy/scipy/sympy | استاندارد علمی پایتون |
| نمودار زنده | PyQtGraph | سبک و سریع برای داده تعاملی؛ matplotlib فقط برای شکل‌های خروجی گزارش |
| صحنه آزمایشگاه | OpenGL اختصاصی (QOpenGLWidget) | سه‌بعدی واقعی بدون حجم سنگین PyVista/VTK و مناسب PyInstaller |
| سه‌بعدی | matplotlib 3D + SDF از PubChem | بدون وابستگی سنگین RDKit/VTK |
| شبکه | requests | ساده، با timeout/retry |
| کش/داده | SQLite (sqlite3) | سبک، بدون سرور |
| بسته‌بندی | PyInstaller | EXE مستقل ویندوز |
