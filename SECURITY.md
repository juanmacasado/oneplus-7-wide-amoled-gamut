# Security policy

The module replaces a vendor service of the OnePlus 7 (`guacamoleb`) while it is enabled. Its main risks are a phone that does not boot, or an installer that accepts a ROM it should reject.

## Supported versions

The latest stable release and the latest prerelease.

## Boot problems and wrong compatibility checks

Please open a public issue, so that other users of the same ROM can see it. Include, if you can still read them:

- `/data/adb/modules/oneplus7_extended_display_modes/compatibility.info`
- `/data/adb/modules/oneplus7_extended_display_modes/display-modes.log`
- The ROM build (`ro.build.display.id`)
- How you recovered the phone

[Recovery](docs/RECOVERY.md) explains how to disable the module.

## Vulnerabilities

If you find a way to use the module to gain privileges or to weaken SELinux, do not publish the details. Open an issue that only asks for a private contact.

## Out of scope

Other devices, and ROMs that the installer rejects.
