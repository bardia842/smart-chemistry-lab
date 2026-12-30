# گزارش تست و بیلد

تاریخ: 2026-12-29
شاخه: `tauri-react`
مبنای قبلی: `qml-rebuild` کامیت `85685d57d0a7f8b9e74ea237421574903211aafd`

## ۱. تست‌های اجراشده در محیط توسعه

| تست | دستور | نتیجه |
| --- | --- | --- |
| اسموک موتور Python | `python3 engine/engine_main.py --smoke --db /tmp/scl-smoke2.db` | پاس؛ `ph0=1.0` و `eq_ml=25.0` برای HCl ‏0.1M |
| تست‌های Python | `python3 -m pytest tests/engine tests/unit tests/scientific -q` | ۳۲ تست پاس |
| TypeCheck فرانت‌اند | `npm run typecheck` | پاس بدون خطا |
| بیلد وب | `npm run build` | پاس؛ خروجی `dist` حدود ۴.۵ مگابایت |
| بررسی کامنت در کد جدید | جست‌وجوی کامنت در `src`، Rust و Workflowها | پاک؛ فقط glob و URLها به‌اشتباه دیده شدند |
| اعتبارسنجی JSON | `tauri.conf.json` و Capability | معتبر |
| مانیفست Rust | `cargo metadata --manifest-path src-tauri/Cargo.toml --no-deps` | معتبر؛ پکیج 2.0.0 |
| نسخه Tauri CLI | `npx tauri --version` | 2.13.1 |

اجرای واقعی مرورگر با Chromium و Playwright برای هر ۹ صفحه انجام شد؛
جست‌وجوی PubChem داده واقعی برگرداند و هیچ خطای صفحه‌ای رخ نداد. تنها
هشدارهای کنسول، مربوط به خودکارسازی خواندن پیکسل WebGL در حالت headless و
منسوخ‌شدن داخلی `THREE.Clock` در زنجیره وابستگی بود.

## ۲. بیلد Tauri در محیط محلی

تلاش برای `cargo check` در محیط محلی با Rust 1.85.1 انجام شد و به‌دلیل
نیاز وابستگی‌های فعلی Tauri 2.13 به Rust 1.92 متوقف شد. این محدودیت محیط
محلی است، نه خطای کد پروژه: مانیفست Rust و پیکربندی Tauri معتبرند و بیلد
دسکتاپ روی رانر ویندوز GitHub Actions با Rust پایدار و WebView2 انجام
می‌شود. نتیجه واقعی آن اجرا در بخش پنجم همین سند ثبت شده است. شاخه‌های
`main` و `qml-rebuild` در طول مهاجرت دست‌نخورده باقی ماندند.

## ۳. عملکرد اندازه‌گیری‌شده

| مورد | مقدار اندازه‌گیری‌شده |
| --- | --- |
| آماده‌شدن سرور توسعه Vite | حدود ۰.۴ ثانیه |
| زمان بیلد تولیدی وب | حدود ۵ ثانیه در محیط توسعه |
| چانک آغازین JS | حدود ۳۸۷ کیلوبایت خام و ۱۲۷ کیلوبایت gzip |
| چانک نمودار ECharts | حدود ۱.۱۱ مگابایت خام و ۳۶۸ کیلوبایت gzip، بارگذاری تنبل |
| چانک Three.js و کنترل دوربین | حدود ۹۴۰ کیلوبایت خام و ۲۴۸ کیلوبایت gzip، بارگذاری تنبل |
| چانک دستیار و KaTeX | حدود ۲۸۵ کیلوبایت خام و ۸۷ کیلوبایت gzip، بارگذاری تنبل |
| اسموک موتور Python | کمتر از ۲ ثانیه شامل راه‌اندازی و محاسبه منحنی |

مصرف RAM و CPU نسخه دسکتاپ روی ویندوز در این محیط اندازه‌گیری نشده است و
نباید حدس زده شود. پس از اجرای نصب‌کننده در ویندوز، Startup Time و مصرف
منابع باید با ابزار سیستم روی همان نسخه واقعی ثبت شود.

## ۴. پوشش صفحات و قابلیت‌ها

| صفحه | حالت مرورگر بررسی‌شده | مسیر دسکتاپ |
| --- | --- | --- |
| داشبورد | داده، نمودار، تم روشن/تیره و فارسی/انگلیسی | همان Engine از طریق Rust |
| آزمایشگاه مجازی | صحنه سه‌بعدی، افزودن تا هم‌ارزی، ذخیره | همان Engine از طریق Rust |
| PubChem | جست‌وجوی واقعی Water و جزئیات کامل | کش SQLite موتور Python |
| مواد ذخیره‌شده | فهرست و فیلترها | SQLite موتور |
| نمایشگر مولکول | پیش‌فرض آماده و داده ساختاری | SDF از PubChem موتور |
| دستیار هوشمند | پیام واقعی و Markdown | Providerهای موجود موتور |
| تاریخچه | ذخیره و نمایش آزمایش نمایشی | SQLite موتور |
| گزارش و خروجی | پیش‌نمایش، نمودار و مسیرهای دانلود مرورگر | فایل واقعی در exports برنامه |
| تنظیمات | زبان، تم و تست موتور محلی | اعمال تنظیمات روی موتور Python |

## ۵. نتیجه بیلد ویندوز در GitHub Actions

نتیجه واقعی دو اجرای GitHub Actions روی شاخه `tauri-react`:

| گردش‌کار | نتیجه | مدت | پیوند اجرا |
| --- | --- | --- | --- |
| Frontend and Engine CI | موفق؛ هر دو Job وب و Python سبز | حدود ۲ دقیقه | https://github.com/bardia842/smart-chemistry-lab/actions/runs/52551783247 |
| Tauri Windows Build | موفق؛ هر ۱۴ گام سبز شامل TypeCheck، بیلد وب، اسموک موتور، ساخت Sidecar منجمد، بیلد Tauri و اسموک Sidecar بسته‌بندی‌شده | ۱۴ دقیقه و ۵۷ ثانیه در 2026-12-29 | https://github.com/bardia842/smart-chemistry-lab/actions/runs/52551783155 |

Artifact خروجی ویندوز `SmartChemistryLab-Tauri-Windows` با حجم حدود
۹۰.۹ مگابایت شامل نصب‌کننده‌های MSI و NSIS تولید و در همان اجرای موفق
بارگذاری شد. بنابراین بیلد دسکتاپ ویندوز و اتصال Sidecar موتور Python به
نسخه بسته‌بندی‌شده به‌صورت واقعی تأیید شده‌اند.

محدودیت باقی‌مانده این است که اسکرین‌شات پنجره بومی روی دسکتاپ ویندوز
تعاملی گرفته نشده است؛ تصاویر مخزن از اجرای واقعی فرانت‌اند در مرورگر
هستند و دانلود و اجرای دستی نصب‌کننده روی یک ویندوز واقعی هنوز با کاربر
است.

## ۳. به‌روزرسانی 2.1.0 (2026-12-29)

| بررسی | دستور | نتیجه |
| --- | --- | --- |
| تست‌های Python (شامل ابزارهای Agent) | `python3 -m pytest tests -q` | ۳۷ تست پاس (۴ تست جدید `test_agent_tools.py`) |
| TypeCheck | `npm run typecheck` | پاس |
| بیلد وب | `npm run build` | پاس |
| اسکرین‌شات واقعی داشبورد با منوی سه‌بعدی، آزمایشگاه با نمودار تحلیلی، دستیار و تنظیمات | Playwright + Chromium | بدون خطای صفحه؛ ذخیره در `docs/screenshots/` |

- ایراد `yAxis "0" not found` در نمودار تحلیلی پیدا و با آرایه‌ای‌کردن محورهای y رفع شد.
- تنظیمات: هیچ فیلد مدل یا کلید API در رابط نیست (بررسی متنی + اسکرین‌شات).
- بیلد ویندوز و ریلیز: در GitHub Actions روی `windows-latest` اجرا می‌شود؛ لینک اجرا در بخش ریلیز ثبت می‌شود.

## ۴. به‌روزرسانی 2.2.0 — قاب macOS و چت Claude-style

| بررسی | دستور | نتیجه |
| --- | --- | --- |
| TypeCheck | `npm run typecheck` | پاس |
| بیلد وب | `npm run build` | پاس |
| تست‌های Python | `python3 -m pytest tests -q` | ۳۷ تست پاس |
| اسکرین‌شات واقعی: داشبورد، آزمایشگاه با منوی کشویی باز، مولکول زمردی، دستیار، پالت فرمان، تنظیمات | Playwright + Chromium | بدون خطای صفحه |

- تایتل‌بار سفارشی با دکمه‌های واقعی پنجره (decorations:false +drag region + capabilities).
- منوهای macOS-style (برنامه/نمایش/بخش‌ها)، دراپ‌داون شناور آزمایشگاه و پالت فرمان Ctrl+K.
- بیلد ویندوز و ریلیز روی GitHub Actions؛ لینک در پیام انتشار ثبت می‌شود.

## 5. v2.3.0 pass — QGen molecule viewer + Claude Code chat palette

Requested after a direct comparison against fresh reference screenshots
(QGen Health Lab molecule views, CretaX analytics dashboard, macOS floating
menus) and a web check of the Claude desktop / Claude Code dark palette.

| Check | Result |
| --- | --- |
| Molecule viewer 2D skeletal formula from real PubChem 2D SDF (`record_type=2d`), SVG-rendered, zoom + SVG download | Implemented |
| Physicochemical radar from real graph indices (heavy/hetero/HBD/HBA/rings/branches) + PubChem TPSA/XLogP/rotatable bonds | Implemented |
| Property strip (formula subscripts, molar mass, CID, TPSA, XLogP, HBD/HBA, atoms/bonds) | Implemented |
| Preset molecule card row with mini 2D formulas + molar masses | Implemented |
| Dashboard 3D menu over emerald planet backdrop + floating live-data cards | Implemented |
| Assistant Claude Code dark tokens: canvas #262624, sidebar #1F1E1D, composer #30302E, text #F5F4ED, clay #D97757 circular send, 12px group labels, 8px session rows, 14px composer | Implemented |
| `npm run typecheck` / `npm run build` | Passed (typecheck clean; build OK, chunk-size warning only) |
| Fresh Playwright screenshots v230_* from the running dev app | Passed (7 shots, zero page errors) |
| Windows CI build for v2.3.0 | Pending push |

Reference image downloaded for study only: `docs/references/qgen-25028384-reference.jpg`
(see `docs/references/README.md`); no reference artwork ships in the app.

## 6. v2.3.1 pass — official PubChem REST JSON structures + chat session menu

User review findings addressed: (1) the first skeletal renderer drew every
explicit C–H bond, producing X-shaped clutter — not a standard skeletal
formula; (2) formulas/structure must be driven by PubChem's JSON REST output
for both the app and the AI assistant; (3) conversation delete should live in
a clean three-dot menu, not a loose trash icon.

| Check | Result |
| --- | --- |
| RDKit.js (official WASM) evaluated | Rejected for v2.3.1: large WASM payload + bundler/asset friction inside Tauri; the official 2D coordinate layout from PubChem JSON is used instead |
| `parse_pubchem_json` (PC_Compound: atoms/bonds/coords columnar arrays) — caffeine CID 2519, 2D and 3D live fetch | Passed (24 atoms, 25 bonds, CID 2519 both record types) |
| TS `fetchPubChemMoleculeJson` + `parsePubChemJson` via PUG REST `record_type=2d/3d` | Implemented; LocalEngine `pubchem.molecule` uses it |
| Engine `pubchem.molecule` via REST JSON (SDF only as fallback) | Implemented (`fetch_compound_json_record` client + manager + controller) |
| AI grounded in PubChem JSON: `_pubchem_context` (active molecule from viewer or CID in question) → `tools["pubchem_json"]` + Markdown section; browser LocalEngine appends the same section | Implemented |
| Skeletal renderer standard conventions: C–H hydrogens implicit/hidden, heteroatom + polar-H labels, double/triple bond offsets | Implemented (ethanol and caffeine verified visually) |
| Official PubChem 2D PNG quick-view button in the 2D stage controls | Implemented |
| Chat session three-dot menu (Rename inline + Delete), portal-rendered so the scrollable session list cannot clip it (overflow bug found by rect measurement and fixed) | Implemented |
| `npm run typecheck` / `npm run build` / `pytest` | Passed (37 tests) |
| Fresh Playwright screenshots `v231_*.png` (ethanol 2D, caffeine 2D/3D, 3-dot menu, rename) | Passed, zero page errors |
| Windows CI for v2.3.0 | Triggered by push; GitHub Release only after a green run |

## 7. Final E2E pass — all PubChem parameters, real-compound test (caffeine CID 2519)

| Check | Result |
| --- | --- |
| Full PUG REST property set (Title, ConnectivitySMILES, InChI/InChIKey, exact/monoisotopic mass, complexity, charge, covalent units, isotope atoms, atom/bond stereo counts) mapped in TS + Python AI context | Implemented |
| Bug found: PubChem now returns `ConnectivitySMILES`/`SMILES`, not `CanonicalSMILES` — fixed in TS search/props and Python parser/context | Fixed, verified live |
| Per-atom formal charges from PC_Compound `charge[]` → engine atoms + skeletal charge superscripts | Implemented + unit tests |
| Python engine subprocess smoke (laptop-install simulation, JSON-lines): ping, `pubchem.molecule` 2D+3D caffeine, `dashboard`, `ai.ask` with active molecule | Passed (24 atoms/25 bonds both record types; AI markdown contains C8H10N4O2, TPSA 58.4, XLogP -0.1, exact mass 194.0804 Da, SMILES, IUPAC) |
| `pytest` (incl. new `tests/test_pubchem_json.py`) | 39 passed |
| Browser E2E with one real compound (caffeine CID 2519) across sections: Molecule viewer (all-params list), PubChem search + add to saved materials, Saved Materials, AI chat (PubChem JSON section), Dashboard active-molecule card | Passed, zero page errors; screenshots `v232_*.png` |
| Windows CI build + GitHub Release v2.3.0 | Triggered by push; release published only after a green Windows run |

## 8) v2.3.1 hotfix — installed-app crash + button alignment (2026-12-29)

User report on installed v2.3.0: Dashboard showed `Python engine exited unexpectedly`
and PubChem search for `water` spun forever. Root-cause class: the frozen sidecar
died on the user's machine, but `src-tauri/src/lib.rs` sent engine stderr to
`Stdio::null()`, so neither the UI nor any log could say why. The Windows CI only
ran `--smoke`, which passed on the runner but proved nothing about the installed app.

Fixes:
- Rust: sidecar stderr now appends to `<app-data>/logs/engine-stderr.log`; the EOF
  error returned to the UI includes the last 600 chars of that log. `PYTHONUNBUFFERED=1`
  and `PYTHONIOENCODING=utf-8` are set for the child. Bundled-exe lookup also checks
  the Tauri resource dir and the triple-suffixed file names.
- Python: `main()` writes a full traceback to `engine-error.log` next to the DB on
  any startup/serve crash (and returns exit code 1 instead of silently dying).
- TypeScript: if a Tauri `engine_call`/`engine_call_to_path` invoke fails, the app
  automatically retries through the built-in local engine (same math + PubChem JSON),
  so a dead sidecar no longer bricks Dashboard/PubChem. The original invoke error is
  rethrown only if the local engine also fails.
- CI: new `scripts/engine_smoke.py` drives ping → dashboard → lab.reset → dashboard
  over real JSON-lines; the Windows workflow runs it against both the freshly built
  PyInstaller sidecar and the exe bundled into the Tauri app, so a frozen-only
  dashboard crash now fails CI before packaging.
- Button/form alignment (user complaint: buttons staggered up/down): in `.row`
  containers buttons and inputs/selects share `min-height: 42px`, and rows containing
  `.field` use `align-items: flex-end`, so a bare button bottom-aligns with the
  labeled input next to it. Verified visually in `v233_02` (PubChem search row),
  `v233_04` (lab add-base row), `v233_06` (settings cards).

Verification: `tsc --noEmit` clean; pytest 39 passed; `scripts/engine_smoke.py`
against the source engine OK (ping + dashboard pH≈1.0 + lab.reset + dashboard);
browser E2E with zero page errors — `water` search returns real PubChem CID 962
data (the exact query that hung in v2.3.0), Dashboard shows live pH 1.000 +
25.00 mL equivalence, molecule page renders H2O 3D from PubChem JSON, lab 3D
scene renders. Screenshots: `docs/screenshots/v233_01…06`. Rust changes are
compiled by the Windows CI (sandbox rustc 1.85 < required 1.92); the CI run also
executes the new JSON-lines smoke against the bundled exe.

### Addendum — true root cause found by the new CI smoke (run 52579044128)

The first v2.3.1 Windows CI run failed in "Build frozen Python engine sidecar":
the freshly built exe passed `--smoke` (ASCII) but died inside `serve()` with
`UnicodeEncodeError: 'charmap' codec can't encode...` while writing a Persian
response to a cp1252-encoded stdout pipe. This is almost certainly what killed
the engine on the user's installed v2.3.0. Fix: `serve()` now reconfigures
stdin/stdout to UTF-8, and `scripts/engine_smoke.py` pins UTF-8 IO end to end.
Verified locally by forcing `PYTHONIOENCODING=cp1252` on the source engine:
ping/dashboard/lab.reset/dashboard/ai.ask with Persian text all return ok,
exit code 0. pytest still 39 passed.

## 9) v2.4.0 — AI streaming, 429 reset-with-memory, app actions, scroll fix, hidden sidecar

User report on installed v2.3.1 (assistant page): raw `provider failure: guest
conversation HTTP 429` shown to the user; Python-dict reprs inside the rendered
markdown; whole page scrolled instead of the chat; no live typing; no way for
the assistant to *do* things in the app; a terminal window flashed whenever the
engine (re)spawned.

Fixes:
- **429 reset with memory:** `RateLimitedError` is raised by the guest provider
  on HTTP 429 (sentinel/conduit/conversation). `Assistant.ask`/`stream_ask`
  drop the server-side guest conversation and retry once; the provider replays
  the full locally stored history into the fresh conversation
  (`_build_body` transcript injection), so context survives the reset. A
  second 429 returns a structured `RATE_LIMITED` error; the UI shows a Persian
  notice with a 30s auto-retry countdown (memory preserved) instead of the raw
  provider text.
- **Markdown on the app's own structure:** the system prompt now instructs the
  model to answer in Persian Markdown using the app's sections (تحلیل علمی /
  معادله واکنش / فرض‌ها / هشدارها), unicode sub/superscripts, tables — grounded
  in engine `agent_tools` data, never inventing pH. JSON-contract answers still
  work (legacy path), and `result_to_markdown` now formats reactant/product
  dicts as readable Persian lines instead of Python reprs.
- **Streaming (typed live):** the guest provider's SSE loop is now a real
  delta generator (`_stream_conversation`); `complete()` consumes it.
  `serve()` emits `{"stream":true,"sid","delta"}` lines for `ai.ask` with
  `stream:true`; Rust forwards them as `engine-stream` events;
  `engineCallStream` (Tauri events / browser chunked simulation) feeds a
  smoothly-revealed live bubble with caret and a Stop button.
- **App actions (`scl-actions`):** model- and engine-emitted actions render as
  cards: add material (→ materials.importRows), apply experiment (→ lab preset
  via `scl-lab-preset`, consumed by VirtualLabPage), open molecule (→
  `scl-active-molecule` + navigate), and a chart card rendering a real ECharts
  titration curve with equivalence markLine. Engine actions are deterministic
  (PubChem substance, current lab setup, predicted curve) and merged/deduped
  with model-emitted ones.
- **Scroll containment:** the assistant page no longer scrolls as a page. The
  framer-motion wrapper between `.page-scroll` and `.page-stack` broke the
  percentage-height chain; the layout now forces definite heights via flex
  (`:has(.chat-layout)` rules incl. `> *` for the motion wrapper). Only
  `.chat-messages` and `.chat-session-list` scroll; composer pinned.
  Verified: before fix composer sat at y=1644 (viewport 900); after fix
  pageScrollTop=0, msgsScrollH=1323 > clientH=530, composerBottom=851.
- **Hidden Python window:** PyInstaller builds with `--windowed` and the Rust
  spawner sets `CREATE_NO_WINDOW`, so no terminal ever flashes on engine
  (re)spawn.

Verification: pytest 47 passed (8 new: markdown acceptance + actions
extraction, 429 reset keeps history in retry messages, guest SSE deltas,
stream_ask chunks + guest state, no dict-repr markdown, engine actions merge
with single block, serve() stream lines then final response); `tsc --noEmit`
clean; `npm run build` OK. Browser E2E (zero page errors): live caret +
stop button mid-stream (`v234_01`), clean markdown sections incl. PubChem
data (`v234_02`), lab preset applied with toast «آزمایش از دستیار اعمال شد»
(`v234_03`), action cards + ECharts curve with equivalence markLine and
contained scrolling (`v234_04`). Rust changes compile in the Windows CI;
true token streaming uses the same SSE source the provider already consumed.

## 10) v2.4.1 — ChatGPT-dialect markdown parity in the assistant renderer

Problem (v2.4.0, user-reported with the exact broken output): the guest model
answers in ChatGPT's native rich dialect ("Intelligent UI"), not plain GFM —
`<box gap={2}>`, `<title size="2xl">H₂O₂</title>`, `<AsyncImage query=...>`,
a GFM table collapsed onto one line, and bare bracket LaTeX
`[2H_2O_2 \rightarrow ...]` were all shown raw.

Fix:
- **New `src/utils/markdown-cleanup.ts`** — fence-aware preprocessor applied
  to every assistant message (`cleanAssistantMarkdown`, fenced blocks incl.
  `scl-actions` JSON untouched). ChatGPT citations (`<Cite>`, `<MemoryCite>`,
  `<FileCite>`, `【..†L..】`, PUA markers U+E000–U+F8FF, `turnNsearchN`) are
  dropped; `<Entity value>` → its text; `<Link url title>` → markdown link;
  `<CodeBlock language>` → fenced code block; `<title>` → `##` heading;
  `<caption>` → italic; `<text weight>` → bold/italic; `<list-item>` → list;
  `<divider>` → `---`; `<table-row>/<table-cell>` approximated;
  `<sub>/<sup>` → unicode sub/superscripts; `<svg>` dropped; generic
  component tags (`box`, `row`, `grid`, `card`, `AsyncImage`, …) stripped
  keeping inner text, incl. fragments whose leading `<` was eaten by bidi
  (e.g. `box gap={2}>`). Math: `\(...\)`/`\[...\]` → `$...$`/`$$...$$`, and
  bare bracket equations with TeX/subscripts → `$$...$$`. Single-line
  collapsed GFM tables are rebuilt into proper rows. Rendered with
  remark-gfm + remark-math + rehype-katex (already in the stack).
- **Prompt hardening** (`context_manager.py` SYSTEM_PROMPT): plain
  GitHub-Flavored Markdown only, no HTML/component tags; math only inside
  `$...$`/`$$...$$`; one table row per line (fa + en).
- **CSS**: wide tables scroll horizontally inside the bubble, images are
  responsive, GFM task-list checkboxes accent-colored, and fenced code
  shows a language chip (e.g. PYTHON) with the existing copy button.

Verification: unit checks of the cleanup on the exact leaked sample plus
citations/Entity/Link/CodeBlock/math-delimiters/sub-sup/list/divider/
table-cells/scl-actions-fence preservation — 27/27 pass; pytest 47 passed;
`tsc --noEmit` clean; `npm run build` OK; browser E2E (Playwright, zero page
errors) injecting the exact broken v2.4.0 output into a chat message:
h2 heading «H₂O₂ — پراکسید هیدروژن», table with 3 rows, 3 KaTeX-rendered
formulas (bracket equation, `\(...\)`, `\[...\]`), python CodeBlock with
language chip, and zero raw `<box`/`<title`/`AsyncImage`/`turn0search`
text in the DOM (`v241_01`, `v241_02`).
Known limits (accepted): ChatGPT's interactive widgets themselves
(AsyncImage generation, Chart, cards/grid layout, WritingBlock) are reduced
to text or dropped rather than reimplemented; citations are removed, not
made clickable; `<table-cell>` markup without a separator row renders as
text lines, not a GFM table.

## 11) v2.5.0 — assistant agent upgrade: dedupe engine sections, exact hypothetical pH, real titrant/predict/report/page actions

User-reported problems on v2.4.1 (transcript supplied):
1. The "## تحلیل منحنی — بیشینه شیب منحنی در حجم 24.790 mL … 9.196 pH/mL"
   block appeared after nearly every answer.
2. "اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم pH چقدر می‌شود؟" was answered with
   "exact value unavailable" (and a current-pH block instead).
3. "خودت انجام بده" was answered with "I have no direct access to add
   solution" — the assistant was not acting like an agent.

Root causes found:
- `Engine._ai_finalize` unconditionally appended the max-slope ("تحلیل
  منحنی"), prediction and PubChem sections to every answer (only the pH
  section was guarded), even when the model had already stated the same
  numbers — hence the repetition. Streaming itself was innocent: the final
  markdown replaces the live bubble.
- `parse_delta_ml` used a regex requiring a regular space in «میلی‌لیتر»,
  but Persian text uses ZWNJ (U+200C), which `\s` does not match, so the
  hypothetical-volume prediction was None for the most common phrasing.

Fixes:
- **Dedupe in `_ai_finalize`**: prediction/max-slope/PubChem sections are
  skipped when the model text already contains the section heading, the
  keyword, or the exact formatted value. A line-level dedupe
  (`_dedupe_repeated_lines`) collapses an equation printed twice (plain,
  then italicized).
- **`parse_delta_ml` normalization**: ZWNJ → space, Arabic ي/ك/ة → ی/ک/ه,
  Persian decimal ٫ handled; «۲ میلی‌لیتر» (with real ZWNJ) now parses.
- **Richer engine snapshot** (`agent_snapshot`): `ph_scenarios` (exact pH at
  +0.5/+1/+2/+5/+10 mL and at equivalence), `remaining_to_equivalence_ml`,
  `excess_species`, `suggested_next_ml`, top-level equivalence values.
- **New deterministic agent actions** appended by the engine when relevant:
  `predict_ph` (exact engine pH before/after a hypothetical addition),
  `add_titrant` (actually performs the addition in the Virtual Lab via the
  `scl-lab-preset` `addBaseMl` channel; direct `lab.addBase` fallback for
  model-emitted actions without setup), `export_report` (downloads a real
  Markdown report of the conversation + current experiment), `open_page`
  (navigate to lab/materials/molecule/pubchem/history/reports/settings).
  Merge dedupes predict/titrant by volume, preferring the engine's
  exact-value variant.
- **New engine method `lab.phAt`** (Python engine + browser LocalEngine) so
  model-emitted `predict_ph` cards can compute the exact pH on demand.
- **Prompt**: assistant is now instructed to act as an agent (never "I have
  no access" — emit the action card), to use `prediction.ph_after` /
  `ph_scenarios` for hypotheticals instead of refusing, to not write the
  engine-owned sections itself, and to state each number/equation once.

Verification: pytest 56 passed (9 new: ZWNJ delta parsing, exact scenarios,
no repeated curve block, curve block appended once when omitted, exact
prediction + predict/titrant actions for the «۲ میلی‌لیتر» question, real
titrant action for imperative requests, equation line dedupe, export action);
`tsc --noEmit` clean; `npm run build` OK. Browser E2E (Playwright, zero page
errors, 11 checks): predict card shows engine pH 1.140; model-style predict
card computes 1.070 via `lab.phAt` in the browser engine; export_report
downloads a real `chemistry-report-*.md`; open_page navigates to Materials;
add_titrant applies preset and lands in the Virtual Lab with 4.000 mL added,
pH 1.140, burette 46.00 mL remaining (`v250_01`, `v250_02`).

## 12) v2.5.1 — full bug-fix pass: light-mode palette, history spam, absolute-volume parsing, table/code visuals

Critical bugs found by audit (static CSS-var analysis + 9-page light/dark
visual QA + numeric lab checks) and fixed:

1. **Light mode kept a dark assistant page.** `.chat-claude` defined its
   warm-charcoal palette unconditionally, so in light theme the whole chat
   stayed dark. All hard-coded rgba/hex values in the chat scope (hover,
   chips, clay link/code/danger text, code-block bg, menus, ring border)
   were converted to `--claude-*` variables with dark defaults, and a
   `[data-theme="light"] .chat-claude` palette (canvas #fbfaf7, sidebar
   #f4f2ec, composer #ffffff, clay #bc5a35, light code text on the dark
   code block, softer shadows) was added. Dark values unchanged.
2. **`--muted` was never defined** (used in 5 rules; the theme variable is
   `--text-muted`) — muted labels rendered at full text colour in both
   themes. Replaced everywhere.
3. **History spam (two sources).** (a) `list_projects` treated rows with
   no `type` as experiments (`meta.get("type", "experiment")`), so the
   startup session project created on every engine launch appeared in
   History as an empty entry — now a strict type match, and the startup
   project is tagged `type: "session"`. (b) `save_experiment` always
   inserted a new row — identical re-saves (double click, repeated seed)
   now return the existing id (Python engine and browser LocalEngine).
   Chat messages never create experiments (regression-tested).
4. **Absolute volume misread as delta.** «حجم باز را به ۱۰ میلی‌لیتر
   برسان» was interpreted as current+10. New `parse_target_volume_ml`
   (Python + TS) detects reach/target phrasing; `prediction.absolute`
   carries extra = target − current with the exact pH at the target.
5. **Non-consecutive repeated paragraphs** in model answers survived the
   line dedupe — `_dedupe_repeated_lines` now also drops whole repeated
   paragraphs anywhere in the answer.
6. **Browser-mode hypotheticals had no engine prediction.** LocalEngine
   extras now append the exact «پیش‌بینی موتور علمی» section (via
   `lab.phAt`) plus `predict_ph`/`add_titrant` actions for both delta and
   absolute phrasing, matching the Python engine.
7. **Raw PubChem errors** («PubChem HTTP 503») are now friendly bilingual
   fa/en messages for 404/429/503 (JSON and SDF paths).
8. **Chat table stretched to full bubble width**, appearing as an extra
   empty column — now `width: fit-content` (measured 240px vs 244px bubble).
9. **Copy button covered the first code line** — chat `pre` gets 42px top
   padding for the copy/language-chip row.
10. **`.mol-card-formula` (#34d399)** was unreadable on light backgrounds —
    light override #0f766e.

Lab precision audit (no numeric bugs found): strong/strong curve matches
analytic values (pH 1.3680 @10 mL, 11.9586 @30 mL, 7.0000 @equivalence);
weak-acid initial pH 2.8814 and equivalence (salt hydrolysis) 8.728;
strong/weak-base equivalence 5.278; diprotic H₂SO₄ pH 0.9592 @0,
1.7163 @first equivalence; 50 °C neutrality 6.6219 — all physically
correct. Burette correctly caps dispensed volume.

Known harmless: the `THREE.Clock deprecated` console warning originates
inside three/react-three-fiber internals (no Clock usage in src) —
console-only, no visual effect.

Verification: pytest 61 passed (5 new: absolute-target parsing/snapshot,
paragraph dedupe, save dedupe, chat-creates-no-history); `tsc --noEmit`
clean; `npm run build` OK. Playwright E2E: computed chat panel background
is exactly rgb(251,250,247) in light and rgb(38,38,36) in dark; browser
hypothetical question returns the prediction section with pH 1.070 and a
predict card; history count unchanged (0→0) after sending chat messages;
zero page errors (`v251_light_assistant`, `v251_dark_assistant`,
`v251_browser_prediction`, `v251_table_code_fix`). All 9 pages were also
screenshot-audited in light mode.

## 13. v2.5.2 — desktop transformation + performance (pre-release local gates)

- Desktop shell: collapsible sidebar (Ctrl+B, persisted), live status bar
  (engine version, lab pH/volume, section), Ctrl+1…9 / Ctrl+, shortcuts,
  palette arrow-key navigation, assistant-message right-click context menu.
- Keep-alive for Virtual Lab / Molecular Viewer / AI Assistant (canvas
  identity preserved across navigation — probed), `frameloop="never"` while
  hidden, idle prefetch of heavy chunks after first paint.
- Python: lazy `requests` imports (providers + PubChem); engine import no
  longer loads requests/urllib3. Best-of-5 engine import 175.8 → 91.9 ms.
  Navigation timing duration 703.5 → 240.2 ms (same sandbox).
- Unslop pass (skill by Damir Sokolovsky, CC BY 4.0, installed at
  `.agents/skills/unslop/`): decorative gradients/glows removed from
  molecule strip/cards/toggle; 3 functional gradients remain (pH scale,
  lab grid). See `docs/UNSLOP_AUDIT.md`.
- Gates: typecheck clean; build OK; pytest 61 passed; browser probes
  (keep-alive, context menu, sidebar, statusbar, shortcuts) pass with zero
  page errors; screenshots `docs/screenshots/v252_*.png`.
- Not yet verified (blocked on push token → Windows CI): installer build,
  clean-Windows install, real-GPU performance. See
  `docs/FINAL_TEST_REPORT.md`. Stable tagging follows the CI-green rule.

## 14. Flutter desktop shell (desktop_flutter/) + CI verification

- New Fluent desktop shell app under `desktop_flutter/`: fluent_ui 4.18.2
  (NavigationView/TitleBar/WindowButtons, FluentIcons), window_manager
  0.7.2 (hidden title bar), flutter_acrylic 1.1.4 (Mica), lucide_icons_flutter
  4.0.5 (gap icons). Identifiers and color tokens were verified against the
  cloned package sources (see docs/FLUTTER_DESKTOP_COMPONENTS.md).
- Same Python engine protocol (stdio JSON-lines incl. streaming ai.ask);
  assistant page rebuilt in ChatGPT-desktop layout (grouped sessions,
  centered column, pill composer); lab/dashboard bound to real engine calls.
- Local: Flutter 3.50.4 installed; `flutter pub get` resolved 43 deps.
  `flutter analyze` OOMs in the 1.9 GiB sandbox, so verification runs in
  GitHub Actions (.github/workflows/flutter-desktop.yml: pub get → analyze
  → test → windows build + artifact). Shell is NOT claimed verified until
  that workflow is green.
- CI outcome: Flutter Desktop workflow green (analyze/test/windows build)
  after API-alignment fixes; Frontend CI and Tauri Windows Build green;
  v2.5.2 released with verified installer assets (see FINAL_TEST_REPORT).

## 14. v2.5.3 — scroll architecture + full-page screenshot sweep (2026-12-30)

User-reported: no page scrolled; assistant composer hidden below the fold;
messages grew the page instead of scrolling; session titles clipped mid-word.

Root causes found in code:
1. Keep-alive wrapper inline `display:block` broke the flex height chain
   (`.page-stack` height:auto grew with content → panel/composer overflowed).
2. `.page-scroll:has(.chat-layout)` matched the kept-mounted *hidden*
   assistant too → `overflow:hidden` locked scrolling on every page after
   the first assistant visit.
3. Forced `min-height:620px/420px` overflowed short windows.
4. `.chat-session-list` grid items had default `min-width:auto`, so a long
   nowrap title widened the row to 437px past the 272px sidebar and clipped
   mid-word instead of ellipsizing.

Fixes: `.chat-host` flex wrapper + `.kept-hidden` class (App.tsx);
`.page-scroll.page-chat` set by Shell only while assistant is active;
`grid-template-rows:minmax(0,1fr)` on the chat layout; min-heights removed;
`overscroll-behavior:contain`; sidebar `.nav-list` shrinkable;
`.chat-session-list{grid-template-columns:minmax(0,1fr)}` + `> *{min-width:0}`.

Verification (local production build + headless Chromium, 1440×900):
- Assistant metrics: composer bottom 825 ≤ viewport 900 ✓; panel bottom 839
  = page-scroll bottom − padding ✓; messages scrollHeight 3036 > clientH 504 ✓;
  stuck to bottom (scrollTop 2532 = max) ✓; wheel −800/+800 → 1732 → 2532 ✓.
- At 1366×768: composer bottom 693 ≤ 768 ✓ (panel bottom 707).
- Title after fix: row 230px (was 437px), title scrollW 377 > clientW 170,
  ellipsis rendered inside the row ✓ (screenshot crop reviewed).
- Dashboard after visiting assistant: `overflow-y:auto` restored ✓.
- Screenshots of all 9 pages reviewed individually:
  `docs/screenshots/v253_*.png` (13 files incl. assistant light/scrolled-up/
  1366×768 and short-window dashboard). No layout defects found beyond the
  title clipping fixed above. (Materials/history/reports/settings first
  captures showed only the Suspense spinner — slow chunk parse under the
  sandbox; re-taken with content waits, all render correctly.)
- CI: Frontend/Engine success (52757629990); Tauri Windows Build for tag
  v2.5.3 success (52757631198) after force-moving the tag to e4569d3.
- Release v2.5.3 published (id 503960127): setup.exe 47,448,862 B
  (asset 971818166), MSI 48,226,304 B (asset 971818401), both `uploaded`.
