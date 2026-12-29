# معماری جدید — Smart Chemistry Lab 2.0

تاریخ: 2026-12-29
شاخه توسعه: `tauri-react` بر پایه `qml-rebuild` با کامیت مرجع
`85685d57d0a7f8b9e74ea237421574903211aafd`

نسخه قبلی این سند معماری PySide6 را شرح می‌داد و در تاریخچه Git شاخه
`qml-rebuild` حفظ شده است. معماری نهایی اکنون به شرح زیر است.

## ۱. نمای لایه‌ها

```text
┌──────────────────────────────────────────────────────────────┐
│ React 19 + TypeScript + Vite 8                               │
│ src/pages (9 صفحه) · src/components · Design System          │
│ Three.js/R3F صحنه آزمایشگاه و مولکول · ECharts تیتراسیون     │
└──────────────────────────┬───────────────────────────────────┘
                           │ engineCall(method, params)
┌──────────────────────────▼───────────────────────────────────┐
│ Tauri 2 / Rust  (src-tauri)                                  │
│ فرمان‌های engine_call و engine_call_to_path                  │
│ مالک واحد فرآیند Python؛ صف ترتیبی؛ شناسه درخواست یکتا       │
└──────────────────────────┬───────────────────────────────────┘
                           │ JSON-Lines روی stdin/stdout
┌──────────────────────────▼───────────────────────────────────┐
│ Python Engine  (engine/engine_main.py)                       │
│ AppController · آزمایش · PubChem · AI · گزارش                │
└───────┬───────────────┬──────────────┬───────────────────────┘
        │               │              │
  chemistry_engine   chemical_db    virtual_lab / ai / reporting
        │
   SQLite (database/) — chemicals, materials, projects,
   measurements, chat_messages
```

## ۲. قرارداد ارتباطی

همان پروتکل اثبات‌شده شاخه `qml-rebuild` بدون تغییر معنا حفظ شده است:

```text
{"id": 12, "method": "lab.reset", "params": {...}}
{"id": 12, "ok": true, "result": {...}}
{"id": 12, "ok": false, "error": "..."}
```

React هرگز pH را از مدل زبانی یا حدس نمی‌گیرد. در نسخه دسکتاپ همه اعداد
از موتور Python می‌آیند. Rust درخواست‌ها را به‌صورت ترتیبی روی یک فرآیند
واحد اجرا می‌کند، چون شبیه‌سازی حالت‌مند و تک‌نخی است؛ از دید React
فراخوانی‌ها کاملاً ناهمگام‌اند و رابط هنگام PubChem یا AI هنگ نمی‌کند.

در توسعه مرورگر، `LocalEngine` در `src/services/engine.ts` با همان قرارداد
کار می‌کند: محاسبات با پورت TypeScript الگوریتم حل معادله بار، PubChem با
فراخوانی واقعی PUG REST و داده‌ها در localStorage. این مسیر فقط برای توسعه
و پیش‌نمایش است؛ منبع حقیقت نسخه دسکتاپ، موتور Python و SQLite است.

## ۳. متدهای Engine

| گروه | متدها |
| --- | --- |
| عمومی | `ping`، `dashboard`، `qa.seed` (فقط تست) |
| آزمایشگاه | `lab.reset`، `lab.addBase`، `lab.drops`، `lab.equivalence`، `lab.fillBurette`، `lab.equipment`، `lab.state` |
| PubChem | `pubchem.search`، `pubchem.safety`، `pubchem.molecule`، `pubchem.image2d`، `pubchem.addMaterial` |
| مواد | `materials.list`، `materials.update`، `materials.delete`، `materials.import`، `materials.export`، `materials.importRows` |
| دستیار | `ai.ask`، `ai.newSession`، `ai.deleteSession` |
| تاریخچه | `history.list`، `history.get`، `history.delete`، `history.saveCurrent` |
| گزارش | `reports.export`، `reports.exportHistory`، `project.save`، `project.load` |
| تنظیمات | `settings.applyAi`، `settings.applyPubchemBase` |

متد `materials.importRows` تنها افزوده مهاجرتی به موتور Python است: محتوای
فایل خوانده‌شده در فرانت‌اند را به‌صورت ردیفی می‌گیرد تا در نسخه دسکتاپ
نیازی به مسیر فایل سیستم نباشد. منطق واردسازی دقیقاً همان `Material` و
`upsert_material` موجود است.

## ۴. چرخه حیات فرآیند موتور

- Rust کنار فایل اجرایی برنامه به‌دنبال Sidecar منجمدشده
  `chemistry-engine` می‌گردد که در CI ویندوز با PyInstaller از
  `engine/engine_main.py` ساخته و با `externalBin` بسته‌بندی می‌شود.
- در توسعه محلی، Rust اسکریپت `engine/engine_main.py` را در پوشه‌های بالادست
  پیدا و با مفسر Python اجرا می‌کند.
- مسیر دیتابیس همیشه در پوشه داده اختصاصی برنامه است:
  `smart_chemistry_lab.db`. پوشه `exports` برای خروجی گزارش‌ها و مواد ساخته
  می‌شود.
- stderr موتور به `/dev/null` می‌رود تا پایپ پر نشود؛ خطاها از خود پروتکل
  JSON برمی‌گردند. هنگام خروج یا خطای پروتکل، Rust فرآیند را می‌کشد و در
  فراخوانی بعدی دوباره راه‌اندازی می‌کند.

## ۵. ساختار مخزن جدید

```text
src/                    فرانت‌اند React
  pages/                هر ۹ صفحه
  components/ui/        Design System
  components/layout/    Shell، سایدبار، هدر، Toast
  components/charts/    نمودار تیتراسیون ECharts
  components/three/     صحنه آزمایشگاه و مولکول R3F
  features/             داده مولکول‌های آماده
  services/             Engine، PubChem، محاسبات مرورگر
  store/                تنظیمات، تم، زبان، Toast سراسری
  styles/               توکن‌ها و CSS سیستم طراحی
  types/ · utils/
src-tauri/              Tauri 2: پیکربندی، Rust، Capability حداقلی
engine/                 موتور Python موجود + پروتکل JSON-Lines
modules/ · database/    هسته علمی و SQLite موجود، بدون بازنویسی
desktop/ · legacy/      رابط‌های QML و Widgets قبلی برای مرجع و بازگشت
docs/screenshots/       اسکرین‌شات واقعی اجرای فرانت‌اند
.github/workflows/      CI وب/Python و بیلد ویندوز Tauri
```

## ۶. امنیت

- Capability پیش‌فرض Tauri فقط `core:default` است؛ هیچ پلاگین Shell یا FS
  فعال نیست و فرانت‌اند مستقیم به فایل‌سیستم دسترسی ندارد.
- CSP فقط دامنه‌های لازم را اجازه می‌دهد: خود برنامه، PubChem برای تصویر و
  API، و اندپوینت OpenAI-compatible در mode مستقیم.
- کلید AI در کد مخزن وجود ندارد؛ در تنظیمات روی سیستم کاربر ذخیره می‌شود یا
  از متغیر محیطی موتور خوانده می‌شود.
- توکن‌های GitHub، رمزها و داده‌های کاربر در ریپو کامیت نمی‌شوند.

## ۷. صفحات و نگاشت به نسخه QML

هر نه صفحه QML به React منتقل شدند: داشبورد، آزمایشگاه مجازی، PubChem،
مواد ذخیره‌شده، نمایشگر مولکولی، دستیار هوشمند، تاریخچه، گزارش و خروجی و
تنظیمات. جزئیات نگاشت در `docs/MIGRATION_PLAN.md` آمده است.
