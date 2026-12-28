#!/usr/bin/env python3
"""Regression test for bounded log capture, exit propagation and error retention."""
from pathlib import Path
import subprocess
import sys
import tempfile

capture = Path(__file__).with_name("log_capture.py").resolve()
with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    logs = root / "logs"
    base = [
        sys.executable, str(capture),
        "--budget-file", "logs/.budget",
        "--total-limit", "4096",
    ]
    success = subprocess.run(
        base + ["--log", "logs/large.log", "--max-bytes", "1024", "--",
                sys.executable, "-c", "import sys; sys.stdout.write('X' * 8192)"],
        cwd=root, check=False,
    )
    if success.returncode != 0:
        raise SystemExit("successful child command returned nonzero")
    large = logs / "large.log"
    meta = (logs / "large.log.meta").read_text()
    if large.stat().st_size != 1024 or "truncated=yes" not in meta or "bytes_seen=8192" not in meta:
        raise SystemExit("per-file cap or truncation metadata test failed")

    failure = subprocess.run(
        base + ["--log", "logs/fail.log", "--max-bytes", "1024", "--",
                sys.executable, "-c", "print('intentional diagnostic'); raise SystemExit(7)"],
        cwd=root, check=False,
    )
    if failure.returncode != 7:
        raise SystemExit(f"child exit code was not propagated: {failure.returncode}")
    errors = logs / "errors.log"
    if not errors.is_file() or "intentional diagnostic" not in errors.read_text(errors="replace"):
        raise SystemExit("failure context was not retained")
    used = int((logs / ".budget").read_text())
    if used > 4096:
        raise SystemExit(f"shared log budget exceeded: {used}")
print("log_capture regression tests passed")
