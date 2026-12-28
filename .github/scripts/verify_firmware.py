#!/usr/bin/env python3
"""Verify required RAX3000M artifacts, package manifest and ABI marker."""
from pathlib import Path
import hashlib
import os
import re
import subprocess

out = Path("bin/targets/mediatek/filogic")
expected_abi = os.environ["OFFICIAL_ABI"]
manifest = out / "openwrt-25.12.7-mediatek-filogic.manifest"
if not manifest.is_file():
    raise SystemExit(f"missing manifest: {manifest}")
text = manifest.read_text(errors="replace")
for package in ("dnsmasq-full", "wpad-mbedtls"):
    if not re.search(rf"^{re.escape(package)} - ", text, re.M):
        raise SystemExit(f"manifest missing {package}")
for package in ("dnsmasq", "wpad-basic-mbedtls"):
    if re.search(rf"^{re.escape(package)} - ", text, re.M):
        raise SystemExit(f"manifest unexpectedly contains {package}")
required = [
    out / "openwrt-25.12.7-mediatek-filogic-cmcc_rax3000m-initramfs-recovery.itb",
    out / "openwrt-25.12.7-mediatek-filogic-cmcc_rax3000m-squashfs-sysupgrade.itb",
]
for p in required:
    if not p.is_file() or p.stat().st_size == 0:
        raise SystemExit(f"missing or empty image: {p.name}")
gpt = list(out.glob("*cmcc_rax3000m*emmc-gpt.bin"))
if not gpt or not all(p.stat().st_size for p in gpt):
    raise SystemExit("missing or empty eMMC GPT image")
vermagic = list(Path("build_dir").glob("target-*/linux-mediatek_filogic/linux-*/.vermagic"))
if len(vermagic) != 1:
    raise SystemExit(f"expected one kernel .vermagic, found {len(vermagic)}")
actual = vermagic[0].read_text().strip()
kernel_dir = vermagic[0].parent
config_set = kernel_dir / ".config.set"
mkhash = Path("staging_dir/host/bin/mkhash")
if not config_set.is_file() or not mkhash.is_file():
    raise SystemExit("missing kernel .config.set or mkhash; cannot independently recalculate ABI")
symbols = sorted(line for line in config_set.read_text().splitlines() if line.endswith("=y") or line.endswith("=m"))
calculated = subprocess.run([str(mkhash), "md5"], input=("\n".join(symbols) + "\n").encode(),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True).stdout.decode().strip()
if calculated != actual:
    raise SystemExit(f"Kernel ABI calculation mismatch: .vermagic={actual}, calculated={calculated}")
if actual != expected_abi:
    raise SystemExit(f"Kernel ABI mismatch: expected {expected_abi}, got {actual}")
files = sorted(p for p in out.glob("*cmcc_rax3000m*") if p.is_file())
if not files:
    raise SystemExit("no CMCC RAX3000M output files found")
sums = out / "rax3000m-sha256sums.txt"
with sums.open("w") as f:
    for p in files:
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        f.write(f"{h}  {p.name}\n")
(out / "rax3000m-kernel-abi.txt").write_text(actual + "\n")
for line in sums.read_text().splitlines():
    digest, name = line.split("  ", 1)
    if hashlib.sha256((out / name).read_bytes()).hexdigest() != digest:
        raise SystemExit(f"SHA256 verification failed: {name}")
print(f"Verified {len(files)} device artifacts; Kernel ABI {actual}.")
