# Typography — Smart Chemistry Lab (QML rebuild)

Date: 2026-12-29 · Companion to `TECHNOLOGY_RESEARCH.md` (font entries there).

## 1. Candidate evaluation

| Family | Persian/Arabic | Connected shaping | Latin & digits | Weights | License | Verdict |
|--------|----------------|-------------------|----------------|---------|---------|---------|
| **Vazirmatn** (rastikerdar/vazirmatn) | Native Persian/Arabic design | Correct joining/shaping, designed for UI screens | Latin glyphs combined from Roboto (project build combines Roboto for Latin); Latin + Persian digits | 9 weights (100–900) + variable; we bundle the 4 static TTFs already in `assets/fonts/` (Regular/Medium/SemiBold/Bold) | **SIL OFL-1.1** (see `assets/fonts/OFL.txt`) — commercial redistribution allowed, must keep license notice | **PRIMARY — chosen** |
| Noto Sans Arabic | Full Arabic-script coverage (Google Noto family) | Correct | Separate Latin companion (Noto Sans) needed for metrics harmony | 9 weights | OFL-1.1 | Viable fallback; not chosen: Persian-specific glyph details (e.g. ی/ک forms) and UI metrics of Vazirmatn are already proven in this app’s screenshots; carrying two families increases size |
| Noto Sans | No Arabic script | — | Excellent Latin | Multiple | OFL-1.1 | Latin-only; would still need an Arabic family beside it |
| IBM Plex Sans | No Arabic script (Plex Sans Arabic is a separate family) | — | Excellent Latin/figures | Multiple | OFL-1.1 | Rejected as primary (no Persian) |
| Inter | No Arabic script | — | Excellent UI Latin, tabular figures | Multiple | OFL-1.1 | Rejected as primary (Latin-only); unnecessary because Vazirmatn already ships matched Roboto Latin |

**Decision:** one family everywhere — **Vazirmatn** — for Persian, Arabic-script
labels, Latin formulas, numbers and units. This guarantees identical metrics
for mixed RTL/LTR scientific strings (e.g. `غلظت 0.1 mol/L`, `pH = 7.00`),
correct letter joining, and a single OFL notice to ship. Monospace contexts
(code blocks, raw JSON, SMILES/InChI strings) use the platform monospace stack
(`Consolas, "Cascadia Mono", monospace` on Windows; `DejaVu Sans Mono,
monospace` on Linux) — no extra font file, no license burden.

Bundling (distribution requirements): the four static TTFs + `OFL.txt` live in
`assets/fonts/`, are embedded into the C++ executable via Qt resources, and are
registered at startup with `QFontDatabase::addApplicationFont`. No runtime
download (proven requirement from the previous UI phase).

## 2. Type scale (design tokens — `Theme.qml`)

Base unit: 1 px at 100 % scaling; the Settings page scales `fontPx` (11–18)
around the Body size. Line-height is 1.35–1.5 × size for Persian (taller
ascenders/descenders than Latin).

| Token | Size (px) | Weight | Usage |
|-------|-----------|--------|-------|
| `display` | 28 | Bold (700) | Dashboard hero numbers / empty-state titles |
| `pageTitle` | 20 | Bold (700) | Page header title (dashboard/lab/…) |
| `sectionTitle` | 15 | SemiBold (600) | Card/section headings |
| `subheading` | 13 | SemiBold (600) | Group labels inside cards, table headers |
| `body` | 13 | Regular (400) | Default text, form labels |
| `bodyStrong` | 13 | Medium (500) | Emphasised body, button text base |
| `secondary` | 12 | Regular (400) | Secondary descriptions, hints |
| `caption` | 11 | Regular (400) | Timestamps, status dots text, axis labels |
| `button` | 13 | SemiBold (600) | All buttons |
| `input` | 13 | Regular (400) | Text fields, combos |
| `table` | 12.5 | Regular (400) | Table/grid cells |
| `formula` | 14 | Medium (500) | Chemical formulas (subscript-rich), pH readout uses `display` |
| `code` | 12.5 | Regular (400), monospace | Code blocks, JSON, SMILES/InChI |

Weights map to the bundled static files: 400 Regular, 500 Medium, 600
SemiBold, 700 Bold. (Qt selects the matching face by `font.weight` because each
registered TTF declares its OS/2 weight.)

## 3. Mixed-direction rules

* Persian prose is RTL; numbers, formulas (`H2SO4`, `OH⁻`), units (`mol/L`,
  `mL`, `°C`) and identifiers (CID, SMILES) stay LTR inside their runs. QML
  `Text` shaping handles bidi runs; labels are written Persian-first so a line
  never *starts* with a Latin token (the defect seen in the previous UI’s
  `CID: 887` line).
* Chemical formulas in dedicated formula displays are rendered with true
  subscripts (`<sub>` rich text) from the plain formula string — digits that
  follow an element symbol become subscript (e.g. `H<sub>2</sub>SO<sub>4</sub>`);
  charges keep Unicode superscripts (`⁻`, `⁺`) as stored.
* Scientific numbers use Latin digits with a dot decimal separator
  (`0.100000`, `25.00 mL`) in inputs/tables/charts for unambiguous parsing;
  prose may use Persian digits where purely decorative (counts in the
  navigation/footer) — never inside editable numeric fields.
* Minus signs in values/reports use `-` (hyphen-minus) from the engine data;
  the UI never reformats engine numbers, only displays them.

## 4. Verification

Typography is verified visually in the mandatory screenshot passes
(`docs/screenshots/`, both themes, 1600×900 and 1280×720): Persian joining,
hint glyphs at 11 px captions, formula subscripts, chart axis labels, and
Markdown chat (headings/lists/tables/code) in `ai_dark.png`.
