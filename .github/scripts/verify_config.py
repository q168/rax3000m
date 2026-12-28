#!/usr/bin/env python3
"""Fail closed unless only the intended package and thermal edits are present."""
from pathlib import Path

cfg_path = Path(".config")
before_path = Path("logs/metadata/config-before.config")
if not before_path.is_file():
    raise SystemExit("missing official post-defconfig baseline")
before = before_path.read_text().splitlines()
after = cfg_path.read_text().splitlines()

def values(lines):
    result = {}
    for line in lines:
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            result[key] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            result[line[2:-11]] = "n"
    return result

old, new = values(before), values(after)
# Direct selections plus the exact dependency closure observed after running
# OpenWrt 25.12.7 make defconfig for these two package substitutions.
# Keep this allowlist explicit: do not blanket-allow all package symbols.
allowed = {
    "CONFIG_PACKAGE_dnsmasq",
    "CONFIG_PACKAGE_dnsmasq-full",
    "CONFIG_PACKAGE_wpad-basic-mbedtls",
    "CONFIG_PACKAGE_wpad-mbedtls",
    "CONFIG_PACKAGE_dnsmasq_full_auth",
    "CONFIG_PACKAGE_dnsmasq_full_broken_rtc",
    "CONFIG_PACKAGE_dnsmasq_full_conntrack",
    "CONFIG_PACKAGE_dnsmasq_full_dhcp",
    "CONFIG_PACKAGE_dnsmasq_full_dhcpv6",
    "CONFIG_PACKAGE_dnsmasq_full_dnssec",
    "CONFIG_PACKAGE_dnsmasq_full_ipset",
    "CONFIG_PACKAGE_dnsmasq_full_nftset",
    "CONFIG_PACKAGE_dnsmasq_full_noid",
    "CONFIG_PACKAGE_dnsmasq_full_tftp",
    "CONFIG_PACKAGE_kmod-nf-conntrack-netlink",
    "CONFIG_PACKAGE_libgmp",
    "CONFIG_PACKAGE_libnetfilter-conntrack",
    "CONFIG_PACKAGE_libnettle",
    "CONFIG_PACKAGE_libnfnetlink",
    "CONFIG_LIBNETTLE_MINI",
}
changed = {key for key in set(old) | set(new) if old.get(key) != new.get(key)}
unexpected = changed - allowed
if unexpected:
    raise SystemExit("unexpected .config changes: " + ", ".join(sorted(unexpected)))

required = {
    "CONFIG_TARGET_DEVICE_mediatek_filogic_DEVICE_cmcc_rax3000m": "y",
    "CONFIG_PACKAGE_dnsmasq-full": "y",
    "CONFIG_PACKAGE_wpad-mbedtls": "y",
}
for key, value in required.items():
    if new.get(key) != value:
        raise SystemExit(f"required config mismatch: {key}={value}, got {new.get(key)}")
# OpenWrt package variants use tristate symbols: "y" is selected for
# inclusion in the firmware image, while "m" is built as a standalone package.
# The default dnsmasq and wpad-basic variants may therefore remain at "m"
# after their replacement variants are selected; reject only image selection.
for key in ("CONFIG_PACKAGE_dnsmasq", "CONFIG_PACKAGE_wpad-basic-mbedtls"):
    if new.get(key, "n") == "y":
        raise SystemExit(f"forbidden package remains selected for the image: {key}")

patch = Path("target/linux/mediatek/patches-6.12/117-complete-mt7981b-dtsi.patch").read_text()
for forbidden in ("cpu_trip_crit: crit", "cpu_trip_hot: hot",
                  "temperature = <125000>;", "temperature = <120000>;"):
    if forbidden in patch:
        raise SystemExit(f"thermal trip remains: {forbidden}")
for required_text in ("temperature = <60000>;", "temperature = <85000>;",
                       "temperature = <115000>;"):
    if required_text not in patch:
        raise SystemExit(f"required thermal trip missing: {required_text}")
print("Configuration diff and thermal trip checks passed.")
