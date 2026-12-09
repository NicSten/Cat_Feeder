# Feeder firmware (MVP)

PlatformIO / Arduino for the ESP32 DevKitC. Pin map in `include/config.h` matches drawing CF-E-001.

```
cp include/secrets.h.example include/secrets.h   # Wi-Fi credentials (git-ignored)
pio run -e esp32dev -t upload && pio device monitor
pio test -e native                                # host unit tests (RFID parser, lid rule, schedule)
```

Type `help` in the monitor for the console. With Wi-Fi set up, the web page is at http://catfeeder.local. Full bring-up and calibration steps are in
[`docs/electronics-build-manual.md`](../../docs/electronics-build-manual.md).
