# Smart Chemistry Lab — Rebuild Assessment (Gate 1, corrected baseline)

تاریخ ممیزی: 2026-12-30
مبنای صحیح: شاخه **`tauri-react`** در کامیت `135228f`، یک کامیت مستندات پس از تگ ریلیز **v2.5.3** (`e4569d3`، منتشرشده 2026-12-30).
روش: خواندن ایستای کد، شاخه‌ها و ریلیزها. هیچ تست، Build یا اجرای برنامه‌ای در این مرحله انجام نشده و هیچ نتیجه اجرایی ادعا نمی‌شود.

> اصلاحیه: نسخه اول این گزارش روی شاخه `main` نوشته شد که نسخه قدیمی PySide6 است و مبنای معتبری برای مأموریت نبود. این نسخه جایگزین آن است.

## 1. شاخه‌ها و نسخه‌ها

| شاخه | سر شاخه | وضعیت |
|---|---|---|
| `main` | `6d76630` (2026-12-29) | نسخه قدیمی Python/PySide6 |
| `qml-rebuild` | `85685d5` (2026-12-29) | نسخه Qt Quick/QML، متوقف‌شده |
| `tauri-react` | `135228f` (2026-12-30) | **نسخه جاری و مبنای ریلیزها** |

ریلیزها: v2.3.0، v2.3.1، v2.4.0، v2.4.1، v2.5.2 و **v2.5.3** (آخرین، با نصب‌کننده‌های Windows ‏EXE/MSI حدود 47–48MB). ریلیز v2.5.3 از Build ویندوزی Tauri است، نه Flutter.

## 2. معماری واقعی نسخه جاری

390 فایل؛ چهار لایه UI هم‌زمان در یک ریپو وجود دارد و این خودش مهم‌ترین مسئله معماری است:

| لایه | فناوری | حجم تقریبی | وضعیت |
|---|---|---|---|
| رابط اصلی ریلیز | React 19 + TypeScript + Vite داخل **Tauri 2** (WebView) | `src/` ‏31 فایل، ~6,016 خط TSX + 2,955 خط CSS | مالک فعلی همه صفحات اصلی |
| رابط دسکتاپ Flutter | Flutter + fluent_ui + window_manager + flutter_acrylic | `desktop_flutter/` ‏53 فایل، 3,612 خط Dart، 9 صفحه | موجود و در CI ویندوز Analyze/Test/Build می‌شود، اما ریلیز رسمی نیست |
| رابط QML | Qt Quick | `desktop/` ‏33 فایل، 6,028 خط QML | میراث شاخه qml-rebuild |
| رابط Qt Widgets قدیمی | PySide6 | `legacy/` ‏23 فایل، 5,326 خط Python | بایگانی‌شده |
| موتور علمی | Python، `engine/engine_main.py` ‏(1,313 خط) + `modules/` | پروتکل JSON-lines روی stdio | مشترک بین Tauri و Flutter |
| پوسته Tauri | Rust | `src-tauri/` ‏335 خط | اجرای Sidecar موتور Python، فرمان‌های `engine_call` |
| نمودار | Apache ECharts 6 در React | `src/components/charts/TitrationChart.tsx` | فقط در لایه وب |
| سه‌بعدی | Three.js + react-three-fiber/drei | LabScene، MoleculeScene، MainMenu3D | فقط در لایه وب |
| ذخیره‌سازی | SQLite در موتور Python + localStorage در حالت مرورگر | 5 جدول | بدون Migration نسخه‌دار |
| هوش مصنوعی | Guest غیررسمی ChatGPT اندروید + Provider رسمی OpenAI-compatible | در `modules/ai_assistant/` و موتور | بدون Tool Calling استاندارد |

نکته کلیدی: **پل Flutter↔Python از قبل وجود دارد** (`desktop_flutter/lib/services/engine_bridge.dart`، اجرای فرایند Python و JSON-lines با شناسه درخواست و Timeout). همچنین Flutter از قبل 9 صفحه، NavigationView فلوئنت، نوار عنوان سفارشی، Mica، فونت وزیرمتن و تم دارد. پس Gate 2 از صفر شروع نمی‌شود؛ مسئله، رساندن Flutter از «پوسته موجود» به «مالک کامل و هم‌سطح ریلیز» و حذف تدریجی مالکیت React است.

## 3. وضعیت هر بخش نسبت به مأموریت

- **React/WebView:** مالک صفحات اصلی در ریلیز است؛ دقیقاً همان چیزی که مأموریت می‌خواهد حذف شود. حالت `browser-local` و localStorage در `src/services/engine.ts` ‏(844 خط) وجود دارد و حتی در Tauri هم هنگام خطای موتور به LocalEngine برمی‌گردد؛ این Fallback می‌تواند داده محلی را جای داده واقعی بنشاند و باید در نسخه Flutter حذف یا صریحاً برچسب‌گذاری شود.
- **Flutter:** صفحات وجود دارند اما ناهم‌سطح‌اند؛ Assistant ‏895 خط است ولی Dashboard ‏170، History ‏127، Materials ‏122 و Molecule ‏112 خط. در MoleculePage ارجاع WebView و در چند صفحه Placeholder دیده می‌شود. Command Palette، منوی چندسطحی، Dockable/Floating panels و میانبر Ctrl+K در Flutter دیده نمی‌شود (Ctrl+K فقط در Shell وب هست).
- **موتور Python:** 32 متد پروتکل (`lab.*`، `pubchem.*`، `materials.*`، `ai.*`، `history.*`، `reports.*`، `project.*`، `settings.*`) و `agent_snapshot` برای Context دستیار. ابزارهای پانزده‌گانه مأموریت به‌صورت Tool Calling واقعی وجود ندارند (`tool_call` و `get_current_lab_state` در کد نیست)؛ Context به‌صورت Snapshot به Prompt داده می‌شود.
- **SQLite:** جداول chemicals، materials، projects، measurements، chat_messages؛ بدون `user_version` و Migration.
- **نمودارها:** ECharts در وب؛ در Flutter نمودار تخصصی هم‌سطح وجود ندارد. مشتق اول/دوم، مقایسه نظری/تجربی و نمودار گونه‌ها در هیچ لایه‌ای به‌صورت کامل دیده نمی‌شود.
- **سه‌بعدی:** Three.js در وب و منوی سه‌بعدی اصلی (`MainMenu3D`) که مأموریت حفظش را خواسته؛ در Flutter معادل بومی آن نیست و تصمیم WebView محدود یا رندر بومی هنوز باز است.
- **تست‌ها:** 61 تست Python تعریف‌شده (از جمله 9 تست Agent tools و 17 تست AI)، تست Flutter فقط Smoke و Golden screenshots. گردش‌کارها: 9 Workflow شامل Flutter Desktop (ویندوز: Analyze، Test، Golden، Build)، Tauri Windows Build، Frontend CI، QML و اسکرین‌شات.
- **مستندات و Unslop:** از قبل گسترده است (21 سند، 100 اسکرین‌شات، `.agents/skills/unslop` با مجوز و `docs/UNSLOP_AUDIT.md`). اسکرین‌شات‌های v2.5.3 واقعی و در ریپو بازبینی شده‌اند، اما متعلق به رابط وب‌اند، نه Flutter.
- **Performance:** اسناد و ابزار `tools/perf/` وجود دارد، اما Benchmark قابل اتکا برای نسخه Flutter (Cold Start، FPS، RAM) در این ممیزی تأیید نشد.

## 4. حفظ شود

موتور علمی Python و پروتکل JSON-lines، پل EngineBridge فلاتر، SQLite و داده کاربر، لایه PubChem، ایده منوی سه‌بعدی، فونت وزیرمتن و RTL، Exportهای واقعی، اصل «pH فقط از موتور داخلی»، اسناد و اسکرین‌شات‌های واقعی موجود، و Skill ‏Unslop با رعایت مجوزش.

## 5. بازنویسی / تکمیل شود

مالکیت کامل صفحات در Flutter با برابری قابلیت نسبت به v2.5.3، Design System یکپارچه Deep Navy/Graphite با Light/Dark هم‌کیفیت، منوی دسکتاپی و Command Palette ‏(Ctrl+K)، پنل‌های شناور/Dockable، نمودار علمی بومی یا تخصصی محدود، سه‌بعدی آزمایشگاه و مولکول، Agent با Tool Calling واقعی روی متدهای موتور، Migration نسخه‌دار SQLite، و حذف Fallback بی‌صدای browser-local از مسیر اصلی.

## 6. حذف / بازنشسته شود (پس از اثبات برابری در Flutter)

React به‌عنوان مالک صفحات، Tauri/WebView به‌عنوان پوسته اصلی، لایه QML ‏(`desktop/`) و در نهایت `legacy/`. هیچ‌کدام قبل از Gate 4 و بدون مسیر بازگشت حذف نمی‌شوند. چهار لایه UI هم‌زمان باید به یک لایه برسد؛ ادامه هر چهار، هزینه نگهداری و ناسازگاری قابلیت می‌سازد.

## 7. ریسک‌ها

1. **Guest Mode AI** غیررسمی و شکننده و از نظر دفاع مسابقه‌ای پرریسک؛ Provider رسمی باید مسیر اصلی شود.
2. **برابری قابلیت Flutter با v2.5.3** هنوز اثبات نشده؛ صفحات Flutter سبک‌تر از معادل وب‌اند.
3. **سه‌بعدی و نمودار در Flutter** تصمیم فنی باز و پرهزینه است.
4. **SQLite بدون Migration** پیش از هر مهاجرت داده باید اصلاح شود.
5. **Flutter در محیط کاری فعلی نصب نیست**؛ Build و اسکرین‌شات واقعی Flutter به Windows Runner وابسته است.
6. حجم مستندات زیاد است اما بخشی از آن ادعاهای نسخه‌های قبلی است؛ هر ادعا باید با اجرای واقعی بازتأیید شود.

## 8. مسیر اجرایی

Gateهای مأموریت با این اصلاح که Gate 2 «اثبات و ارتقای پوسته Flutter موجود» است، نه ساخت از صفر: نمونه باید منو، Sidebar، پنل شناور، Ctrl+K و یک صفحه آزمایشگاهی هم‌سطح ریلیز را با Build واقعی ویندوز نشان دهد؛ سپس Design System، صفحات، Agent، نمودار/سه‌بعدی، اعتبارسنجی و در پایان Build، اسکرین‌شات واقعی Flutter در `docs/screenshots/v-next/` و Showcase.

## 9. وضعیت شواهد

- شاخه‌ها، ریلیزها و خواندن کد: انجام شد.
- اجرای تست (2026-12-30، پس از تأیید کارفرما): **61 تست Python پاس شد** (`pytest tests -q`)؛ Smoke موتور Python موفق بود (pH اولیه ≈ 1.000، نقطه هم‌ارزی ≈ 25.00 mL)؛ Typecheck فرانت‌اند React موفق بود (`tsc -b --noEmit`).
- Build و اسکرین‌شات جدید Flutter و Benchmark: هنوز انجام نشده است.
