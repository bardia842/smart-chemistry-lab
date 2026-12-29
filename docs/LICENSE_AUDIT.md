# ممیزی مجوزها — Smart Chemistry Lab 2.1.0

تاریخ: 2026-12-29

## وابستگی‌های فرانت‌اند (package.json)

| بسته | مجوز | استفاده تجاری |
| --- | --- | --- |
| react / react-dom | MIT | آزاد |
| three | MIT | آزاد |
| @react-three/fiber | MIT | آزاد |
| @react-three/drei | MIT | آزاد |
| echarts | Apache-2.0 | آزاد با حفظ NOTICE |
| framer-motion | MIT | آزاد |
| lucide-react | ISC | آزاد |
| react-markdown / remark-gfm / remark-math / rehype-katex | MIT | آزاد |
| katex | MIT | آزاد |
| @tauri-apps/api / cli | MIT یا Apache-2.0 (دوگانه) | آزاد |

## وابستگی‌های پایتون (engine/requirements-engine.txt)
| بسته | مجوز | توضیح |
| --- | --- | --- |
| openpyxl | MIT | خروجی Excel |
| reportlab | BSD-3-Clause | خروجی PDF (در صورت استفاده) |
| PyInstaller | GPL-2.0 با استثنا | ابزار بیلد؛ خروجی مشمول GPL نمی‌شود (استثنای رسمی PyInstaller) |

## فونت‌ها
- Vazirmatn — SIL Open Font License 1.1 (assets/fonts/OFL.txt)؛ قابل توزیع و استفاده تجاری با حفظ اعلان مجوز.

## دارایی‌های سه‌بعدی
- همه صحنه‌های سه‌بعدی (آزمایشگاه، مولکول، منوی اصلی) به‌صورت برنامه‌نویسی‌شده با هندسه‌های پایه Three.js ساخته شده‌اند؛ هیچ مدل خارجی GLB/GLTF استفاده نشده است.

## اینستالر
- قالب NSIS و فایل‌های زبان بخشی از پروژه Tauri (MIT/Apache-2.0) هستند.
- ترجمه فارسی `src-tauri/windows/nsis/Farsi.nsh` در همین پروژه نوشته شده است.
- تصاویر هدر و سایدبار اینستالر با PIL به‌صورت برنامه‌ای تولید شده‌اند؛ دارایی خارجی ندارند.

## داده PubChem
- داده‌ها در زمان اجرا از PUG REST ‏(pubchem.ncbi.nlm.nih.gov) دریافت می‌شوند و تابع سیاست PubChem هستند؛ در ریپو داده‌ای کپی نشده است.

## جمع‌بندی
همه وابستگی‌ها مجوزهای permissive (MIT / Apache-2.0 / BSD / ISC / OFL) دارند و مانع توزیع تجاری نیستند. متن کامل مجوزها در فایل‌های LICENSE هر بسته موجود است.
