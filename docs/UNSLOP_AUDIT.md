# Unslop Audit — Smart Chemistry Lab 2.5.2

Method: the **Unslop** design-review skill
([github.com/heydamir/unslop](https://github.com/heydamir/unslop), by
**Damir Sokolovsky**, licensed **CC BY 4.0** — see
`.agents/skills/unslop/UNSLop-LICENSE.txt`). The skill is installed in this
repo at `.agents/skills/unslop/` and was applied page by page using its
signs checklist (`references/signs.md`) and RTL rules (`references/rtl.md`).

## Signs found and fixed in 2.5.2

### Global

1. **Decorative gradients everywhere (24 `linear-gradient` occurrences).**
   Removed from components; only 3 remain, all functional:
   - the pH scale strip (a real scientific color scale, `index.css:845`),
   - the virtual-lab blueprint grid texture (stage backdrop, not decoration).
2. **Web-style fixed sidebar** → desktop collapsible rail with persisted
   state and `Ctrl+B`; icon-only mode at 68 px with centered glyphs.
3. **No status surface** → native status bar (engine, live pH/volume,
   section, shortcut hint) like desktop IDEs/tools.
4. **Mouse-only navigation** → full keyboard model (palette arrows,
   `Ctrl+1…9`, `Ctrl+,`, `Ctrl+B`) and visible active-row highlight in the
   command palette.

### Molecule page (`docs/screenshots/v252_molecule.png`)

- Rainbow gradient cells (`.mol-strip-cell.cell-0…7`) → flat solid colors
  (same hues, first stop). Flat = desktop data strip, not web decoration.
- Gradient + glow on the 2D/3D toggle (`.mol-view-toggle button.active`)
  → flat `var(--accent)`, no shadow glow.
- Glass-gradient molecule cards (`.mol-card`) → flat `var(--surface)`.

### Assistant page (`v252_assistant_dark.png`, `v252_assistant_light_collapsed.png`)

- Chat messages had no desktop affordances → right-click context menu
  (Copy message / Copy without actions), backdrop-dismiss, clamped to
  viewport. Verified in-browser.
- Light theme panel verified rgb(251, 250, 247); dark rgb(38, 38, 36)
  (values carried over from the 2.5.1 sweep, unchanged in 2.5.2).

### Virtual Lab / Dashboard

- Kept-alive scenes remove the "reload the page" feel under navigation.
- Ambient theme background gradients were **kept deliberately**: they are
  application-wide lighting, not per-component decoration, and removing
  them would be a rebrand, not an unslop fix. Recorded here so the decision
  is explicit rather than accidental.

## RTL notes (from `references/rtl.md`)

- Logical properties (`inset-inline-start`, `text-align: start`,
  `border-inline-end`) already used throughout; no new physical-direction
  rules were introduced in 2.5.2 (status bar uses flex row, direction-aware
  by `dir`).
- Persian text keeps zero letter-spacing; Vazirmatn pairing unchanged.

## Attribution

Unslop skill © Damir Sokolovsky (@heydamir), CC BY 4.0.
https://github.com/heydamir/unslop — installed under
`.agents/skills/unslop/` with license file intact.
