# مستندات API — لایه ارتباطی PubChem

این سند خلاصه فنی فایل Word تحویلی (`acid_base_project_polished.docx`)، همراه با
طراحی لایه ارتباطی با **PubChem** بر اساس مستندات رسمی PUG REST و PUG View است.

> توجه: فایل Word تحویلی یک **سند مشخصات محصول/معماری** برای «شبیه‌ساز هوشمند
> خنثی‌سازی اسید و باز» است (معماری پنج‌لایه، موتور شیمی، نمایش سه‌بعدی، چت‌بات
> هوش مصنوعی و مدیریت پروژه/داده). اطلاعات دقیق endpointهای PubChem از مستندات
> رسمی ذکرشده در دستورالعمل استخراج شده‌اند:
> - PUG REST: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
> - PUG View: https://pubchem.ncbi.nlm.nih.gov/docs/pug-view

---

## ۱. خلاصه فنی فایل Word

### ۱-۱. هدف محصول
نرم‌افزار آموزشی/مهندسی مبتنی بر پایتون که فرایندهای اسید–باز را در محیطی تعاملی،
قابل مشاهده و قابل تحلیل ارائه می‌دهد. ترکیبی از رابط کاربری حرفه‌ای، موتور
محاسبات شیمی، نمایش سه‌بعدی ساختار مولکولی، تحلیل هوشمند و مدیریت داده/پروژه.

### ۱-۲. معماری کلان (پنج لایه مستقل)
| لایه | مسئولیت | خروجی |
|------|---------|-------|
| رابط کاربری (PySide6) | پنل‌ها، فرم‌ها، نمودارها، کنترل شبیه‌سازی، نمایش ۳بعدی | تعامل روان و سازمان‌یافته |
| موتور شیمی | pH، تعادل، غلظت، استوکیومتری، قواعد واکنش | نتایج عددی و گونه‌های شیمیایی |
| نمایش علمی سه‌بعدی | تولید هندسه مولکولی، رندر، به‌روزرسانی صحنه | مدل‌های مولکولی تعاملی |
| هوش مصنوعی و ارتباط | ساخت درخواست، ارسال داده، دریافت استریم، مدیریت گفتگو | تحلیل و پاسخ متنی |
| مدیریت پروژه و داده | ذخیره، بازیابی، نسخه‌گذاری، پشتیبان‌گیری، گزارش | فایل پروژه و خروجی‌های استاندارد |

### ۱-۳. موتور محاسبات شیمی (الزامات مستند)
- محاسبه pH برای اسید و باز قوی و ضعیف با درنظرگرفتن غلظت، حجم و ثابت‌های تعادل.
- محاسبه استوکیومتری و نقطه هم‌ارزی در واکنش‌های تعریف‌شده.
- پشتیبانی مرحله‌ای از بافرها، چندپروتونی‌ها، رقیق‌سازی و تعادل‌های پیچیده‌تر.
- ثبت فرضیات، واحدها، دقت عددی و محدوده اعتبار هر مدل.
- مقایسه نتیجه شبیه‌سازی با مقادیر مرجع برای اعتبارسنجی.

> نکته علمی مهم مستند: صرفاً بر اساس حجم افزوده‌شده نمی‌توان pH واقعی را تعیین
> کرد؛ غلظت اولیه، حجم اولیه، قدرت اسید/باز، ثابت‌های تعادل، دما و شرایط محلول
> در محاسبه دقیق مؤثرند.

### ۱-۴. نمایش سه‌بعدی مولکولی
- تبدیل ورودی معتبر (مثل SMILES) به مدل مولکولی، سپس تولید مختصات سه‌بعدی و رندر.
- حالت‌های نمایش: Ball-and-Stick، Space-Filling، Stick.
- چرخش آزاد، بزرگ‌نمایی، جابه‌جایی دوربین، انتخاب اتم/پیوند.
- به‌روزرسانی صحنه متصل به مدل شیمی (نه صرفاً انیمیشن تزئینی).

### ۱-۵. هوش مصنوعی و چت‌بات
- نقش: دستیار آموزشی شیمی (تحلیل، توضیح، پاسخ، پیشنهاد مسیر).
- محدوده: مدل زبانی ابزار تحلیل است، نه مرجع تعیین ثابت‌های شیمیایی یا محاسبه pH.
- قرارداد خروجی: JSON ساختاریافته با کلیدهای مشخص (reactants, reaction, products,
  limiting_reactant, explanation_fa, calculation_policy, assumptions, warnings).
- `ph_calculated_by_model: false` — pH باید توسط موتور شیمی تعیین شود.
- اعتبارسنجی: نحوی (JSON parse)، ساختاری (کلیدها/انواع)، علمی (تطبیق با موتور).
- کلید API فقط در متغیر محیطی / Secret Manager؛ هرگز در کد، لاگ یا گزارش.
- امکان خاموش‌کردن ارسال داده به سرویس بیرونی (حالت آفلاین).

### ۱-۶. اتصال به ChatGPT (مسیر آزمایشی اندروید مهمان)
مستندات تیم بررسی رفتار نسخه اندرویدی ChatGPT را توصیف می‌کند:
- دریافت توکن Sentinel از مسیر `chat-requirements` (ضدسوءاستفاده).
- ارسال بدنه JSON شامل پیام، شناسه پیام، شناسه والد، مدل، تنظیمات گفتگو.
- دریافت پاسخ به‌صورت جریان **SSE** از مسیر مکالمه ناشناس.
- بازسازی متن از فریم‌های Snapshot/Append.

> معماری نهایی این مسیر را به‌عنوان **اتصال آزمایشی و قابل تعویض** در نظر
> می‌گیرد؛ برای نسخه نهایی محصول، API رسمی یا سرویس مجاز و پایدار (OpenAI-compatible
> Chat Completions) توصیه می‌شود. پیاده‌سازی ما این دو را به‌صورت Providerهای
> قابل تعویض پشتیبانی می‌کند.

---

## ۲. سرویس PubChem

- نام سرویس: **PubChem — National Library of Medicine / NIH**
- PUG REST base: `https://pubchem.ncbi.nlm.nih.gov/rest/pug`
- PUG View base: `https://pubchem.ncbi.nlm.nih.gov/rest/pug_view`

### ۲-۱. تفاوت PUG REST و PUG View
| ویژگی | PUG REST | PUG View |
|-------|----------|----------|
| کاربرد اصلی | بازیابی خواص، ساختار، تصویر، SDF | بازیابی اطلاعات توصیفی/ایمنی/منابع |
| خروجی نمونه | خواص عددی، SMILES، InChI، PNG، SDF | بخش‌های سلسله‌مراتبی (Descriptions, Safety, …) |
| ساختار پاسخ | آرایه PropertyTable | ساختار درختی Section/Information |
| مناسب برای | محاسبات، جست‌وجو، نمایش ساختار | متن علمی، هشدار ایمنی، مراجع |

### ۲-۲. نوع ورودی (Input Domain)
| مسیر ورودی | مثال |
|-----------|------|
| `compound/name/<name>` | `/compound/name/sulfuric%20acid` |
| `compound/cid/<cid>` | `/compound/cid/1118` |
| `compound/smiles/<smiles>` | `/compound/smiles/CCO` |
| `compound/inchi/<inchi>` | `/compound/inchi/...` |
| `compound/inchikey/<key>` | `/compound/inchikey/...` |
| `compound/formula/<formula>` | `/compound/formula/H2SO4` |

### ۲-۳. اندپوینت‌های PUG REST و کاربرد
| اندپوینت | کاربرد | فرمت خروجی |
|---------|--------|-----------|
| `/compound/{input}/property/{props}/JSON` | دریافت خواص مشخص | JSON |
| `/compound/{input}/JSON` | رکورد کامل ترکیب | JSON |
| `/compound/{input}/synonyms/JSON` | نام‌های جایگزین (شامل CAS) | JSON |
| `/compound/{input}/description/JSON` | توضیحات کوتاه | JSON |
| `/compound/{input}/PNG` | تصویر ساختار ۲بعدی | image/png |
| `/compound/{input}/record/SDF?record_type=2d` | ساختار SDF دوبعدی | chemical/x-mdl-sdfile |
| `/compound/{input}/record/SDF?record_type=3d` | ساختار SDF سه‌بعدی (کونفورمر) | chemical/x-mdl-sdfile |
| `/compound/{input}/category/...` | دسته‌بندی‌ها | JSON |
| POST `/compound/cid/property/{props}/JSON` با بدنه لیست CID | دریافت دسته‌ای | JSON |

### ۲-۴. خواص قابل درخواست (Property List)
فرمول مولکولی، جرم مولی (MolecularWeight)، نام IUPAC، Canonical SMILES،
Isomeric SMILES، InChI، InChIKey، PubChem CID، Exact Mass، Monoisotopic Mass،
TPSA، Complexity، Charge، HBondDonorCount، HBondAcceptorCount، HeavyAtomCount،
RotateBondCount، XLogP و غیره.

ساختار پاسخ JSON نمونه (واقعی):
```json
{
  "PropertyTable": {
    "Properties": [
      {
        "CID": 1118,
        "MolecularFormula": "H2SO4",
        "MolecularWeight": "98.07848",
        "IUPACName": "sulfuric acid",
        "CanonicalSMILES": "OS(=O)(=O)O",
        "IsomericSMILES": "OS(=O)(=O)O",
        "InChI": "InChI=1S/H2O4S/c1-5(2,3)4/h(S1,2,3,4)H",
        "InChIKey": "QAOWNCQODCNURB-UHFFFAOYSA-N",
        "ExactMass": "97.96738",
        "MonoisotopicMass": "97.96738",
        "TPSA": "74.6",
        "Complexity": "175",
        "Charge": 0,
        "HBondDonorCount": 2,
        "HBondAcceptorCount": 4,
        "HeavyAtomCount": 7,
        "RotatableBondCount": 0
      }
    ]
  }
}
```

### ۲-۵. شناسه CAS
PubChem فیلد مستقیم «CAS Number» در property ندارد. شناسه CAS از طریق:
- `/compound/{input}/synonyms/JSON` (فیلتر رشته‌های مطابق الگوی `^\d{1,7}-\d{2}-\d$`)
- یا PUG View → بخش «Registry Numbers» استخراج می‌شود.
در این پروژه استخراج از synonyms انجام می‌شود و در صورت نبودن، مقدار `None` ذخیره
می‌گردد (هرگز حدس زده نمی‌شود).

### ۲-۶. PUG View (اطلاعات توصیفی و ایمنی)
```
GET https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON
```
ساختار درختی: `Record > Section[]` که هر Section شامل `TOCHeading`، `Description`
و `Information[]` با `Value` (شامل `StringWithMarkup` و `URL`) است. بخش‌های مهم:
- `Chemical and Physical Properties`
- `Safety and Hazards` (GHS، هشدارها)
- `Computed Properties`
- `Literature` / `References`

### ۲-۷. محدودیت‌ها (API Limits)
- نرخ مجاز: حدود **۵ درخواست در ثانیه** برای کاربران ناشناس؛ برای حجم بالا از
  POST با لیست ورودی یا PUG async استفاده شود.
- بازگشت `X-Throttling-Control` و کد `429` هنگام محدودیت نرخ.
- برخی خواص (مثل CAS، داده‌های ایمنی) ممکن است موجود نباشند → مقدار `None`.
- PubChem بانک داده مواد است، نه موتور شبیه‌سازی شیمیایی؛ ثابت‌های Ka/Kb، pKa،
  داده‌های ترمودینامیکی و سینتیک باید از منابع معتبر دیگر تأمین شوند.

---

## ۳. نگاشت به پیاده‌سازی (`modules/chemical_database/`)

| نیاز | پیاده‌سازی |
|------|-----------|
| درخواست خواص | `pubchem_api.py` → `PubChemClient.fetch_properties()` |
| تجزیه JSON | `parser.py` → `parse_property_table()`, `extract_cas()` |
| ذخیره مدل | `models.py` → `Chemical` dataclass |
| مدیریت + کش + دیتابیس | `chemical_manager.py` → `ChemicalManager` |
| اطلاعات ایمنی | `modules/safety/safety_manager.py` → PUG View |
| ساختار ۳بعدی | `modules/visualization/molecular_view.py` → SDF ۳بعدی PubChem |

تمام درخواست‌ها دارای: `timeout`، `retry` با تأخیر نمایی، `cache` محلی (SQLite/فایل)
و اجرای در background thread هستند تا رابط کاربری فریز نشود.
