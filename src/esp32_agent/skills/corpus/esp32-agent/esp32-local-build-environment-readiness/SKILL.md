---
name: esp32-local-build-environment-readiness
description: Use when preparing to build an ESP32 project, before blaming a compile error on code, or after switching machines, ESP-IDF/PlatformIO versions, targets, or build caches. Checks tool presence and versions, IDF/PIO environment isolation, sdkconfig and build-cache target agreement, disk space, path hazards, and Docker fallback readiness.
license: MIT
version: "1.0.0"
---

# ESP32 Local Build Environment Readiness

## Purpose and decision boundary

This is a **pre-build** readiness audit. It answers: can this machine build this
project for this target, reproducibly, before the first compiler error is blamed on
source code. It does not replace `esp32-build-fix` for diagnosing an actual build
failure, and it does not prove the firmware runs on hardware.

Use it when:

- building a project for the first time on this machine;
- a project builds on one machine but not another;
- after changing ESP-IDF, PlatformIO, Python, CMake or Ninja;
- after changing the target (for example ESP32-S3 to ESP32-C6);
- `build/` or `sdkconfig` may come from another target;
- deciding between local ESP-IDF and the Docker fallback.

## Required inputs

- Project path and expected target (for example `esp32s3`).
- Which framework: ESP-IDF or Arduino/PlatformIO.
- Whether ESP-IDF is installed locally (`idf.py`, `IDF_PATH`).
- Python version used by the build.
- CMake and Ninja availability.
- Existing `sdkconfig` / `sdkconfig.defaults` and `build/CMakeCache.txt`.
- Free disk space on the project drive.
- Whether Docker is available and which image is intended.

Mark anything not observed as **unknown**.

## Checks

### 1. Tool presence and versions

```powershell
esp32-agent tools
idf.py --version
python --version
cmake --version
ninja --version
docker --version
```

Record the exact versions. Multiple ESP-IDF installations on `PATH` are a common
cause of "it builds on the other machine".

### 2. ESP-IDF environment

```powershell
$env:IDF_PATH
idf.py --version
```

`idf.py` on `PATH` without a matching `IDF_PATH`, or a stale `export.ps1` from
another shell, is a warning sign. Prefer a fresh shell with one IDF version.

### 2b. ESP-IDF toolchain and targets

```powershell
idf.py --list-targets
where.exe xtensa-esp32s3-elf-gcc
where.exe xtensa-esp32-elf-gcc
where.exe riscv32-esp-elf-gcc
xtensa-esp32s3-elf-gcc --version
```

- ESP32 / S2 / S3 use `xtensa-*` compilers; C3/C6/C2/C5/H2/P4 use
  `riscv32-esp-elf-gcc`.
- `idf.py --list-targets` must contain the expected target.
- A missing compiler usually means the `export` script was not loaded, or the
  installed IDF version is too old for that target.

### 2c. PlatformIO

```powershell
pio --version
pio platform list
pio pkg list
```

- `espressif32` must appear in `pio platform list`.
- If the project uses `framework = arduino`, PlatformIO must have the `espressif32`
  platform and its Arduino core packages.
- If `framework = espidf`, either PlatformIO's ESP-IDF builder or local ESP-IDF is
  required; do not mix both in one build.

### 2d. Arduino CLI

```powershell
arduino-cli version
arduino-cli core list
```

- `esp32:esp32` must appear in `core list` for Arduino CLI builds.
- Installing the core:

  ```powershell
  arduino-cli core install esp32:esp32
  ```

- If the project is built with PlatformIO, `arduino-cli` is optional.

### 3. Target agreement

```powershell
Select-String -Path sdkconfig,sdkconfig.defaults -Pattern 'CONFIG_IDF_TARGET'
Select-String -Path build\CMakeCache.txt -Pattern '^IDF_TARGET:'
```

`sdkconfig` target, expected target and `build/CMakeCache.txt` target must agree.
A cache from another target produces confusing missing-symbol or Kconfig errors.

### 4. Cache and configuration freshness

- If `build/CMakeCache.txt` exists from another target, remove `build/` or run
  `idf.py fullclean` before the first build.
- If `sdkconfig` was copied from another board, prefer `sdkconfig.defaults` plus a
  fresh target selection.
- Do not delete `sdkconfig` blindly: back it up and capture local menuconfig changes.

### 5. Host conditions

- At least a few GB free on the project drive (full builds are large).
- Avoid spaces, non-ASCII characters and very long paths in the project path.
- Ensure the current user can write `build/` and the project directory.
- Windows: run PowerShell with the same user/environment that will build.

### 6. Docker fallback

```powershell
esp32-agent build <project> --framework espidf --docker
```

- `--docker` is ESP-IDF only.
- Docker is a compile fallback; flashing still uses the host serial port.
- Confirm the image tag matches the project's IDF expectations.
- If Docker is absent, the build reports `docker not found` and suggests local IDF.

## Procedure

1. Run `esp32-agent doctor --build --project <path> --target <target>`.
2. Fix every `error`; review each `warning` before building.
3. Confirm target agreement between expected target, `sdkconfig` and cache.
4. Build locally; use `--docker` only when local ESP-IDF is unavailable or a
   reproducible image is required.
5. If the build fails, switch to `esp32-build-fix` with the captured log.

## Failure analysis

| Symptom | Likely environment cause | Check |
|---------|--------------------------|-------|
| Missing SoC symbols | stale `sdkconfig`/cache from another target | target + cache agreement |
| `idf.py` works but build cannot find toolchain | wrong `IDF_PATH` / export script / missing compiler | `IDF_PATH`, `idf.py --list-targets`, `xtensa/riscv gcc` |
| `espressif32 platform not installed` | PlatformIO platform missing | `pio platform list`, `pio pkg install --platform espressif32` |
| `esp32 core not installed` | Arduino CLI core missing | `arduino-cli core list`, `arduino-cli core install esp32:esp32` |
| Works on CI, fails locally | different IDF/Python/CMake/Ninja versions | `esp32-agent tools`, versions |
| Works in one shell, not another | multiple IDF/PIO environments on `PATH` | `where idf.py`, `where pio` |
| No space left / truncated artifacts | disk full | free space |
| Weird path errors | spaces, non-ASCII, long path | project path |
| Docker build cannot start | Docker missing or daemon stopped | `docker --version`, `docker info` |

## Verification plan

- `esp32-agent doctor --build` returns no `error`.
- Expected target, `sdkconfig` and `build/CMakeCache.txt` agree.
- A clean build succeeds (or the Docker build succeeds).
- The build log's IDF version matches the version recorded in the checks.

## Review checklist

- [ ] Project path and expected target recorded.
- [ ] IDF/PIO/Python/CMake/Ninja/Docker versions recorded.
- [ ] `IDF_PATH` matches the `idf.py` on `PATH`.
- [ ] `CONFIG_IDF_TARGET`, expected target and cache target agree.
- [ ] Stale `build/` or `sdkconfig` handled deliberately.
- [ ] Disk space and path hazards checked.
- [ ] Docker fallback tested only when intended.
- [ ] No `erase-flash`/eFuse changes used as an environment shortcut.

## References

- [Checklist](reference/checklist.md)
- Related skills: `esp32-build-fix`, `esp32-build-and-sdkconfig`,
  `esp32-esp-idf-version-pinning`, `esp32-platformio-environment-isolation`,
  `esp32-toolchain-cache-integrity`, `esp32-reproducible-firmware-build`.
- ESP-IDF build system: https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/api-guides/build-system.html
