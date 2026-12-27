# Kernel support

A color profile of the OnePlus 7 (`guacamoleb`) has two halves:

| Half | Who applies it |
| --- | --- |
| Panel mode (QDCM) | The display composer, in userspace |
| Color seed | The panel driver, in the kernel |

The seed selects a color matrix inside the panel. The LiveDisplay service asks the kernel for it. If the kernel refuses, the panel keeps the matrix it already had.

## What the kernel has to provide

- `/dev/oplus_display`: the LiveDisplay service sends the seed through it.
- `/sys/kernel/oplus_display/seed`: the module reads the active seed here, to check the profile.
- Seeds 0, 1 and 3 for the panel of the phone, a Samsung S6E3FC2X01:

| Seed | Matrix | Profiles |
| ---: | --- | --- |
| 0 | Factory calibration | Vivid, Brilliant |
| 1 | Factory calibration, the same as 0 | Natural, Cinematic |
| 3 | None, the native gamut of the panel | Wide AMOLED Gamut |

## Kernels

**The kernel of the ROM (Linux 4.14)** has all of it.

**Linux 7.3.** The [Neptune](https://github.com/0wnerDied/Neptune_kernel_sm8150_oneplus) port and its [QuinceROMs](https://github.com/QuinceROMs/Neptune_kernel_sm8150_oneplus) branch have the interface. When this was written, on 27 December 2026, they did not have the matrices of this panel, so the seed was refused.

[Neptune kernel for the OnePlus 7, on Infinity-X](https://github.com/juanmacasado/Neptune_kernel_sm8150_oneplus) adds them, in the commit "drm/panel: samsung-oneplus-dsc: add the color seeds of the OnePlus 7". That kernel also applies the seed again each time the panel turns on. The combination with this module is in daily use on Infinity-X 4.3.

## Can the kernel replace the module?

No. The kernel only applies the seed. The entry in the menu and the panel mode belong to the LiveDisplay service. To have the profile without the module, the ROM has to include [the source patch](INTEGRATION.md).

## Checking it

With the profile selected, the **Action** button of the module should show:

```text
Seed: 3 (expected 3)
Panel QDCM: advance_native (expected advance_native)
```

If the panel mode is right but the seed is not, the kernel has probably refused it.
