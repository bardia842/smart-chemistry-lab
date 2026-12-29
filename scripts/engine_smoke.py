#!/usr/bin/env python3
"""Drive an engine executable (frozen sidecar or python script) over stdio JSON-lines.

Used in CI after building the PyInstaller sidecar so a frozen-only startup or
dashboard failure is caught before packaging, instead of on a user's laptop.
Usage: python scripts/engine_smoke.py <engine-executable> [extra engine args...]
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if len(sys.argv) < 2:
        print("usage: engine_smoke.py <engine-executable>", file=sys.stderr)
        return 2
    exe = sys.argv[1]
    extra = sys.argv[2:]
    db_path = str(Path(tempfile.mkdtemp(prefix="scl-smoke-")) / "smoke.db")
    requests = [
        {"id": 1, "method": "ping", "params": {}},
        {"id": 2, "method": "dashboard", "params": {}},
        {
            "id": 3,
            "method": "lab.reset",
            "params": {
                "acid": {"name": "HCl", "concentration": 0.1, "volume_ml": 25.0, "kind": "strong"},
                "base": {"name": "NaOH", "concentration": 0.1, "kind": "strong"},
                "indicator": "universal",
            },
        },
        {"id": 4, "method": "dashboard", "params": {}},
    ]
    payload = "\n".join(json.dumps(r, ensure_ascii=False) for r in requests) + "\n"
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    proc = subprocess.run(
        [exe, *extra, "--db", db_path],
        input=payload,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=180,
    )
    if proc.returncode != 0:
        print(f"engine exited with code {proc.returncode}", file=sys.stderr)
        print(proc.stderr[-3000:], file=sys.stderr)
        return 1
    responses = []
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line:
            responses.append(json.loads(line))
    if len(responses) != len(requests) or not all(r.get("ok") for r in responses):
        print("unexpected responses:", json.dumps(responses, ensure_ascii=False)[:3000], file=sys.stderr)
        print(proc.stderr[-3000:], file=sys.stderr)
        return 1
    dashboard = responses[1].get("result") or {}
    ph = (dashboard.get("state") or {}).get("ph")
    print(f"engine smoke OK ({exe}): ping + dashboard (pH={ph}) + lab.reset + dashboard")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
