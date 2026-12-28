# RAX3000M OpenWrt 25.12.7 top-tier build

## Immutable inputs
- OpenWrt source commit: `9b2171e9c4934faed2e074f9075c26686b55b505`
- Official kernel ABI: `d8fec27422a1f85c9ef6749beff86102`
- Official `feeds.buildinfo` and `config.buildinfo` are downloaded and SHA-256 checked before use.
- Device target remains CMCC RAX3000M (mediatek/filogic).

## Intended customizations
- Replace `dnsmasq` with `dnsmasq-full`.
- Replace `wpad-basic-mbedtls` with `wpad-mbedtls`.
- Remove only the 120000 Hot and 125000 Critical CPU thermal trip nodes.
- Preserve the 60000, 85000 and 115000 Active trip nodes.
- No other package or device configuration changes are intended.

## Build and cache policy
- One canonical OpenWrt build invocation; do not split toolchain, kernel and package compilation into separate builds.
- Cache only the source download directory (`dl/`). Do not restore `build_dir/` or `staging_dir/`.
- Parallelism is bounded by both detected CPU cores and a conservative available-memory estimate. Tune only from measured runner data.
- ccache is deliberately not enabled until a measured comparison shows a net benefit.

## Logging
- Stage logs are separate files.
- Each captured command has a per-file byte cap and shares a 120 MiB budget counter.
- The capture process continues draining child output after the saved-log allowance is exhausted, so a full log does not deadlock or terminate compilation.
- Exit codes, bytes observed, bytes saved and truncation state are written to adjacent metadata files.
- Error context is retained in `logs/errors.log` on command failure.
- The budget covers captured command output; small metadata and summary files are additional overhead.

## Validation and release
- Configuration and thermal patch checks fail closed.
- Firmware validation checks required image files, manifest package names, eMMC GPT output, the kernel ABI marker and an independent ABI recalculation from `.config.set`.
- SHA-256 sums are generated for the device images and GPT output.
- Firmware artifact upload occurs only after all validation steps succeed.
- Diagnostic logs are uploaded on both success and failure; artifacts are retained for 30 days.

## Important limits
A green workflow run is the acceptance test; static review is not a substitute for a real build. First-run duration depends on GitHub-hosted runner capacity and OpenWrt build workload. Download caching helps later runs but does not make the first full build inherently faster. ABI matching verifies kernel module compatibility metadata; it does not prove every hardware function or runtime behavior. Test recovery and sysupgrade procedures carefully before installing firmware.
