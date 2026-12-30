# Performance Optimization — v2.5.2 changes and measured results

Environment: same headless-Chromium sandbox as the baseline
(`docs/PERFORMANCE_AUDIT.md`). Raw after-run output:
`docs/perf/perf_after.txt`. CPU in this sandbox is shared and noisy:
three runs of comparable builds produced cold-start wall times of
6936 / 9732 / 20172 ms, so **page-visit wall times below are reported for
transparency but are not used to claim wins or losses**. The claims below
rest on deterministic, low-variance measures (browser navigation timing,
in-process import timing, DOM identity probes).

## Changes made

1. **Lazy `requests` import (Python engine).** `providers.py` and
   `pubchem_api.py` now load `requests` only when a session/exception type
   is actually needed. Verified: `import engine.engine_main` no longer puts
   `requests`/`urllib3` in `sys.modules`.
2. **Keep-alive heavy pages.** Lab/Molecule/Assistant stay mounted
   (`display:none` when inactive). No WebGL context recreation, no scene
   rebuild, chat scroll/form state preserved. Activation effects re-read
   only external state (assistant lab preset, staged molecule CID, lab
   context chip).
3. **Render-loop pause.** `frameloop="never"` on Lab/Molecule canvases
   while inactive → zero background rendering cost.
4. **Idle prefetch.** Heavy chunks (Lab/Molecule/Assistant/Dashboard) warm
   via `requestIdleCallback` (4 s timeout; 1.5 s timer fallback) after
   first paint, so first visits don't block on download/parse.

## Measured results (deterministic measures)

| Measure | Before (2.5.1) | After (2.5.2) | Δ |
|---|---|---|---|
| Navigation timing duration | 703.5 ms | 240.2 ms | −66% |
| domInteractive | 523.7 ms | 115.6 ms | −78% |
| Engine import, best-of-5 in-process | 175.8 ms* | 91.9 ms | −48% |
| `requests` at engine startup | imported (~85 ms chain) | not imported | removed |

\* measured after the first of the two lazy fixes landed (requests still
pulled via PubChem client); the fully-lazy build is 91.9 ms.

Keep-alive structural proof (`tools/perf/probe_keepalive.py`,
`probe_flip.py`): the Lab canvas **element identity is preserved** across
dashboard and molecule round-trips; JS-measured return-to-lab visibility
flip was 1448 ms inside the software-GL sandbox (includes the activation
state reload + React render under CPU saturation; Playwright's rAF-based
visibility poll reported 9.5 s due to poll starvation — the JS measure is
the honest one). On GPU hardware the flip is a display toggle with no
scene rebuild — that is the user-visible win this change exists for.

Reported for completeness (noisy sandbox wall times, after-run):
visit-1 Lab 16718 · Molecule 23453 · Assistant 21287 ms; visit-2 Lab 17765 ·
Molecule 10979 · Assistant 9819 ms; lab FPS 1.7 (SwiftShader software GL —
**not** app performance); page errors: none in any run.

## What still needs real-hardware measurement

60 fps interaction on ordinary Windows hardware, RAM/CPU/GPU under load,
and multi-hour leak behavior cannot be measured in this sandbox. The
Windows CI build (see `docs/FINAL_TEST_REPORT.md`) plus the harness in
`tools/perf/` are provided so these numbers can be captured on the actual
installer. No Windows/GPU figures are claimed in this document.
