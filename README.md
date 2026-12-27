# OnePlus 7 Wide AMOLED Gamut

[![CI](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/actions/workflows/ci.yml/badge.svg)](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/juanmacasado/oneplus-7-wide-amoled-gamut)](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/releases/latest)
[![License: GPL-3.0-or-later and Apache-2.0](https://img.shields.io/badge/license-GPL--3.0--or--later%20%2B%20Apache--2.0-blue.svg)](LICENSING.md)

KernelSU / Magisk module that adds **Wide AMOLED Gamut**, the native color range of the panel, to the color profiles of LineageOS-based ROMs on the **OnePlus 7 (`guacamoleb`)**.

The profile appears in the ROM's own settings, next to Vivid, Natural, Cinematic and Brilliant, which stay as they are. There is no app to install.

> [!WARNING]
> The module replaces a vendor service while it is enabled. The installer refuses anything it does not recognize, but a problem at boot is still possible. Read [Recovery](docs/RECOVERY.md) before you install it, and use it at your own risk.

## Which version to use

Only the OnePlus 7 is supported. The OnePlus 7 Pro, the 7T and other phones are rejected.

| Your ROM | Version | State |
| --- | --- | --- |
| Infinity-X 4.1, build of 2 November 2026 (Android 17) | [v1.2.0](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/releases/tag/v1.2.0) | Tested on the phone |
| Android 16 ROM based on LineageOS | [v1.2.0](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/releases/tag/v1.2.0) | Accepted if the display service matches |
| Any other build based on LineageOS, with Android 17 | [v1.3.0-rc2](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/releases/tag/v1.3.0-rc2) (prerelease) | Accepted if the display service matches. Reports are welcome |

On Android 17, v1.2.0 only accepts that one build. v1.3.0-rc2 looks at the display service itself instead of the name of the ROM, and warns if nobody has tested yours. Its checks have been run on Infinity-X 4.3; a clean installation of it has not been tested yet.

The module also keeps working through ROM updates: a copy installed on Infinity-X 4.1 is in daily use on Infinity-X 4.3. See [Compatibility](docs/PORTABLE-COMPATIBILITY.md) for the exact checks and the evidence.

### Kernel

| Kernel | Works |
| --- | --- |
| The one that comes with the ROM (Linux 4.14) | Yes |
| [Neptune kernel for the OnePlus 7, on Infinity-X](https://github.com/juanmacasado/Neptune_kernel_sm8150_oneplus) (Linux 7.3) | Yes, it has the color matrices of this panel |
| Other Linux 7.3 kernels | Only if they accept the color seeds of the OnePlus 7 panel. Without them, the profiles look the same |

[Kernel support](docs/KERNEL.md) explains what the kernel has to provide.

## Profiles

| ID | Profile | Panel mode (QDCM) | Color seed |
| ---: | --- | --- | ---: |
| 0 | Vivid | `zhal_native` | 0 |
| 1 | Natural | `SRGB` | 1 |
| 2 | Cinematic | `zhal_native` | 1 |
| 3 | Brilliant | `advance_p3` | 0 |
| **4** | **Wide AMOLED Gamut** | **`advance_native`** | **3** |

`advance_native` is already in the firmware of the phone, but the ROM does not offer it. It shows colors with the full range of the panel, so they look more saturated than intended. For accurate colors, use Natural. The result has not been measured with a colorimeter.

## Installation

1. Download the ZIP from [Releases](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/releases) and check it against its `.sha256` file.
2. Install it from the manager of KernelSU or Magisk, with Android running. KernelSU also needs a metamodule that can mount files.
3. Read the result. The installer saves a backup in `/data/adb/oneplus7-gamut-backups/`: copy it to a computer.
4. Reboot, and choose the profile in **Settings → Display → LiveDisplay → Color profile**.

The **Action** button of the module shows the active profile, the panel mode and the seed. It does not change anything.

## Updates

Since v1.3.0-rc2, the manager of KernelSU or Magisk offers new versions of the module by itself. It reads [`update.json`](update.json) from this repository. Nothing is installed until you accept it, and the installer runs the same checks as the first time. Earlier versions have to be updated by hand once.

A ROM update does not remove the module.

## Disabling and uninstalling

The original service does not know profile 4, so another profile has to be selected before it comes back. This command selects Natural and disables the module for the next boot:

```sh
su -c 'sh /data/adb/modules/oneplus7_extended_display_modes/disable.sh'
```

Uninstalling from the manager also goes back to Natural. If the phone does not boot, follow [Recovery](docs/RECOVERY.md).

## How it works

```mermaid
flowchart LR
    A["ROM settings"] --> B["LiveDisplay service<br/>(replaced by this module)"]
    B -->|"panel mode"| C["Display composer (QDCM)"]
    B -->|"color seed"| D["Kernel, panel driver"]
    C --> E["AMOLED panel"]
    D --> E
```

- The module mounts a copy of the ROM's LiveDisplay service that has one more entry in its list of profiles. The vendor partition is never written.
- A script checks the profile after boot and restores its seed if something else changes it. It stops after repeated failures, and writes nothing while the saved profile is unknown.
- It does not change the SELinux policy, SurfaceFlinger or any app.

The service is a patched binary, not a new build. [Source and provenance](SOURCE.md) says where it comes from and how to reproduce it. A ROM does not need any of this: it can add the profile with [one line of source code](docs/INTEGRATION.md).

## Building

It needs Python 3 and nothing else. The ZIP is reproducible, byte by byte.

```sh
bash scripts/build-module.sh              # out/*.zip and its .sha256
python3 -m unittest discover -s tests -v  # host tests
```

## Documentation

| Document | Contents |
| --- | --- |
| [Compatibility](docs/PORTABLE-COMPATIBILITY.md) | What the installer checks, and on which ROMs it has been tested |
| [Kernel support](docs/KERNEL.md) | What the kernel provides, and the Linux 7.3 kernel for this phone |
| [Recovery](docs/RECOVERY.md) | Backups, safe disabling and what to do if the phone does not boot |
| [ROM integration](docs/INTEGRATION.md) | The source patch for ROM maintainers |
| [Android 17 validation](docs/ANDROID17-VALIDATION.md) | Test record of v1.2.0 |
| [Source and provenance](SOURCE.md) | Origin of the binary and how to reproduce it |
| [Changelog](CHANGELOG.md) | Changes in each version |

To report a result or send a change, see [Contributing](CONTRIBUTING.md).

## Related project

- [Neptune kernel for the OnePlus 7, on Infinity-X](https://github.com/juanmacasado/Neptune_kernel_sm8150_oneplus): Linux 7.3 for this phone, with the panel colors that this module needs.

## Credits

- [The LineageOS Project](https://github.com/LineageOS/android_hardware_oplus): the LiveDisplay service that this module modifies.
- [Project Infinity-X](https://github.com/ProjectInfinity-X): the build from which the binary was taken.

This is an independent project, not affiliated with or endorsed by OnePlus, LineageOS, Infinity-X or any other ROM. Product names belong to their owners and are used only to describe compatibility.

## License

Copyright (C) 2026 juanmacasado. Licensed under the [GNU General Public License v3.0 or later](LICENSE), except the LiveDisplay service and everything in `patches/`, which keep the [Apache License 2.0](LICENSES/Apache-2.0.txt) of LineageOS. See the [licensing map](LICENSING.md) and the [NOTICE](NOTICE).
