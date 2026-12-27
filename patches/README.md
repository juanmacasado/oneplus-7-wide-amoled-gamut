# Patch tooling of the LiveDisplay service

Licensed under the [Apache License 2.0](../LICENSES/Apache-2.0.txt), like the service itself. See the [licensing map](../LICENSING.md).

These files reproduce the currently bundled five-mode HAL from the exact tested Infinity-X reference binary. They are retained for auditability and reproducibility of the distributed object.

The portable installer itself does not patch arbitrary ROM binaries. It checks the ROM's semantic/ABI contract and overlays the integrity-checked replacement only when compatible.

Logical source modification:

```cpp
{4, {"Wide AMOLED Gamut", 2, 3}},
```
