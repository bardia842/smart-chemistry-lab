# Performance Audit — Baseline (v2.5.1, before 2.5.2 optimizations)

Measured in the build sandbox: headless Chromium (SwiftShader software GL),
`npm run preview` serving the production `dist`, shared/variable CPU.
**These numbers are a same-environment baseline for before/after deltas —
they are NOT representative of Windows/GPU hardware.** Raw output:
`docs/perf/perf_baseline.txt`; harness: `tools/perf/perf_measure.py`.

## Browser measurements (v2.5.1)

- Cold start to dashboard interactive: **6936 ms**
- Navigation timing: duration **703.5 ms**, domInteractive **523.7 ms**,
  transferSize 714 B (HTML only; assets are static chunks)
- Visit 1 (first open): Lab 16606 · PubChem 10908 · Materials 4852 ·
  Molecule 13299 · Assistant 14860 · History 3358 · Reports 6318 ·
  Settings 5731 · Dashboard 8817 ms
- Visit 2 (re-open): Lab 9200 · PubChem 6106 · Materials 8291 ·
  Molecule 8369 · Assistant 6612 · History 2102 · Reports 4655 ·
  Settings 3349 · Dashboard 11592 ms
- Lab rAF FPS (3 s): **2.0** — software-GL artifact of the sandbox,
  explicitly not app performance.
- Page errors: none.

Structural causes identified at baseline:

1. **Every navigation remounted the page** (`AnimatePresence mode="wait"`):
   WebGL context + scene graph rebuilt on each Lab/Molecule visit; chat
   scroll/form state destroyed on each Assistant visit.
2. **Three.js render loops always on**, including hidden pages.
3. **Heavy chunks loaded on first visit only** (no warm-up), blocking the
   first Lab/Molecule/Assistant open on download + parse.
4. **Python engine imported the full `requests`+`urllib3` chain at startup**
   (collectively ~85 ms of the ~176 ms engine import) although HTTP is only
   needed when an AI/PubChem session is created.

## Python engine import profile (baseline, `-X importtime`)

Cumulative: `engine.engine_main` 176429 µs · `app_controller` 148053 µs ·
`ai_assistant.assistant` 104168 µs · `providers` 85688 µs · `requests`
84663 µs · `urllib3` 52476 µs · `database_manager` 21831 µs.

## Bundle (baseline `dist`, 4.6 MB)

- echarts chunk 1,109,150 B · OrbitControls chunk 940,423 B ·
  index 394,063 B · AssistantPage 306,277 B · lib 162,764 B · CSS 71,344 B
- Code-splitting already existed via `React.lazy`; the cost was paid at
  first visit and on every remount.
