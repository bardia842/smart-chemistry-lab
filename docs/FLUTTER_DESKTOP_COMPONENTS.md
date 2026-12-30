# Flutter Desktop Components — Research & Integration (2.5.2)

Desktop color schemes and iconography differ fundamentally from web design.
For the Flutter desktop shell we researched real Flutter component packages
on GitHub/pub.dev (verified via the GitHub API, cloned and source-checked
locally) instead of hand-rolling web-style widgets in Dart.

## Selected components (verified, actively maintained)

| Package | Repo | Version | License | Role |
|---|---|---|---|---|
| `fluent_ui` | github.com/bdlukaa/fluent_ui (3,497★, pushed 2026-12-29) | 4.18.2+1 | BSD-3-Clause | WinUI 3 controls: `NavigationView`, `NavigationPane` (collapsible), `TitleBar` + `WindowButtons`, `FluentThemeData`, `FluentIcons`, flyouts, dialogs, InfoBar |
| `window_manager` | github.com/leanflutter/window_manager (853★) | 0.5.2 (pinned) | MIT | Hidden/custom title bar (`TitleBarStyle.hidden`), minimum size, show/close control |
| `flutter_acrylic` | github.com/alexmercerind/flutter_acrylic | 1.1.4 | BSD-3-Clause | Mica/Acrylic window materials (`WindowEffect.mica`) |
| `lucide_icons_flutter` | github.com/vqh2602/lucide-flutter-main | 4.0.5 | — | Lucide icon set (same family as the React build) for gaps in the Fluent set |

Rejected: `bitsdojo_window` (last push 2023-12-24 — stale; `window_manager`
is the maintained path and is what the fluent_ui gallery itself uses).
`window_manager` is pinned to the 0.5.x legacy API deliberately: 0.7+ pulls
a nativeapi build hook requiring GTK dev packages on Linux hosts, while the
0.5.x API (`windowManager` singleton, `WindowListener` mixin) is stable and
complete for this shell. Screenshots of the Flutter widgets are rendered by
golden tests in CI (the dev sandbox cannot compile the app within its RAM)
and archived as the `flutter-assistant-screenshots` workflow artifact.

## Desktop color scheme (Fluent/WinUI tokens)

The shell uses `FluentThemeData` resource tokens — generated in fluent_ui
from Microsoft's own WinUI theme resources
(`microsoft-ui-xaml/CommonStyles`), i.e. the exact palette of Windows 11
desktop apps, fundamentally different from a web palette (neutral,
translucent surfaces layered over the Mica material, system accent):

| Token | Light | Dark |
|---|---|---|
| `solidBackgroundFillColorBase` | `#F3F3F3` | `#202020` |
| `textFillColorPrimary` | `#000000` @ 89% | `#FFFFFF` |
| `cardBackgroundFillColorDefault` | `#FFFFFF` @ 70% | `#FFFFFF` @ 5% |
| `layerFillColorDefault` | `#FFFFFF` @ 50% | `#3A3A3A` @ 30% |
| `controlFillColorDefault` | `#FFFFFF` @ 70% | `#FFFFFF` @ 6% |

Brand accent: teal `AccentColor` swatch (normal `#0D9488`), matching the
existing app identity. Window material: Mica via `flutter_acrylic`
(`Window.setEffect(effect: WindowEffect.mica, dark: …)`, re-applied on
theme change; `Window.hideWindowControls()` on Windows so caption buttons
are drawn by the app — no browser/OS web chrome anywhere).

## Icons (identifier-verified against cloned package sources)

Primary set — `FluentIcons` (ships inside `fluent_ui`): `home`, `test_beaker`,
`database`, `chat_bot`, `history`, `document`, `settings`, `search`, `add`,
`copy`, `refresh`, `more`, `edit`, `delete`, `chevron_down`, `send`, `stop`,
`microphone`, `info`, `sunny`, `attach`, `check`/`dismiss` absent (not used).

Gap fillers — `LucideIcons` (verified present): `testTubes`, `atom`,
`panelLeft`, `sun`, `moon`, `arrowUp`, `square`, `flaskConical`, `key`,
`ellipsis`, `bot`, `sparkles`. (`panelLeft`/`ellipsis`/`bot`/`sparkles` are
verified available for future use; the shell currently uses the pane's
built-in toggle button.)

## Shell architecture (`desktop_flutter/`)

- `NavigationView` + `TitleBar` with `WindowButtons` caption controls,
  jump-to-section box in the title bar, theme/lang toggles in `endHeader`.
- `NavigationPane` expanded by default with built-in collapse toggle
  (desktop convention), sticky indicator, nine sections in the same order
  as the React shell.
- Keep-alive page bodies via `paneBodyBuilder` + `IndexedStack`
  (visited pages only) — returning to a page never rebuilds it.
- `EngineBridge`: spawns the identical Python engine over stdio JSON-lines
  (UTF-8 forced; `pythonw` preferred on Windows so no console window ever
  shows), including streaming `ai.ask` (`stream`/`delta` frames).
- Assistant page follows the ChatGPT desktop layout: grouped sessions
  sidebar (امروز/دیروز/۷ روز گذشته/قدیمی‌تر), centered 768px message
  column, user bubbles at the inline-end, assistant rows with avatar +
  icon actions, pill composer (+ flyout quick prompts, circular
  send/stop), disclaimer line. Markdown is shown as text with the internal
  ```scl-actions block stripped in this first cut; action cards and rich
  markdown rendering are the documented next step.
- Lab page binds real engine methods (`lab.state`, `lab.addBase`,
  `lab.equivalence`, `lab.fillBurette`, `lab.reset`, `lab.phAt`); dashboard,
  materials, history, reports, settings and PubChem/Molecule pages call
  their verified engine methods. The interactive 3D viewer remains a
  future chrome-free WebView2 specialist view (hybrid architecture).

## Verification

Flutter 3.50.4 (Dart 3.14.4) was installed in the dev sandbox and
`flutter pub get` resolved cleanly (43 dependencies). `flutter analyze`
exceeds the sandbox's 1.9 GiB RAM (analysis server OOM-killed), so — per
maintainer direction — **all tests run in GitHub Actions**
(`.github/workflows/flutter-desktop.yml`, windows-latest: pub get →
analyze → test → `flutter build windows --release` → artifact). Nothing
about the Flutter shell is claimed verified until that workflow is green.
