#!/usr/bin/env python3
"""Fail closed unless the intended package and thermal edits are present."""
from pathlib import Path
import sys

cfg = Path(".config").read_text().splitlines()
required = {
    "CONFIG_TARGET_DEVICE_mediatek_filogic_DEVICE_cmcc_rax3000m=y",
    "CONFIG_PACKAGE_dnsmasq-full=y",
    "CONFIG_PACKAGE_wpad-mbedtls=y",
}
for item in required:
    if item not in cfg:
        raise SystemExit(f"missing config symbol: {item}")
for item in ("CONFIG_PACKAGE_dnsmasq=y", "CONFIG_PACKAGE_wpad-basic-mbedtls=y"):
    if item in cfg:
        raise SystemExit(f"forbidden config symbol: {item}")
patch = Path("target/linux/mediatek/patches-6.12/117-complete-mt7981b-dtsi.patch").read_text()
for forbidden in ("cpu_trip_crit: crit", "cpu_trip_hot: hot", "temperature = <125000>;", "temperature = <120000>;"):
    if forbidden in patch:
        raise SystemExit(f"thermal trip remains: {forbidden}")
for required_text in ("temperature = <60000>;", "temperature = <85000>;", "temperature = <115000>;"):
    if required_text not in patch:
        raise SystemExit(f"required thermal trip missing: {required_text}")
print("Configuration and thermal patch checks passed.")
