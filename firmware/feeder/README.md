# Feeder firmware (MVP)

PlatformIO / Arduino for the ESP32 DevKitC. Pin map in `include/config.h` matches drawing CF-E-001.

```
cp include/secrets.h.example include/secrets.h   # Wi-Fi credentials (git-ignored)
pio run -e esp32dev -t upload && pio device monitor
pio test -e native                                # RFID parser unit tests on the host
```

Type `help` in the monitor for the console. Full bring-up and calibration steps are in
[`docs/electronics-build-manual.md`](../../docs/electronics-build-manual.md).
