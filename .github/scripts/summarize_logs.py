#!/usr/bin/env python3
"""Create a compact build summary from bounded log metadata."""
from pathlib import Path
import sys
import os

root = Path("logs")
out = root / "09-summary.log"
rows = ["RAX3000M OpenWrt 25.12.7 build summary", "=" * 44]
failed = []
for meta in sorted(root.glob("*.log.meta")):
    data = {}
    for line in meta.read_text(errors="replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            data[k] = v
    name = meta.name.removesuffix(".meta")
    rows.append(f"{name}: exit={data.get('exit_code','?')}, saved={data.get('bytes_saved','?')}, seen={data.get('bytes_seen','?')}, truncated={data.get('truncated','?')}")
    if data.get("exit_code") != "0":
        failed.append(name)
status = os.environ.get("BUILD_STATUS", "unknown").upper()
rows += ["", "Failed stages: " + (", ".join(failed) if failed else "none"),
         "GitHub job status: " + status,
         "Result: " + ("FAILURE" if failed or status == "FAILURE" else ("SUCCESS" if status == "SUCCESS" else "CHECK WORKFLOW VALIDATION"))]
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(rows) + "\n")
print(out.read_text(), end="")
sys.exit(1 if failed else 0)
