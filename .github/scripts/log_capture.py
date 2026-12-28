#!/usr/bin/env python3
"""Run a command while bounding both its log file and the shared log budget."""
import argparse
import os
import subprocess
import sys
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--max-bytes", type=int, required=True)
    ap.add_argument("--budget-file", required=True)
    ap.add_argument("--total-limit", type=int, required=True)
    ap.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.command[1:] if a.command and a.command[0] == "--" else a.command
    if not cmd or a.max_bytes < 1024 or a.total_limit < 1024:
        ap.error("command required; byte limits must be at least 1024")
    log = Path(a.log)
    log.parent.mkdir(parents=True, exist_ok=True)
    budget = Path(a.budget_file)
    budget.parent.mkdir(parents=True, exist_ok=True)
    used = int(budget.read_text().strip()) if budget.exists() else 0
    file_cap = a.max_bytes
    global_left = max(0, a.total_limit - used)
    allowance = min(file_cap, global_left)
    written = 0
    total = 0
    tail = bytearray()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
    try:
        with log.open("wb") as out:
            while True:
                chunk = proc.stdout.read(65536)
                if not chunk:
                    break
                total += len(chunk)
                tail.extend(chunk)
                if len(tail) > 16384:
                    del tail[:-16384]
                take = min(len(chunk), max(0, allowance - written))
                if take:
                    out.write(chunk[:take])
                    written += take
            rc = proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        raise
    budget.write_text(str(used + written) + "\n")
    truncated = total > written
    meta = log.with_suffix(log.suffix + ".meta")
    meta.write_text(
        f"exit_code={rc}\nbytes_seen={total}\nbytes_saved={written}\n"
        f"truncated={'yes' if truncated else 'no'}\n"
        f"file_limit={file_cap}\ntotal_limit={a.total_limit}\n"
    )
    if rc != 0:
        err = Path("logs/errors.log")
        err.parent.mkdir(parents=True, exist_ok=True)
        remaining = max(0, min(256 * 1024, a.total_limit - used - written))
        with err.open("ab") as f:
            marker = f"\n===== FAILED: {' '.join(cmd)} (exit {rc}) =====\n".encode()
            f.write(marker[:remaining])
            remaining -= min(len(marker), remaining)
            if remaining:
                f.write(bytes(tail[-remaining:]))
        budget.write_text(str(used + written + min(256 * 1024, max(0, a.total_limit-used-written))) + "\n")
    print(f"{log}: exit={rc}, saved={written}, seen={total}, truncated={truncated}")
    return rc

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("log capture interrupted", file=sys.stderr)
        raise SystemExit(130)
