# Feeder firmware (MVP)

PlatformIO / Arduino for the ESP32 DevKitC. Pin map in `include/config.h` matches drawing CF-E-001.

```
cp include/secrets.h.example include/secrets.h   # Wi-Fi credentials (git-ignored)
pio run -e esp32dev -t upload && pio device monitor
pio test -e native                                # RFID parser unit tests on the host
```

Type `help` in the monitor for the console. Full bring-up and calibration steps are in
[`docs/electronics-build-manual.md`](../../docs/electronics-build-manual.md).

Control and settings regression tests run without PlatformIO or hardware (requires
Bash and a C++11 compiler):

```sh
bash tests/host/run.sh
```

The driver scenarios compile the real rotor source against simulated GPIO and
time. They verify homing, motor-coil release during servo pauses, resume, stop,
and Hall timeout/watchdog behavior. They do not validate real motor torque,
current, wiring, or mechanical movement.

Missing or malformed schedule storage restores the first-boot schedule; malformed
tag storage restores an empty allow-list (the existing everyone-allowed policy).
An intentionally cleared schedule stays empty. Incomplete reads preserve defaults.
Stored schedule entries and steps-per-portion calibration are range-checked too.

Feed requests accept 1–16 portions and are rejected whole if the pending queue
would exceed 16 portions. An active move can contain another 16 portions; this
limit is not a daily food allowance. Requests during a rotor fault are rejected,
and pending portions are cancelled when a fault occurs so recovery does not
replay them. Queued portions do not mean food has been dispensed.

Numeric console arguments must be complete decimal values: malformed input,
overflow, trailing junk, and out-of-range values are rejected. `jog` is limited
to one revolution in either direction, `servo` to 0–180°, and `spp` to 101–1999
with the rotor and queue idle. Schedule hours are 0–23, minutes 0–59, and portions
1–16. Overlong command lines are discarded entirely. The `hall` monitor runs
for ten seconds without blocking the control loop.

Schedules visit each forward local calendar minute once per boot. Backward clock
corrections and the repeated DST hour do not replay feeds; skipped minutes are
not caught up. Due meal minutes are persisted before queueing, so rebooting does
not replay an already claimed meal. A failed persistence write skips the meal;
power loss, a fault, or a full queue after claiming may also skip it. This favors
avoiding extra portions over retrying an outcome that cannot be measured.
RFID decoding rejects national IDs wider than 38 bits and country fields wider
than 10 bits before allow-list packing.

Automatic lid access reopens for a recently authorized tag even while a foreign
tag is still recent. When the allow-list is cleared, automatic mode opens the
lid rather than retaining the previous foreign-tag closure. Tag grace timings
are host-tested, including readings at timestamp zero and timer rollover; real
reader/lid behavior still needs bench validation.

App, cloud, and electronics integration scope is tracked in
[`docs/SOFTWARE_PLAN.md`](../../docs/SOFTWARE_PLAN.md).

`scan` starts a capture-only RFID setup session (60 seconds to detect, then up
to ten minutes for name confirmation). `scan status` prints the detected chip;
`scan cancel` ends it without enrollment. Old buffered input/partial frames are
discarded when arming. The lid is held open and feed/home/jog actions are blocked
while setup is active; a scheduled meal claimed during setup may be skipped.
The old `learn` command still enrolls immediately and is not the app scan flow.
The HTTPS adapter must connect the app scan session and name confirmation to
this workflow; that physical integration remains unimplemented/unvalidated.
