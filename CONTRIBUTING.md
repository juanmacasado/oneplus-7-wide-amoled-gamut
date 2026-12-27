# Contributing

Only the OnePlus 7 (`guacamoleb`) is supported. Reports from other ROMs on this phone are the most useful contribution.

## Reporting a ROM

Open a [compatibility report](https://github.com/juanmacasado/oneplus-7-wide-amoled-gamut/issues/new/choose), whether it worked or not. Please include:

- ROM name and build (`ro.build.display.id`), and the kernel (`uname -r`).
- Version of the module, and whether it installed. If it did not, the message of the installer.
- Whether the five profiles work, also after a reboot.
- The output of the **Action** button, and `compatibility.info` from the folder of the module.

Remove private data before you post a log. If the installer rejects a ROM, please report it instead of bypassing the check.

## Integrating it in a ROM

A ROM does not need the module. See [ROM integration](docs/INTEGRATION.md).

## Changing the code

Before you open a pull request, run the same checks as CI:

```sh
shellcheck -x module/*.sh scripts/*.sh
ruff check patches/build-five-mode-hal.py scripts/build-module.py tests/
python3 -m unittest discover -s tests -v
bash scripts/build-module.sh
```

CI repeats the tests with BusyBox (`TEST_SHELL='busybox sh'`), which is what the root managers use, and with mksh, the shell of Android.

In the documentation, keep what was tested on a phone apart from what was only reviewed in source code.

## Publishing a version

1. Change `version` and `versionCode` in `module/module.prop`. The tests list the other files that have to match: `update.json`, `CITATION.cff` and `CHANGELOG.md`.
2. Push the tag and create the release with its ZIP **before** pushing `main`. The managers read `update.json` from `main`, so the ZIP has to exist by then.

`update.json` only points to stable versions. For a prerelease, leave it as it is on `main` and publish from a branch.

## License of contributions

Contributions are accepted under the license of the part they change: Apache-2.0 for `patches/`, and GPL-3.0-or-later for everything else. Keep the existing copyright and SPDX notices. See the [licensing map](LICENSING.md).
