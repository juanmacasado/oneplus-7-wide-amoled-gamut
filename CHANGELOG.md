# Changelog

## 1.3.0 — 2026-12-27

* First stable version for any ROM based on LineageOS with Android 16 or 17 whose display service matches. The installer checks the service instead of the name of the ROM, and warns if the ROM has not been tested.
* Tested on Infinity-X 4.3: update over 1.2.0-rc2, installation over the ROM's own service, `disable.sh`, the five profiles and the repair of the active one. Other ROMs still need reports.
* The changes since 1.2.0 are listed below, in rc1 and rc2. From rc2, only the version and the documentation change.


## 1.3.0-rc2 — 2026-12-27

* Adds updates from the manager of KernelSU or Magisk (`updateJson`). Earlier versions have to be updated by hand once.
* The profile monitor no longer stops for good if it reads the saved profile while the display service is rewriting it. It waits, and writes nothing until the profile is known again.
* The monitor also tolerates a restart of the display service, and looks twice before it restores a seed, so that it does not undo a profile change in progress.
* The installer warns when the ROM has not been tested, and records it in `compatibility.info`.
* The version is only written in `module.prop`.
* Adds tests for `service.sh`, `disable.sh`, `uninstall.sh` and `action.sh`. CI runs all of them with BusyBox and mksh too, and pins its actions by commit.
* Rewrites the README and reorganizes the documentation. States which version fits each ROM, and updates the recovery guide.
* Adds `docs/KERNEL.md`: what the kernel has to provide, and the Linux 7.3 kernel for this phone that has the color matrices of its panel.
* Records a device check on Infinity-X 4.3: the module stays active after the ROM update, and the read-only checks of 1.3.0-rc1 pass.
* Uses the standard text of the GPL in `LICENSE`. The license does not change.
* Fixes a host test that waited forever when it was run from a terminal.
* Renames the repository to `oneplus-7-wide-amoled-gamut`, and the ZIP to `OnePlus-7-Wide-AMOLED-Gamut-…`. Old links still work.
* No change to the bundled HAL or to the profiles. Still a prerelease: a clean installation and other ROMs need device reports.


## 1.3.0-rc1 — 2026-11-03

* Replaces the Android 17 Infinity-X build/HAL-hash allowlist with a ROM-independent Oplus runtime contract for SDK 36/37 on the OnePlus 7.
* Adds read-only stable AIDL V1 version/hash, exact companion-interface, real profile-map, framework feature and QDCM panel checks. Unexpected extra interfaces or custom profile maps are rejected.
* Retains payload integrity, backups and vendor-namespace relocation checks; validates the namespace and clears inherited linker path overrides for the check only.
* Reviews matching Android 17 LineageOS/crDroid Oplus and sm8150 device sources, with pinned commits and an honest source/host/device validation matrix.
* Adds strict service-parcel parsing and regression fixtures. No payload, profile mapping, physical partition or SELinux change.
* Prerelease: new detection paths and additional ROMs need device reports. Stable 1.2.0 remains available.


## 1.2.0 — 2026-11-02

* Publishes Android 17 support for the audited Infinity-X 4.1 guacamoleb build, with the same integrity-checked HAL tested in RC2.
* Includes the corrected vendor-namespace dependency check, system/vendor packaging, independent backups, safe disable, bounded monitoring and reproducible ZIP builder.
* RC2 installed successfully through KernelSU Next / Hybrid Mount; the maintainer confirmed the module works. The test scope and remaining limitations are recorded in `docs/ANDROID17-VALIDATION.md`.
* Licenses original module scripts, packaging tools, tests and documentation under GPL-3.0-or-later. The LineageOS-derived HAL and its patch/integration components retain Apache-2.0 and their notices. Existing releases are unchanged.


## 1.2.0-rc2 — 2026-11-02

* Fixes the install-time linker check: `/data/adb/modules_update` maps to the isolated system namespace, which cannot resolve the private vendor AIDL library. Check the integrity-verified payload in a private temporary directory under `/data/local/tests/vendor`, then remove it.
* Retains the dependency gate and all ROM/hash checks. No global linker configuration, library path environment or SELinux policy is changed.
* Prints loader errors before the root manager removes a failed installation.
* The RC1 permanent installation attempt stopped safely before staging a usable module; no reboot occurred. The unchanged HAL passed the earlier live tests.


## 1.2.0-rc1 — 2026-11-02

* Adds narrowly scoped Android 17 support for the audited Infinity-X 4.1 build, with an original HAL hash gate, page-size/architecture checks and dependency diagnostics.
* Keeps the existing payload after a reversible five-profile runtime test; no blind address patch of the Android 17 stock HAL.
* Corrects packaging to `system/vendor`, the exact service-presence check, and device identity matching.
* Adds independent upgrade backups and a safe-disable helper; diagnostics are read only.
* Bounds boot/repair retries and log growth; stops on Binder/verification failures.
* Produces byte-reproducible ZIPs using sorted paths, fixed timestamps/permissions and ZIP_STORED.
* Adds safety regression tests and a detailed validation/recovery record.
* Reboot/mount-manager activation and long-term behavior remain unvalidated; this is a release candidate.


## 1.1.1.1 — 2026-07-15

* Documents the immediate build provenance of the bundled HAL (Infinity-X, 2026-06-15, guacamoleb) alongside the upstream LineageOS Apache-2.0 source in `NOTICE`, `SOURCE.md` and `AUTHORS`.
* Adds SPDX headers to all original scripts and patch tooling.
* Adds a trademark disclaimer and a risk/safety note to the README.
* Adds a "Background" section documenting this as independent research.
* Adds a device compatibility table, `CONTRIBUTING.md` and a compatibility-report issue template to support extending validated coverage across the OnePlus 7 family.
* Adds `SECURITY.md` for reporting bootloops/bricks and safety issues.
* Adds CI (ShellCheck, Python lint, and a build/HAL-integrity check) via GitHub Actions.
* Fixes an unused `MODE_FILE` variable in `module/customize.sh` (ShellCheck SC2034); no behavioural change.

No change to the bundled HAL binary or the fifth display profile's behaviour; this is a documentation, licensing-hygiene and tooling release.

## 1.1.0 — 2026-06-20

* Adds Wide AMOLED Gamut as a fifth native LiveDisplay color profile.
* Preserves the original Vivid, Natural, Cinematic and Brilliant profiles.
* Supports compatible Android 16 ROMs based on the standard Oplus AIDL LiveDisplay stack.
* Adds semantic and ABI compatibility checks for the OnePlus 7.
* Verifies the integrity of the bundled five-mode HAL.
* Persists and reapplies the selected profile after boot.
* Verifies both the active QDCM profile and Oplus seed.
* Provides a safe uninstall path that restores a stock-compatible profile.
* Includes a source-level integration patch for ROM maintainers.
* Does not require or install a companion APK.

