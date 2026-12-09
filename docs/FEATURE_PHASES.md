# Feature phases

The feeder is built, flashed and released in phases. Each phase adds hardware and
features on top of the one before, so you can bring up and trust one layer before
adding the next. Phases 1–4 together are the MVP. Phases 5 and 6 are locked until
Nic explicitly unlocks each one.

The phases are visible in code:

| Where | What it does |
| --- | --- |
| `firmware/feeder/include/phases.h` | `FEEDER_PHASE` and the `FEATURE_*` flags each phase turns on. `main.cpp` compiles each feature only inside its `#if FEATURE_…` block |
| `firmware/feeder/platformio.ini` | One env per phase: `pio run -e phase1` / `phase2` / `phase3`. `esp32dev` is the newest ready phase |
| `firmware/feeder/tests/host/phases_test.cpp` | Checks every phase (with and without Wi-Fi) enables exactly the features in the table below, and that phase 4 refuses to build until its firmware exists |
| `software/server/features.js` | The app/service phase manifest: which phase each app feature belongs to and which phases are locked. Immutable at runtime |
| `.github/workflows/firmware.yml` | CI builds every phase plus the bench build |

The device reports its phase on the serial console (`status`), in the boot banner
and at the bottom of the web page.

## The phases

| Phase | Name | Hardware added | Features | Firmware | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Core feeding | ESP32, 28BYJ-48 + ULN2003, A3144 hall, FEED button, status LED, optional WS2812B light bar | Rotor homing and jam watchdog, 1–16 portions per request (1/32 cup each), button feed and long-press re-home, serial console and calibration, up to 8 daily meal times from NTP time (needs Wi-Fi), no meal replay after reboot or clock rollback, light bar blue/amber | `pio run -e phase1` | Code done, host-tested, not bench-tested |
| 2 | Cat access | FDX-B reader (134.2 kHz), MG90S lid servo | Up to 8 learned microchips, allow-all when the list is empty, slow lid close for unknown chips with grace for an allowed cat, RFID noise guard while the stepper runs, light bar red/green | `pio run -e phase2` | Code done, host-tested, not bench-tested |
| 3 | Local web page | none (uses Wi-Fi) | `http://catfeeder.local`: status, feed now, re-home, schedule, chip list, lid mode. Home LAN only, no login | `pio run -e phase3` (= `esp32dev`) | Code done, compiles in CI, not tried on a phone |
| 4 | Cloud app and notifications | none (uses Wi-Fi) | `software/`: owner sign-in, device provisioning, remote feed with requested/accepted/completed/failed/uncertain outcomes, history, schedule and chip editing with device acknowledgement, opt-in web push | Not written. `FEEDER_PHASE=4` fails to build on purpose | Service, app and simulator done and tested; ESP32 link, HTTPS deployment and real-phone push still to do |
| 5 | Other feeder capabilities | to be decided | Research competing feeders first, then pick a small batch | none | **Locked** |
| 6 | Unmet owner needs | to be decided | Research owner complaints and wishes first, then pick a small batch | none | **Locked** |

Ideas such as a bowl scale (HX711), hopper level sensor, RTC or OLED belong to
phase 5 or 6 research. Their pins stay reserved (see the build manual) but no
code or UI is added for them until the phase is unlocked.

### What "MVP" covers

Phases 1–4. The detailed MVP acceptance list:

| ID | Feature | Phase | What must work | Current evidence / remaining gap |
| --- | --- | --- | --- | --- |
| MVP-01 | Basic setup | 4 | Owner sign-in, provision one feeder, credentials kept private, configure Wi-Fi/device access | Owner/device API and local simulator work. ESP32 HTTPS provisioning/transport still required |
| MVP-02 | Portion feeding | 1 (button), 4 (app) | Physical button and app request; 1–16 portions in 1/32-cup increments | Firmware logic and app/API/simulator tested separately. Physical portion calibration and end-to-end ESP32 connection pending |
| MVP-03 | Daily schedule | 1 | Up to eight local meal times; stored offline; no repeated meal after reboot/clock rollback | Firmware guards and settings editor/sync tested. Device transport must apply app settings on ESP32; bench check pending |
| MVP-04 | Authorized cats | 2 | Up to eight ISO microchips; allow-all or only listed cats; lid control | Firmware parser/access logic exists and is host-tested; app editor tested with simulator. Physical RFID/lid and device config integration pending |
| MVP-05 | Status and history | 3 (LAN page), 4 (app) | Online/offline, rotor/lid/fault status; distinguish requested, accepted, completed, failed and uncertain | API, browser and simulator flow tested. Real telemetry pending; completion means a motor cycle, not measured food |
| MVP-06 | Fault handling | 1, 4 | Bounded queue, no replay after reconnect or fault, motor watchdog, fault blocks feeds, explicit uncertain-result recovery | Host/HTTP/restart tests pass. Power, motor and lid behavior require real hardware |
| MVP-07 | Basic notifications | 4 | Explicit opt-in/out; motor-cycle outcome, fault, offline alerts; retries and expired subscription cleanup | Outbox/service-worker code tested locally; public HTTPS, VAPID keys and real phone delivery pending |

No camera, voice, nutrition analytics, weight-based feeding, food-level claims,
subscriptions, multi-household accounts, social features or smart-home
integrations are in the MVP. Do not add sensors or their UI as though
measurements exist. Settings have separate desired and device-reported
revisions; "saved" never means "applied" without a matching acknowledgement.

Track hardware and phone checks in [MVP_VALIDATION.md](MVP_VALIDATION.md).

## Moving through phases 1–4

Flash the phase that matches what is wired. Validate it on the bench using the
matching section of `MVP_VALIDATION.md`, then add the next phase's hardware and
flash the next env. Settings stored by an earlier phase (schedule, calibration)
carry over; a phase-1 build leaves any stored chip list untouched.

When phase 4 firmware is written: raise `FEEDER_PHASE_MAX_AVAILABLE` in
`phases.h`, set `FEATURE_CLOUD` to `(FEEDER_PHASE >= 4 && FEATURE_WIFI)`, add a
`phase4` env, make it the `esp32dev` alias, and update `phases_test.cpp`.

## Phase 5 — other feeder capabilities (locked)

Research begins after Nic unlocks phase 5. First produce a source-linked, dated
comparison of relevant feeders, actual capabilities, requirements, subscription
costs and limitations. Separate advertised claims from independent validation.
Do not assume every competitor capability belongs in this product. Then agree a
small feature batch with its own checklist before implementation. Reuse the
stable MVP interfaces and keep unselected ideas in this phase's backlog.

## Phase 6 — unmet owner needs (locked)

Research begins after Nic unlocks phase 6. Collect public owner complaints,
requests and workarounds with links and dates, group recurring needs, and
separate anecdotes from evidence of broad demand. Do not contact people without
explicit authorization. Weigh pet welfare, reliability, privacy, hardware needs
and ongoing service cost. Propose another small batch with independent
acceptance checks before coding. Never mix phase 6 work into MVP debugging.

## Unlock procedure (phases 5 and 6)

1. Finish or explicitly waive the MVP validation items; record actual results
   and known limitations.
2. Wait for Nic's explicit instruction to unlock the next phase. Passing tests,
   a clean build, finished research or elapsed time do not unlock anything.
3. Update this document, `software/server/features.js` and (if firmware is
   involved) `phases.h` in one reviewable change.
4. Research and propose a bounded batch for that phase before building it.
5. Keep later phases locked and re-run all existing tests.

There is deliberately no environment flag or HTTP endpoint that silently
unlocks a phase. Unknown feature IDs are unavailable by default.
