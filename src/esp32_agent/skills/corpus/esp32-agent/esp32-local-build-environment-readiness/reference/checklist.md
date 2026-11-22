# Local build readiness checklist

## Toolchain

- [ ] `idf.py --version` (if ESP-IDF)
- [ ] `IDF_PATH` matches the `idf.py` on `PATH`
- [ ] `python --version`
- [ ] `idf.py --list-targets` contains the expected target
- [ ] `xtensa-esp32s3-elf-gcc --version` (or `riscv32-esp-elf-gcc`)
- [ ] `cmake --version`
- [ ] `ninja --version`
- [ ] `pio --version` (if Arduino)
- [ ] `pio platform list` contains `espressif32`
- [ ] `arduino-cli core list` contains `esp32:esp32` (if Arduino CLI)
- [ ] `docker --version` (if using `--docker`)
- [ ] `esptool version` (for flash/probe)

## Target

- [ ] Expected target recorded (e.g. `esp32s3`)
- [ ] `sdkconfig`: `CONFIG_IDF_TARGET`
- [ ] `sdkconfig.defaults`: `CONFIG_IDF_TARGET`
- [ ] `build/CMakeCache.txt`: `IDF_TARGET:`
- [ ] No stale cache from another target

## Host

- [ ] Free disk space (several GB)
- [ ] Project path has no spaces / non-ASCII / very long segments
- [ ] User can write `build/` and the project directory
- [ ] Windows PowerShell environment is the one that will build

## Fallback

- [ ] Local ESP-IDF works, or
- [ ] `esp32-agent build <project> --framework espidf --docker` works
- [ ] Docker image tag matches project IDF expectations
- [ ] Flashing will use the host serial port, not Docker

## Result

| Status | Meaning |
|--------|---------|
| PASS | no errors, warnings reviewed |
| WARN | build may work; record the risk |
| FAIL | fix before building |
