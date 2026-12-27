# sunnypilot 1.0 on comma three (`tici`)

This branch ports sunnypilot 1.0 (`v2026.003.000`, based on openpilot 1.0) to comma three hardware for a 2020 Toyota Corolla (classic CAN, TSS2). comma 3X (`tizi`) and comma four (`mici`) keep their existing AGNOS images and SPI panda path.

## AGNOS 20.8 on comma 3

Stock AGNOS 20.8 has no `tici` device tree and does not bring the comma 3 USB hub out of reset. This tree does **not** rebuild AGNOS. It references the prebuilt FrogPilot AGNOS 20.8 C3 images:

- Builder: https://github.com/FrogAi/agnos-builder/tree/agnos-20.8-c3
- Kernel: https://github.com/FrogAi/agnos-kernel-sdm845/commit/2118c7f84fa038f843f1d06324f365740f5f8db2
- Images: https://github.com/FrogAi/FrogPilot-Resources/releases/tag/AGNOS-20.8-C3

Those boot and system images can be referenced directly. A combined sunnypilot+C3 AGNOS rebuild is not required for this port. The published system image `/VERSION` is `20.8`. The images were downloaded and hashed in this VM:

| Image | Uncompressed SHA-256 | Size |
| --- | --- | --- |
| boot | `1d61940b401b08162c4eb529aa3d97847952ad4433f4f8daba49c4ff0c578f62` | 45062144 |
| system | `80a2de40cc825c49c010b215b0968caba983b19bd0fab80631072a08a2f855da` | 2147483648 |

The C3 system image is a raw ext4 filesystem, not an Android sparse image, so the C3 manifest sets `"sparse": false`.

### Manifest handling

| Device | Manifest | `/VERSION` expected |
| --- | --- | --- |
| comma 3 (`tici`) | `openpilot/system/hardware/tici/agnos.json` | `20.8` |
| comma 3X / 4 | `openpilot/common/hardware/comma/agnos.json` | `20.8-sunnypilot.1` |

comma 3 keeps the last comma-signed C3 bootloaders (`xbl`, `xbl_config`, `abl`, `aop`, `devcfg`) and only replaces `boot` and `system` with the FrogPilot C3 20.8 images.

`launch_env.sh` sets `AGNOS_VERSION=20.8` on `tici`. `launch_chffrplus.sh`, `updated.py`, `tools/op.sh`, and `agnos.py` select the C3 manifest on `tici`. `agnos.py` refuses to flash the 3X/4 manifest on a comma 3, and refuses to flash the C3 manifest on a 3X/4. The 3X/4 `agnos.json` is unchanged.

`system/hardware/tici/agnos.json` remains a compatibility symlink to the 3X/4 manifest. comma 3 must use `openpilot/system/hardware/tici/agnos.json`.

## Internal panda

comma 3 uses the internal `dos` panda (STM32F4) over USB. This port restores:

- STM32F4 / `dos` firmware build (`panda.bin.signed` and `bootstub.panda.bin`)
- USB transport in `pandad`, with SPI kept for 3X/4
- DOS in the supported panda type list
- existing safety hooks, heartbeat, SILENT fallback, and MPU safety region on F4

Toyota safety code in opendbc is unchanged. STM32F4 does not run the STM32H7 RAM/flash self-test suite; TX/RX safety hooks, heartbeat, and SILENT fallback still apply.

The F4/USB panda sources are vendored in `panda/` on this branch. The previous `sunnyhaibin/panda` submodule could not be updated from this repository, so the restored dos firmware lives in-tree and is built with the rest of sunnypilot.

## Build and test results (this VM)

- `panda.bin.signed`, `bootstub.panda.bin`, `panda_h7.bin.signed`, and `bootstub.panda_h7.bin` built with `arm-none-eabi-gcc`
- `uv run scons -j4` completed for the default PC userspace targets, including `pandad`
- `openpilot/selfdrive/pandad/tests/test_pandad_canprotocol` passed
- `panda/tests/test_build.py` builds both H7 and F4 firmware
- `openpilot/common/hardware/comma/tests/test_agnos_updater.py` and `openpilot/sunnypilot/system/updated/tests/test_sp_branch_migrations.py`: 28 passed
- `opendbc_repo/opendbc/safety/tests/test_toyota.py`: 1227 passed, 544 skipped (`SAFETY_UBSAN_TRAP=1`)
- `opendbc_repo/opendbc/car/toyota/tests/test_toyota.py`: 11 passed

Not tested without physical comma 3 hardware: AGNOS flash, USB hub bring-up, AR0231 camera capture, audio, GPS, and on-car Toyota engagement.

`camerad` is built only for `comma_arm64`, so the AR0231 driver was restored in source and SCons, but not compiled on this x86_64 VM.

## Other comma 3 userspace

- `SP_BRANCH_MIGRATIONS` no longer redirects `tici` + `master` to `master-tici`
- AR0231 camera sensor probe restored in `camerad`
- UI default FPS capped at 20 on `tici` and `tizi`
- C3 USB IRQ affinity restored for the internal and aux panda
- comma 3 panda reset/recover pulse timings restored
- `sensord` still uses LSM6DS3, `ubloxd`/`pigeond` still use `/dev/ttyHS0`, amplifier config is shared with 3X, power monitoring still uses INA231

## Parked-car bench checklist

Do this with the car in Park, parking brake set, and wheels chocked. Do not road test until every item passes.

1. Confirm the device model is `comma tici` and `/VERSION` is `20.8` after the C3 AGNOS update.
2. Confirm `tici` never downloaded or wrote the 3X/4 `boot`/`system` hashes from `openpilot/common/hardware/comma/agnos.json`.
3. Confirm the USB hub enumerates and the internal panda appears (`lsusb` shows `3801:ddcc`).
4. Confirm pandad logs `connected to <serial> over USB` and panda type `dos`.
5. Confirm panda firmware signature matches `panda/board/obj/panda.bin.signed`.
6. Confirm ignition off keeps the panda in `NO_OUTPUT` / silent and the intercept relay closed.
7. Confirm cameras publish AR0231 frames from the road, wide road, and driver cameras.
8. Confirm `sensord`, `ubloxd`/`pigeond`, fan, and power monitoring publish.
9. Confirm UI is capped at 20 FPS and audio alerts play.
10. With the car in Park and ignition on, confirm fingerprinting selects the 2020 Corolla and panda safety mode is Toyota, still with controls not allowed until engagement conditions are met.
11. Confirm engagement is refused with a door open, seatbelt unlatched, or brake pressed, matching stock Toyota safety behavior.
12. Power-cycle and confirm the device returns to the same AGNOS slot and panda firmware.

Road testing is out of scope until this checklist is complete on the physical comma 3.
