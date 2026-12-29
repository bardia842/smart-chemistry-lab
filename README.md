# Smart Chemistry Lab — آزمایشگاه مجازی هوشمند شیمی

نسخه ۲.۰ نرم‌افزار دسکتاپ علمی برای شبیه‌سازی تیتراسیون اسید و باز، جست‌وجوی
مواد در PubChem، نمایش سه‌بعدی مولکول‌ها، محاسبات دقیق شیمیایی و دستیار
هوشمند آزمایشگاه.

رابط نسخه جدید **React + TypeScript** روی **Tauri 2** است و موتور علمی
**Python + SQLite** شاخه `qml-rebuild` بدون بازنویسی حفظ شده است. رابط‌های
قدیمی QML در `desktop/` و PySide6 در `legacy/` برای مرجع و بازگشت باقی
مانده‌اند، ولی محصول نهایی از `src/` و `src-tauri/` اجرا می‌شود.

## قابلیت‌ها

- آزمایشگاه مجازی سه‌بعدی با بورت، ارلن، بشر، مایع شناساگر، همزن مغناطیسی و
  هیت‌پلیت بر پایه Three.js و React Three Fiber
- موتور شیمی Python: pH اسید و باز قوی و ضعیف، اسید چندپروتونه، تعادل،
  استوکیومتری، نقطه هم‌ارزی و منحنی تیتراسیون
- بانک مواد PubChem با فرمول، جرم مولی، IUPAC، SMILES، InChI، CAS و کش SQLite
- مواد ذخیره‌شده با جست‌وجو، فیلتر، ویرایش، حذف و وارد/خروجی JSON و CSV
- نمایشگر مولکولی Ball-and-Stick، Space-Filling و Stick از ساختار واقعی SDF
- دستیار هوشمند تمام‌عرض با Markdown، جدول، فرمول ریاضی، Copy و Retry
- تاریخچه آزمایش‌ها با جزئیات، نمودار نقاط و بازیابی در آزمایشگاه
- گزارش و خروجی Markdown، JSON، CSV، Excel، PDF و تصویر PNG نمودار
- تم روشن و تیره کامل و رابط فارسی راست‌چین و انگلیسی چپ‌چین با فونت Vazirmatn

## معماری

```text
React + TypeScript (src/)
        |
Tauri 2 / Rust (src-tauri/)  — engine_call روی IPC داخلی
        |
Python Engine (engine/engine_main.py)  — JSON-Lines روی stdio
        |
SQLite (database/) + PubChem + AI Providers
```

جزئیات در [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) و طراحی بصری در
[`docs/DESIGN_SYSTEM.md`](docs/DESIGN_SYSTEM.md) آمده است. گزارش حسابرسی
مخزن قبلی در [`docs/REPOSITORY_AUDIT.md`](docs/REPOSITORY_AUDIT.md) قرار
دارد.

## توسعه

پیش‌نیاز دسکتاپ: Node.js، Rust پایدار و WebView2 در ویندوز.

اجرای فرانت‌اند در مرورگر:

```bash
npm ci
npm run dev
```

در حالت مرورگر، یک موتور محلی با همان قرارداد Engine کار می‌کند تا توسعه و
پیش‌نمایش بدون بیلد دسکتاپ ممکن باشد. PubChem در این حالت مستقیماً از
PUG REST خوانده می‌شود.

اجرای دسکتاپ در توسعه:

```bash
npm ci
npm run tauri dev
```

در توسعه، Rust موتور Python را از `engine/engine_main.py` اجرا می‌کند. در
بیلد انتشار ویندوز، CI همین موتور را با PyInstaller به‌صورت Sidecar منجمد و
داخل نصب‌کننده Tauri بسته‌بندی می‌کند.

تست و بیلد وب:

```bash
npm run typecheck
npm run build
python3 engine/engine_main.py --smoke
python3 -m pytest tests/engine tests/unit tests/scientific -q
```

## بیلد ویندوز و CI

گردش‌کار `Tauri Windows Build` روی رانر ویندوز، فرانت‌اند را TypeCheck و
Build می‌کند، موتور Python را تست و منجمد می‌کند، Sidecar را اسموک تست
می‌گیرد، اپ Tauri را می‌سازد و نصب‌کننده‌های MSI و NSIS را به‌صورت Artifact
منتشر می‌کند.

گردش‌کار `Frontend and Engine CI` تست TypeScript، بیلد وب و تست‌های Python
را اجرا می‌کند.

## اسکرین‌شات‌ها

تصاویر واقعی اجرای برنامه در [`docs/screenshots/`](docs/screenshots/) قرار
دارند:

- `dashboard_dark.png` و `dashboard_light.png` و `dashboard_dark_en.png`
- `lab_dark.png`
- `pubchem_dark.png`
- `materials_dark.png`
- `molecule_dark.png`
- `assistant_dark.png`
- `history_dark.png`
- `reports_dark.png`
- `settings_dark.png`

## دستیار هوش مصنوعی

حالت پیش‌فرض از Providerهای موتور Python استفاده می‌کند. برای سرویس
رسمی سازگار با OpenAI، کلید را فقط از تنظیمات برنامه یا متغیر محیطی بدهید:

```bash
AI_MODE=openai
AI_API_URL=https://api.openai.com/v1/chat/completions
AI_API_KEY=...
AI_MODEL=gpt-4o-mini
```

مقدار pH همیشه از موتور شیمی داخلی می‌آید و هوش مصنوعی نقش تحلیل و توضیح
دارد، نه مرجع عددی.

## مجوز

MIT — © 2026 bardia842
