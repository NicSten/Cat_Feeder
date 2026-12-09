# Software and electronics work

## Ownership

Phases 1–4 (the MVP) are open; 5 and 6 are locked. [FEATURE_PHASES.md](FEATURE_PHASES.md) is the canonical
feature boundary; [MVP_VALIDATION.md](MVP_VALIDATION.md) controls the small
validation sequence. The implementation sequence below describes MVP work,
not permission to start competitor or owner-wishlist features.

Work here covers ESP32 firmware, electronics and wiring integration, cloud
services, push notifications, and the companion app. Claude continues product
and enclosure design. Mechanical changes, CAD, appearance, and print geometry
are outside this workstream. Document physical interface requirements for
Claude instead of changing CAD here.

## Current implementation

- ESP32 firmware: rotor homing and dispensing, RFID allow-list, lid control,
  local NTP schedule, button, status LED, and serial calibration console.
- Electronics: wiring and placement drawings plus the build manual.
- Host RFID parser tests and control/settings regression tests. Feed requests
  are bounded, numeric console input is validated, persisted schedule and
  calibration values are range-checked, and pending feeds are cleared on faults.
- Local browser app and Node.js/SQLite backend in `software/`: authenticated
  device provisioning, bounded/idempotent remote feed commands, status/history,
  reconciliation of unknown outcomes, opt-in web push with durable retries,
  and a simulator that exercises the real HTTP API. These do not yet connect
  the ESP32 to the cloud. See `software/README.md` and `software/PROTOCOL.md`.
- A schedule gate and persistent meal-minute claim prevent replays after clock
  rollback or reboot; RFID field widths are validated before allow-list key
  packing. Rotor pauses release coils to reduce servo/motor current overlap;
  real driver logic is tested with simulated GPIO/time.

Firmware remains unverified on physical hardware. Cloud-environment PlatformIO
tests and builds are blocked by registry network access; the plain C++ control/settings
tests can run independently with `bash firmware/feeder/tests/host/run.sh` from
the repository root.

## Implementation sequence

1. Harden and test the firmware foundation: persistence, bounded feeding requests,
   input validation, clock changes, and motor/lid behavior under faults.
2. Define versioned device status, event and command contracts. Distinguish
   requested, accepted, completed and failed feeding; a queued command is not
   evidence that food was dispensed. Give commands unique IDs so reconnects and
   retries cannot cause duplicate feeding.
3. Add authenticated device pairing and connectivity. Keep the local button and
   schedule usable when the Internet is down; do not replay stale remote feed
   commands after reconnection.
4. Build the app for the agreed platforms: feeder status, feeding history,
   portions, schedule, allowed cats, and fault recovery guidance.
5. Add cloud event storage and opt-in push notifications for completed feeds,
   device faults, and offline status. Show notification permission and delivery
   failures honestly. Only announce low food if a real sensor provides it.
6. Validate disconnects, retries, clock changes, authorization, notification
   delivery on real phones, and physical feeder operation before release.

The initial app is a responsive browser app; native mobile targets and cloud
provider remain undecided. Local implementation and tests need no paid service.
Real push delivery requires deployment to HTTPS, VAPID configuration and phone
permission/testing. Device pairing is currently development provisioning, not
consumer enrollment. Schedule/tag editing now works through the app/API/simulator
with separate desired and acknowledged revisions; physical ESP32 sync remains
to be implemented and tested.

## Electronics coordination

Use `docs/electronics-build-manual.md` and CF-E-001 as the current pin/wiring
contract. Coordinate changes to sensor power, logic voltage, current budget,
and GPIO assignments with firmware and diagrams together. Share button/LED,
antenna, connector and board mounting requirements with Claude. Hardware
measurements and bench calibration remain required.
