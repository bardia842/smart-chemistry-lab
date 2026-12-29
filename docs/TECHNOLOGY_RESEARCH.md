# Technology Research — Smart Chemistry Lab QML Rebuild

Date: 2026-12-29 · Branch: `qml-rebuild` · Scope: replace the PySide6 Widgets UI
with a C++ / Qt 6 / Qt Quick (QML) frontend and keep the proven Python
chemistry engine as the scientific core. All builds/tests/screenshots run on
GitHub Actions (Windows + Linux runners); nothing is installed or executed in
the development sandbox.

## 1. Sources actually opened during this research

| # | Source | URL | What was verified |
|---|--------|-----|-------------------|
| 1 | Qt Quick 3D documentation | https://doc.qt.io/qt-6/qtquick3d-index.html | Module purpose, `QtQuick3D` / `.Helpers` imports, CMake usage, PrincipledMaterial/PBR guides, dynamic model creation examples |
| 2 | Qt Charts documentation | https://doc.qt.io/qt-6/qtcharts-index.html | **Deprecated since Qt 6.10**, Qt Graphs is the replacement, GPLv3/commercial license, requires `QApplication` |
| 3 | FluentUI (zhuzichu520) GitHub | https://github.com/zhuzichu520/FluentUI | MIT, Qt 6 main branch, component catalog (FluButton, FluTextBox, FluNavigationView, FluTableView…), requires ShaderTool + Core5Compat; README redirects to “FluentUI Pro” |
| 4 | KDE Kirigami (search + KDE docs) | https://invent.kde.org/frameworks/kirigami · https://develop.kde.org/docs/getting-started/kirigami/ | LGPL-2.0+/3.0, convergent mobile/desktop framework on Qt Quick Controls, KDE HIG identity, KF6/CMake-ECM build |
| 5 | Qt TextEdit/Text QML docs (via search excerpts) | https://doc.qt.io/qt-6/qml-qtquick-textedit.html | Native `Text.MarkdownText` = CommonMark + GitHub tables/task lists since Qt 5.14 |
| 6 | qmarkdown GitHub (search excerpt) | https://github.com/lebedenko/qmarkdown | MIT, cmark-based native QML MarkdownView, Qt ≥ 6.8, v0.3.0 early; links/images/tables not yet rendered |
| 7 | Qt Advanced Docking System GitHub (search excerpt) | https://github.com/githubuser0xFFFF/Qt-Advanced-Docking-System | LGPL-2.1, **Widgets-only** docking framework (PySide6 bindings exist) |
| 8 | Vazirmatn GitHub | https://github.com/rastikerdar/vazirmatn | SIL OFL-1.1, Persian/Arabic typeface, Latin glyphs combined from Roboto, 9 weights + variable font |
| 9 | PySide6 QML guides (search excerpt) | https://www.pythonguis.com/tutorials/pyside6-qml-qtquick-python-application/ | Python-hosted QML is supported; backend objects exposed to QML |

## 2. Options evaluated

### 2.1 Frontend / host architecture

| Option | Pros | Cons | Verdict |
|--------|------|------|---------|
| **A. C++ Qt 6 host (QGuiApplication + QQmlApplicationEngine) + Python engine process over IPC** | Real C++/Qt6/QML stack as required; UI process isolated from engine crashes/network stalls; each side packaged/tested independently; engine needs no Qt at all (lean PyInstaller build); native file dialogs, `windeployqt` deployment | Two executables to package; IPC protocol to design/maintain | **CHOSEN** |
| B. PySide6-hosted QML (Python owns QGuiApplication) | Single process, direct Python calls, fastest to wire | Not a C++ frontend; PySide6 in the shipped app (~large), previous Widgets app already proved heavy; user explicitly requires C++ | Rejected (requirement) |
| C. Keep PySide6 Widgets, restyle | Lowest migration cost | Exactly the “cosmetic QSS fix” the mission forbids; no Qt Quick/Quick3D | Rejected |

### 2.2 IPC between C++ frontend and Python engine

| Option | Assessment |
|--------|------------|
| **JSON Lines over stdio (QProcess pipes)** | **Chosen.** One JSON object per line `{id, method, params}` → `{id, ok, result\|error}`. Trivially debuggable, line-buffered streaming works for chat/lab updates, no ports/firewall/antivirus friction, works identically on Windows/Linux CI. |
| Embed CPython (Python C API) | ABI coupling to a specific CPython build; PyInstaller-incompatible; an engine segfault kills the UI. Rejected. |
| Local TCP/HTTP server | Port conflicts, Windows firewall prompts, security surface. Rejected. |
| COM / D-Bus / named pipes | Platform-specific, much more code. Rejected. |

### 2.3 UI component libraries

| Library | License | Maintenance / fit | Verdict |
|---------|---------|-------------------|---------|
| FluentUI (zhuzichu520/FluentUI) | MIT | Active (4.6k★ class project; Qt 6 branch), rich catalog (navigation, table, dialogs, toasts). **But:** upstream README now redirects to “FluentUI Pro”; requires Qt ShaderTool + Core5Compat; identity is Microsoft Fluent (not our scientific dark-navy identity); RTL/Persian behaviour unverified; frameless-window helpers are Windows-centric. | **Not adopted as a dependency.** Fluent *principles* (spacing/elevation/state discipline) inform our own components. Revisit if Pro stabilises with verified RTL support. |
| KDE Kirigami | LGPL-2.0+/3.0 | Mature KDE Frameworks 6, convergent design, but KDE/Breeze visual identity, KF6/ECM build chain on Windows, heavier packaging; Persian scientific-desktop fit is incidental. | Rejected (identity + packaging weight). |
| Qt Advanced Docking System | LGPL-2.1 | Excellent for Widgets IDE-style docking; **does not apply to a QML frontend**; our layouts are fixed scientific pages, not free docking. | Rejected (wrong toolkit). |
| Built-in Qt Quick Controls styles (Material/Universal/Fusion) | Qt LGPL/commercial (dynamic linking) | Material style imposes Google identity and touch metrics; Universal is Windows-centric; limited RTL form control. | Rejected as visual identity. |
| **Qt Quick Controls “Basic” + in-project components on a central Theme singleton** | Qt (LGPL dynamic link) | Full control of RTL, Persian typography, scientific form states; zero extra deps; components sized to this app only. | **CHOSEN** (components: Sidebar/NavItem, Button, TextField, ComboBox, Switch, Slider-row, Card, StatCard, Toast, TableRow/List, Dialogs, LoadingIndicator, ProgressBar, Tabs) |

### 2.4 Markdown rendering (chat)

| Option | Assessment |
|--------|------------|
| **Qt native `Text`/`TextEdit` with `textFormat: Text.MarkdownText`** | CommonMark + GitHub tables & task lists built into Qt Quick since 5.14 (source #5). Zero dependencies, correct Persian shaping via the text engine. **Chosen as the rendering core**, wrapped by our own block component that adds styled code boxes, table grids, blockquote rules and section spacing around it. |
| qmarkdown (MIT, cmark) | Promising native renderer, but v0.3.0 “bounded slice”: links/images/tables not yet rendered, Qt ≥ 6.8, API explicitly unstable (source #6). Rejected for now; documented as future candidate. |
| QWebEngineView HTML | Huge runtime/memory cost, previous project decision already against it. Rejected. |
| Hand-written full CommonMark parser | Reinventing a standard; error-prone. Rejected (only a thin *block splitter* is hand-written: fenced code, tables, headings are routed to native/styled items). |

### 2.5 Charts

| Option | Assessment |
|--------|------------|
| Qt Charts | **Deprecated since Qt 6.10**, GPLv3/commercial licensing (source #2), requires `QApplication`. Rejected. |
| Qt Graphs | Official replacement with native RHI rendering; API still maturing across 6.8–6.10 and adds a module to deploy. Deferred. |
| **Custom QML chart (QtQuick Shapes)** | Polyline + axes + equivalence marker + hover readout; zero extra modules/licenses; labels/RTL fully controlled; 220-point titration curves are trivial for ShapePath. **Chosen.** Exported PNG charts still come from the Python engine (Matplotlib) as before. |

### 2.6 3D visualisation

| Option | Assessment |
|--------|------------|
| **Qt Quick 3D** (`View3D`, PrincipledMaterial incl. transmission/opacity, lights+shadows, `QtQuick3D.Helpers` orbit camera, dynamic node creation per source #1) | Native to the QML scene graph; same process/GPU path as the UI; procedural glassware (beaker/burette/erlenmeyer/flask/stand/magnetic stirrer/hotplate) built from meshes with transparent PBR glass and coloured liquid volumes; molecule atoms/bonds created dynamically from engine SDF data. **Chosen for both lab and molecule scenes.** |
| VTK / PyVista | Superb scientific visualisation, but very large native/Python stacks and awkward embedding into a Quick scene (offscreen-render → texture); would dominate package size. Rejected for the interactive UI scenes; may return later for offline analysis views. |
| Keep previous custom OpenGL (Python) | Worked, but it is a Widgets/Python artefact; superseded by the QML architecture. Archived, not deleted (see migration plan). |

### 2.7 Fonts

See `docs/TYPOGRAPHY.md`. Decision: **Vazirmatn** (SIL OFL-1.1, bundled static weights already in `assets/fonts/`): native Persian/Arabic shaping, Roboto-derived Latin glyphs for formulas/numbers, proven in the running app’s screenshots.

## 3. Final architecture

```
┌──────────────────────────── C++ host (Qt 6, QML) ────────────────────────────┐
│ main.cpp: QGuiApplication, fonts, QQmlApplicationEngine                      │
│ C++ context objects: EngineClient (QProcess + JSON-lines IPC),               │
│                      AppSettings (QSettings), FileHelper (save image/text)   │
│ qml/ (module SmartChemistryLab):                                             │
│   Theme.qml (design-token singleton) · components/ · pages/ (9 pages)        │
│   LabScene3D.qml · MoleculeScene3D.qml · TitrationChart.qml · MarkdownView   │
└──────────────────────────────────────┬───────────────────────────────────────┘
                          JSON lines / stdio (QProcess)
┌──────────────────────────────────────▼── Python engine (chemistry-engine) ───┐
│ engine/engine_main.py: reads {id,method,params}, writes {id,ok,result|error} │
│ Reuses unchanged: chemistry_engine · chemical_database (PubChem) · database  │
│ (SQLite) · virtual_lab simulation · ai_assistant · safety · reporting ·      │
│ app.controllers (AppController) · app.services.export_service (PDF/Excel…)   │
└──────────────────────────────────────────────────────────────────────────────┘
```

* **State ownership:** the engine process owns the simulation, current chemical,
  DB session and AI session (single stateful `AppController`). The frontend is a
  view: every action is a request; every response carries fresh state/curve.
* **Threading:** the engine is single-threaded over stdio but multi-second work
  (PubChem fetch, AI guest flow) runs in a worker thread *inside* the engine
  with the same JSON-lines replies; the UI never blocks (EngineClient queues by
  id; QML shows busy states). AI “streaming” is delivered as the final structured
  result (the guest provider itself is request/response; no fabricated token
  streaming).
* **Qt version pinning:** Qt **6.8 LTS** via `jurplel/install-qt-action` in CI
  (`modules: qtcharts` NOT used; `qtquick3d` required). CMake `qt_add_qml_module`
  embeds/styles QML into the executable; `windeployqt` (Windows) /
  `linuxdeployqt`-style manual bundling (Linux screenshots) produce the portable
  folder. Qt modules are used dynamically (DLLs shipped) consistent with LGPL use.
* **Packaging:** `dist/SmartChemistryLab/` = C++ exe + Qt runtime + `chemistry-engine.exe`
  (PyInstaller onefile, no PySide6) + embedded fonts/QML. A portable ZIP artifact
  is the release deliverable; an installer (Inno Setup) is a follow-up once the
  portable build is green on Windows.

## 4. Migration plan

1. **Research + docs** (this file, `TYPOGRAPHY.md`) — done before code.
2. **Archive** the PySide6 Widgets UI (`app/main_window.py`, `app/panels/`,
   `app/widgets/`, old GUI tests) under `legacy/python-widgets-ui/`; keep the
   Python backend (`app/controllers`, `app/services`, `modules/`, `database/`).
3. **Engine**: `engine/engine_main.py` JSON-lines server wrapping `AppController`
   (lab, PubChem, materials, molecule SDF, AI, history, reports, project files,
   QA seed hook used *only* by the screenshot CLI).
4. **C++ host + QML**: CMake project, Theme/design system, component library,
   9 pages, Quick3D lab + molecule scenes, custom Shape chart, Markdown chat.
5. **CI**: `qml-build.yml` (Windows: Qt+CMake build, engine PyInstaller build,
   windeployqt, smoke-run screenshot), `qml-screenshots.yml` (Linux Xvfb+Mesa:
   `--screenshot` CLI captures all 9 pages both themes → `docs/screenshots/`),
   `ci.yml` updated (engine/unit/scientific/integration tests, no old GUI tests).
6. **Iterate on real screenshots** (fix visual defects, re-run), update
   `docs/UI_PREVIEW.md`, merge `qml-rebuild` → `main`, verify main-branch CI +
   Windows builds green.

## 5. Rejected-library summary (one line each)

FluentUI — upstream redirects to Pro, identity/RTL mismatch, extra Qt modules.
Kirigami — KDE identity + KF6 Windows packaging weight. ADS — Widgets-only.
Qt Charts — deprecated 6.10 + GPLv3 + QApplication requirement. Qt Graphs —
deferred (maturing API). qmarkdown — v0.3, tables/links/rendering incomplete.
QWebEngine — size/memory. VTK/PyVista — embedding/size unsuitable for Quick scenes.
PySide6 single-process QML — not a C++ frontend; heavy runtime.
