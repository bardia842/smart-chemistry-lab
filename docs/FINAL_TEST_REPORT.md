# Final Test Report — Smart Chemistry Lab 2.5.2 (pre-release, local gates)

## Run in this environment (actual results)

| Gate | Result |
|---|---|
| `npm run typecheck` (`tsc -b --noEmit`) | ✅ clean (exit 0) |
| `npm run build` | ✅ built (6.2 s); `dist` 4.6 MB |
| `pytest tests -q` | ✅ **61 passed** (incl. 2.5.0 agent-tool tests + 2.5.1 regression tests: history dedupe, ZWNJ parsing, session-type strictness) |
| Browser E2E probes (headless Chromium, production build) | ✅ zero page errors in every run |
| Keep-alive probe (`tools/perf/probe_keepalive.py`): canvas element identity across dashboard & molecule round-trips | ✅ same element preserved; canvas counts 2 (lab) / 4 (lab+molecule) |
| Return-to-lab flip (JS-measured, `probe_flip.py`) | ✅ 1448 ms in software-GL sandbox incl. activation reload (display flip, no rebuild) |
| Sidebar collapse (`Ctrl+B`) | ✅ class toggles; width 248 px ↔ 68 px |
| Status bar | ✅ shows engine `browser-local · v2.5.2`, `pH 1.000 · +0.00 mL`, section, `Ctrl+K` |
| `Ctrl+1` shortcut | ✅ activates first nav section |
| Assistant renders + composer present | ✅ |
| Right-click context menu (`probe_ctx.py`) | ✅ menu «کپی متن پیام / کپی بدون اکشن‌ها» appears, closes after copy |
| Lazy imports | ✅ `'requests' in sys.modules == False` after engine import; sessions still construct on demand (pytest green) |
| Engine import, best-of-5 | ✅ 175.8 ms → 91.9 ms (−48%) |
| Navigation timing | ✅ duration 703.5 → 240.2 ms; domInteractive 523.7 → 115.6 ms |
| Screenshots (this build) | ✅ `docs/screenshots/v252_*.png` (6) |

Scientific accuracy is covered by the pytest suite (analytical titration
checks from 2.5.0/2.5.1 remain green; 2.5.2 changed no science code paths —
Python diff is import-timing only).

## Not run here — required before calling 2.5.2 "Stable"

These cannot be executed in this Linux sandbox and are **not** claimed:

1. **Windows installer build** — only GitHub Actions (Windows runner) can
   build the Tauri `--windowed` installer + engine exe. Requires pushing
   `tauri-react` (awaiting an ephemeral fine-grained repo token from the
   maintainer; none is stored in the repo).
2. **Clean-Windows install test** (install → launch without dev tools →
   bundled engine responds). Historically gated by CI smoke checks.
3. **Real-hardware performance**: 60 fps interaction, RAM/CPU/GPU, multi-
   hour memory-leak soak. The sandbox numbers in
   `docs/PERFORMANCE_OPTIMIZATION.md` are same-environment deltas only.
4. **Flutter shell**: no Flutter/Dart SDK exists in this environment (see
   `docs/DESKTOP_TRANSFORMATION.md` for the recorded decision and the
   migration path).

## Release rule

Tag `v2.5.2` and publish the GitHub Release **only after** the Windows CI
workflow is green and its installer assets are verified present, per the
project's standing rule against declaring unverified work done.

## Addendum — Flutter desktop shell verification moved to CI

The sandbox (1.9 GiB RAM) cannot run the Dart analysis server over
fluent_ui (OOM-killed twice). Per maintainer direction, all Flutter tests
run in GitHub Actions: `.github/workflows/flutter-desktop.yml`
(windows-latest: `flutter pub get` → `flutter analyze` → `flutter test`
→ `flutter build windows --release` + artifact upload). Local evidence at
commit time: SDK 3.50.4 runs, `pub get` resolved 43 dependencies, icon
identifiers and Fluent color tokens verified by source grep. The Flutter
shell must not be called verified/stable until that workflow is green.

## CI outcomes (2026-12-29, all on GitHub Actions)

All verification now runs in GitHub Actions (maintainer direction: tests in
CI, not in the sandbox):

| Workflow | Run | Result |
|---|---|---|
| Frontend and Engine CI | 52723609766 | ✅ success |
| Tauri Windows Build (branch) | 52723609512 | ✅ success |
| Tauri Windows Build (tag v2.5.2) | 52727409225 | ✅ success |
| Flutter Desktop (analyze → test → windows build) | 52725315990 | ✅ success after 3 fix iterations (API alignment: legacy window_manager, RadioGroup, showFlyout) |

### Release v2.5.2 published

https://github.com/bardia842/smart-chemistry-lab/releases/tag/v2.5.2 (id 503748626)

| Asset | Bytes | Asset id |
|---|---|---|
| Smart.Chemistry.Lab_2.5.2_x64-setup.exe | 47,448,710 | 970926327 |
| Smart.Chemistry.Lab_2.5.2_x64_en-US.msi | 48,222,208 | 970926079 |
| SmartChemistryLab-FlutterShell-Windows-preview.zip | 14,391,613 | 970926668 |

Flutter shell status: `flutter analyze` clean, `flutter test` green, Windows
release build produced by CI. Visual/runtime QA of the Flutter GUI still
requires launching the preview build on a real Windows desktop — compile-
and test-verified, not yet eyeball-verified.
