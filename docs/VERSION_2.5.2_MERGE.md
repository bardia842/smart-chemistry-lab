# Version 2.5.2 Merge Record

## Branch/history audit (performed before any 2.5.2 change)

- Shipping branch: `tauri-react`.
- History is **linear**: `ccc6de2` (v2.5.1) → parent `56696a8` (v2.5.0) →
  `cc8e404` (v2.4.1) → … Both 2.5.0 features (agent tools: predictable pH,
  titrant actions, report export, open-page cards) and 2.5.1 fixes (history
  dedupe, light-theme palette, table/code CSS, ZWNJ parsing) are already in
  this single ancestry — there was nothing to cherry-pick and no conflicts
  to resolve; 2.5.2 is built directly on top.
- No git tags existed. Branches `main` and `qml-rebuild` are earlier app
  generations (pre-Tauri); they were **not** merged — merging them would
  regress features that only exist on `tauri-react`. Recorded as a
  deliberate decision, not an oversight.

## What 2.5.2 adds on top (no feature removals)

- Desktop shell: collapsible sidebar (`Ctrl+B`, persisted), status bar,
  keyboard shortcuts (`Ctrl+1…9`, `Ctrl+,`), palette arrow navigation,
  assistant-message context menu.
- Keep-alive for Lab/Molecule/Assistant pages + idle prefetch +
  `frameloop` pause when hidden.
- Lazy `requests` imports in the Python engine (providers + PubChem).
- Unslop gradient/glow cleanup (see `docs/UNSLOP_AUDIT.md`).

## Version bump (2.5.1 → 2.5.2), grep-verified in code/config only

`package.json`, `src-tauri/tauri.conf.json`, `src-tauri/Cargo.toml`,
`engine/engine_main.py`, `src/components/layout/Shell.tsx`,
`src/pages/SettingsPage.tsx`, `src/services/engine.ts`.
Historical documents (`docs/TEST_REPORT.md` §§11–12) keep their 2.5.0/2.5.1
record unchanged.

## Data compatibility

- **No SQLite schema changes in 2.5.2** → zero migration risk; existing
  databases open unchanged.
- AI provider settings and session storage format untouched.
- The 2.5.1 experiment-history dedupe guarantees remain in force.
- Local python changes are import-timing only; all 61 pytest tests pass.
