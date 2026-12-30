# Desktop Transformation — Smart Chemistry Lab 2.5.2

## Goal

Remove every trace of "website in a window": no URL concepts, no browser
chrome affordances, no page-reload navigation, no reusable WebGL/context
rebuilds when switching sections. The app must behave like a native desktop
program: its own window frame, menus, sidebar, status bar, dialogs/menus,
keyboard model and internal state preservation.

## Architecture decision (recorded honestly)

The 2.5.2 brief specified **Flutter Desktop** as the main UI with React only
inside specialist modules. This sandbox has **no Flutter/Dart SDK**
(`which flutter dart` → not found; only node/npm/python3), and the shipping
app is Tauri 2 + React 19. Writing an unverifiable Flutter shell here would
produce code that cannot be compiled, run, or tested — which violates the
project rule "never report untested work as done".

Decision taken for 2.5.2: **complete the desktop transformation inside the
current stack to native-desktop standards**, without breaking any existing
feature, test, or the Python engine protocol. The transformation is
structural (window management, navigation, state lifetime), not cosmetic.

### Flutter migration path (future work, ready when an SDK is available)

The engine protocol (JSON-lines over stdio), SQLite schema, and scientific
core are UI-agnostic, so a later migration is a shell swap, not a rewrite:

| Current (Tauri/React) | Flutter equivalent |
|---|---|
| `Shell.tsx` titlebar/sidebar/statusbar | `StatefulWidget` shell with `Window` API (bitsdojo_window / window_manager) |
| Pages (React.lazy) | Routes with `Offstage` keep-alive (same policy as 2.5.2) |
| Three.js canvases | WebView2 specialist viewers (embedded, chrome-free) — unchanged |
| ECharts | WebView2 specialist viewers — unchanged |
| `engineCall` stdio JSON-lines | identical protocol, Dart `Process.start` |

Until that migration is actually built and verified, this document does not
claim Flutter deliverables.

## What changed structurally in 2.5.2

1. **Keep-alive internal "windows"** — heavy pages (Virtual Lab, Molecular
   Viewer, AI Assistant) stay mounted once visited. Their WebGL contexts,
   camera/scene state, chat scroll position and form state survive
   navigation; returning is a display flip, not a rebuild. Light pages keep
   fresh-open semantics. Verified by canvas-identity probes
   (`tools/perf/probe_keepalive.py`).
2. **Render-loop discipline** — Three.js canvases use `frameloop="never"`
   while their page is inactive: background pages cost zero GPU/CPU.
3. **Collapsible desktop sidebar** — icon rail ↔ full labels, persisted in
   `localStorage`, toggled by button or `Ctrl+B`, animated width transition.
4. **Mouse-driven native feel**
   - Custom-drawn titlebar with real Tauri window controls (min/max/close),
     App/View/Go dropdown menus — already present, kept.
   - Right-click context menu on assistant messages (Copy message / Copy
     without actions) — new in 2.5.2, verified end-to-end.
5. **Keyboard model** (desktop-first, verified):
   - `Ctrl+K` command palette with arrow-key navigation + Enter
   - `Ctrl+1…9` jump to sections, `Ctrl+,` settings, `Ctrl+B` sidebar
6. **Status bar** — live engine identity/version, current lab pH and added
   volume, active section, shortcut hint. Updates with lab interactions.
7. **Idle prefetch** — heavy page chunks warm during idle time after first
   paint so first visits never block on chunk download/parse.
8. **No functional regressions** — chat scroll containment, streaming,
   action cards, experiment dedupe and history behavior from 2.4.x–2.5.1
   are preserved (61 pytest tests green; browser E2E zero page errors).

## Deliberately unchanged

- Python sidecar stays invisible (windowed build + `CREATE_NO_WINDOW`).
- WebView content (Three.js/ECharts) has no browser chrome by construction:
  it is canvas/SVG inside the app surface, never a navigable web page.
- SQLite storage and AI provider settings: untouched by 2.5.2.

## Screenshots (v2.5.2, this build)

- `docs/screenshots/v252_dashboard.png`
- `docs/screenshots/v252_lab.png`
- `docs/screenshots/v252_molecule.png`
- `docs/screenshots/v252_assistant_dark.png`
- `docs/screenshots/v252_assistant_light_collapsed.png`
- `docs/screenshots/v252_command_palette.png`
