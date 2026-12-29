# گزارش حسابرسی مخزن — Smart Chemistry Lab

تاریخ حسابرسی: 2026-12-29
مخزن: `bardia842/smart-chemistry-lab` (خصوصی)
شاخه مرجع بررسی‌شده: `qml-rebuild` با کامیت `85685d57d0a7f8b9e74ea237421574903211aafd`
شاخه `main`: `6d76630474555ebe2f1c4508116d22a029596ead`

نکته مهم: در مخزن شاخه‌ای با نام دقیق `qml` وجود ندارد. نسخه QML پروژه در شاخه
`qml-rebuild` قرار دارد و همین شاخه مبنای شناخت برای مهاجرت انتخاب شد. هر دو
شاخه `main` و `qml-rebuild` بدون تغییر حفظ شدند و توسعه جدید روی شاخه مستقل
`tauri-react` انجام می‌شود.

## ۱. ساختار واقعی مخزن در شاخه qml-rebuild

| بخش | مسیر | شرح |
| --- | --- | --- |
| رابط QML فعلی | `desktop/qml/` | نه صفحه اصلی، کامپوننت‌ها، صحنه‌های سه‌بعدی، نمودار تیتراسیون |
| پل C++ | `desktop/src/` | `app_bridge`، `engine_client`، `main.cpp`، بیلد CMake |
| موتور Python | `engine/engine_main.py` | پروتکل JSON-Lines روی stdio |
| هسته علمی | `modules/chemistry_engine/` | pH، تعادل، تیتراسیون، استوکیومتری، واحدها، ثابت‌ها |
| شبیه‌سازی | `modules/virtual_lab/` | تجهیزات، ظرف‌ها، شبیه‌ساز حالت‌مند آزمایش |
| داده شیمیایی | `modules/chemical_database/` | کلاینت PubChem، پارسر، مدیر کش |
| هوش مصنوعی | `modules/ai_assistant/` | دو Provider، مدیر کانتکست و اعتبارسنجی |
| گزارش‌گیری | `modules/reporting/` و `app/services/export_service.py` | Markdown/JSON/CSV/Excel/PDF/Chart PNG |
| پایگاه داده | `database/` | SQLite با پنج جدول |
| رابط قدیمی Widgets | `legacy/python-widgets-ui/` | نسخه PySide6 قبلی، برای بازگشت و مراجعه نگه داشته شده |
| فونت‌ها | `assets/fonts/` | Vazirmatn با مجوز OFL-1.1 |

## ۲. اندازه بخش‌های کلیدی

| فایل یا پوشه | خطوط کد |
| --- | --- |
| `engine/engine_main.py` | 841 |
| `desktop/src/app_bridge.cpp` + هدر | 822 |
| `desktop/src/engine_client.cpp` + هدر | 241 |
| `desktop/src/main.cpp` | 177 |
| `desktop/qml/Main.qml` | 527 |
| صفحات QML نه‌گانه | 3101 |
| کامپوننت‌های QML | 1400 |
| صحنه‌های سه‌بعدی QML آزمایشگاه و مولکول | 792 |
| نمودار تیتراسیون QML | 228 |
| `modules/virtual_lab/simulation.py` | 342 |
| `database/database_manager.py` | 351 |
| `modules/ai_assistant/providers.py` | 441 |
| `modules/chemistry_engine/` در مجموع | 493 |
| `modules/chemical_database/` در مجموع | 414 |

## ۳. موتور علمی موجود

- `ph_calculator.py`: حل معادله بار برای اسید و باز قوی و ضعیف، اسید چندپروتونه
  و نقطه خنثی‌سازی با روش دوم‌قطعی تا دقت `1e-12`.
- `titration.py`: مدل مخلوط، منحنی تیتراسیون ۲۴۰ نقطه‌ای، نقطه هم‌ارزی و
  نیم‌هم‌ارزی.
- `equilibrium.py`: `pKa/Ka`، هندرسون-هاسلباخ، ظرفیت بافری، خارج‌قسمت واکنش،
  شیفت تعادل و آستانه حلالیت.
- `reactions.py`: استوکیومتری، حجم هم‌ارزی، واکنش‌دهنده محدودکننده، بازده نظری
  و خالص.
- `units.py` و `constants.py`: تبدیل واحدها، `Kw` در دماهای مختلف و جدول عناصر.
- `simulation.py`: شبیه‌ساز حالت‌مند با بورت، بشر، همزن، هیت‌پلیت، رنگ شناساگر
  بر اساس pH، دما و اندازه‌گیری‌های ثبت‌شده.

نتیجه اجرای واقعی موتور در حسابرسی:

```text
python3 engine/engine_main.py --smoke
{"ping": {"version": "1.0.0", "engine": "python"}, "ph0": 1.0, "eq_ml": 25.0}
```

برای `HCl 0.1M` در حجم `25 mL` مقدار pH اولیه `1.0` و حجم هم‌ارزی با
`NaOH 0.1M` برابر `25.0 mL` به دست آمد.

## ۴. پروتکل ارتباطی موجود و تصمیم مهاجرتی

`engine/engine_main.py` یک سرور JSON-Lines روی stdin/stdout است:

```text
request : {"id": 12, "method": "lab.reset", "params": {...}}
reply   : {"id": 12, "ok": true, "result": {...}}
reply   : {"id": 12, "ok": false, "error": "..."}
```

این پروتکل ۳۱ متد دارد:

| گروه | متدها |
| --- | --- |
| عمومی | `ping`، `qa.seed`، `dashboard` |
| آزمایشگاه | `lab.reset`، `lab.addBase`، `lab.drops`، `lab.equivalence`، `lab.fillBurette`، `lab.equipment`، `lab.state` |
| PubChem | `pubchem.search`، `pubchem.safety`، `pubchem.molecule`، `pubchem.image2d`، `pubchem.addMaterial` |
| مواد ذخیره‌شده | `materials.list`، `materials.update`، `materials.delete`، `materials.import`، `materials.export` |
| دستیار AI | `ai.ask`، `ai.newSession`، `ai.deleteSession` |
| تاریخچه | `history.list`، `history.get`، `history.delete`، `history.saveCurrent` |
| گزارش و پروژه | `reports.export`، `reports.exportHistory`، `project.save`، `project.load` |
| تنظیمات | `settings.applyAi`، `settings.applyPubchemBase` |

نتیجه معماری: منطق علمی Python و SQLite بدون بازنویسی حفظ می‌شود. در معماری
جدید لایه Rust در Tauri دقیقاً همین پروتکل را روی stdio پیاده می‌کند و
`EngineClient` در C++ کنار گذاشته می‌شود. پردازش‌ها ترتیبی و حالت‌مند باقی
می‌مانند، ولی از دید React کاملاً ناهمگام‌اند و رابط را متوقف نمی‌کنند.

## ۵. پایگاه داده SQLite

مدیر پایگاه داده در `database/database_manager.py` پنج جدول می‌سازد:

- `chemicals`: کش PubChem شامل CID، فرمول، جرم مولکولی، IUPAC، SMILES،
  ایزومریک SMILES، InChI، InChIKey، جرم دقیق، CAS و مترادف‌ها.
- `materials`: مواد ذخیره‌شده کاربر با غلظت‌پذیری اسید/باز، `Ka/Kb`، رنگ،
  خطر، منبع و اطمینان.
- `projects`: آزمایش‌های ذخیره‌شده با فراداده JSON.
- `measurements`: نقاط اندازه‌گیری حجم و pH هر آزمایش.
- `chat_messages`: تاریخچه گفت‌وگوهای دستیار با شناسه نشست.

## ۶. PubChem

`modules/chemical_database/pubchem_api.py` کلاینت PUG REST با تلاش مجدد،
دریافت خواص، مترادف، JSON کامل، تصویر دوبعدی، SDF سه‌بعدی و PUG View است.
`chemical_manager.py` کش SQLite را قبل از شبکه بررسی می‌کند و `parser.py`
پاسخ را به مدل `Chemical` تبدیل و CAS را از مترادف‌ها استخراج می‌کند.

## ۷. دستیار هوش مصنوعی

دو Provider واقعی وجود دارد:

- `OpenAICompatibleProvider`: سازگار با OpenAI، خواندن کلید از متغیر محیطی.
- `GuestChatGPTProvider`: مسیر مهمان اندرویدی با Sentinel و جریان SSE.
  این مسیر شکننده و وابسته به رفتار سرویس بیرونی است و نباید تنها مسیر
  محصول تلقی شود.

قاعده مهم معماری فعلی حفظ می‌شود: pH و اعداد علمی فقط از موتور شیمی داخلی
می‌آیند و خروجی مدل زبانی نقش توضیح و تحلیل دارد. `AppController` پاسخ را
اعتبارسنجی و در صورت نقص ساختاری با وضعیت ناقص علامت‌گذاری می‌کند.

## ۸. گزارش‌گیری موجود

`export_service.py` خروجی JSON، CSV، Excel با قالب‌بندی، فایل پروژه و تصویر
PNG نمودار تولید می‌کند. `report_generator.py` گزارش Markdown و PDF هم
دارد. این قابلیت‌ها در معماری جدید از طریق متدهای `reports.export` حفظ
می‌شوند.

## ۹. رابط QML فعلی و قابلیت‌های آن

صفحات واقعی QML که باید به React منتقل شوند:

1. `DashboardPage` — شاخص‌های مواد، کش، آزمایش‌ها، pH فعلی و آزمایش اخیر.
2. `LabPage` — کنترل اسید و باز، شناساگر، دما، تجهیزات و افزودن باز.
3. `PubChemPage` — جست‌وجو، جزئیات و افزودن ماده.
4. `MaterialsPage` — فهرست، جست‌وجو، ویرایش و حذف مواد ذخیره‌شده.
5. `MoleculePage` — نمایش اتم و پیوند از داده SDF موتور.
6. `AssistantPage` — حباب پیام، Markdown داخلی Qt و ارسال به `ai.ask`.
7. `HistoryPage` — فهرست، مشاهده و بازیابی آزمایش‌ها.
8. `ReportsPage` — خروجی Excel و سایر قالب‌ها.
9. `SettingsPage` — ظاهر، زبان، PubChem و AI.

محدودیت‌های شناخته‌شده رابط فعلی: چت در ستون باریک، وابستگی به بیلد Qt
سنگین، نمودار دستی Canvas و صحنه سه‌بعدی محدود به مش‌های داخلی Qt Quick 3D.
این محدودیت‌ها دلیل مهاجرت به React هستند، نه ضعف موتور علمی.

## ۱۰. وضعیت واقعی قابلیت‌ها

| قابلیت | وضعیت واقعی |
| --- | --- |
| محاسبات pH و تیتراسیون | کار می‌کند؛ با اسموک تست و تست‌های علمی تأیید شده |
| شبیه‌سازی حالت‌مند آزمایش | کار می‌کند |
| PubChem و کش SQLite | کار می‌کند؛ نیازمند اینترنت برای داده تازه |
| مواد ذخیره‌شده و تاریخچه | کار می‌کند |
| خروجی گزارش | کار می‌کند |
| OpenAI-compatible AI | کار می‌کند با کلید معتبر |
| Guest ChatGPT | آزمایشی و شکننده؛ نباید مسیر اصلی محصول باشد |
| `qa.seed` | داده نمایشی مخصوص اسکرین‌شات است، نه قابلیت کاربر نهایی |
| رابط QML | کار می‌کند ولی رابط هدف نهایی نیست |
| بیلد ویندوز PyInstaller فعلی | متعلق به رابط قدیمی است و با معماری Tauri جایگزین می‌شود |

## ۱۱. تست‌های پایه پیش از مهاجرت

```text
python3 -m pytest tests/engine tests/unit tests/scientific -q
32 passed
```

## ۱۲. نتیجه حسابرسی

بزرگ‌ترین دارایی پروژه موتور Python و پروتکل JSON-Lines آماده آن است.
مهاجرت کم‌ریسک یعنی حفظ کامل `modules/`، `database/`، `engine/` و
`app/controllers` و جایگزینی فقط لایه نمایش: QML به React/TypeScript و
`EngineClient` در C++ به لایه Rust در Tauri. به همین ترتیب، داده‌های
موجود SQLite و قابلیت‌های PubChem، گزارش‌گیری و AI بدون بازنویسی منتقل
می‌شوند.
