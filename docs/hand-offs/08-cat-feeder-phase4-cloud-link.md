# Hand-off: Cat feeder, phase 4 firmware (ESP32 talks to the app server)

- **Project:** Cat feeder (ESP32, USB-C, microchip cat recognition)
- **Repo:** github.com/NicSten/Cat_Feeder (public). Branch + PR. Repo rule (AGENTS.md): PRs to `main` are merged once checks pass.
- **Size:** L. Do the first slice below only; stop and report.

## Goal
Phase 4 firmware exists: the ESP32 polls the server for commands, accepts and reports feeds, and sends heartbeats, using the existing protocol. Tested against the local simulator server, not real hardware.

## Current state (checked Dec 15, 2026)
- Mechanical v2 done (25 printed parts, grouped onto 14 print plates for a 256 mm bed, pre-purchase fixes in #14), BOM done, wiring drawings done. Nothing printed or bought yet.
- Firmware phases 1–3 written (`firmware/feeder`, envs `phase1..phase3`), host tests + CI pass. `include/phases.h`: `FEEDER_PHASE_MAX_AVAILABLE 3`, `FEATURE_CLOUD 0`.
- Server side of phase 4 is built and tested in `software/` (SQLite API, simulator, push outbox). Protocol: `software/PROTOCOL.md` (device token in `Authorization: Bearer`, heartbeat ≥ every 30 s, accept before motion, result with UUID eventId).
- `docs/DEVELOPMENT_HANDOFF.md` "What is not finished" describes the full adapter.

## Steps (first slice)
1. Read `AGENTS.md`, `docs/FEATURE_PHASES.md`, `docs/MVP_VALIDATION.md`, `software/PROTOCOL.md`.
2. Add phase 4 to `phases.h` (`FEATURE_CLOUD` on at phase 4, max available 4), a `phase4` env in `platformio.ini`, and update `tests/host/phases_test.cpp` and `docs/FEATURE_PHASES.md` together.
3. Write a nonblocking cloud client (new `src/cloud.cpp`/`include/cloud.h`): heartbeat, poll commands, accept, run the feed through the existing control code, post result. Verified HTTPS with a pinned CA in config; plain HTTP allowed only for a `localhost`/LAN simulator build flag.
4. Host-test the command state machine (accept-before-motion, expiry, network error ≠ completion).
5. CI builds `phase4` alongside the others.

## Done when
- `bash firmware/feeder/tests/host/run.sh`, `cd software && npm test`, and all `pio run` envs pass in CI.
- A short note in the PR on what was tested against the simulator and what still needs a real board.

## Don't touch
- Phases 5 and 6 stay locked. Don't tick boxes in `MVP_VALIDATION.md`. Never commit `secrets.h` or tokens. Pins only change together with `electronics/tools/wiring_diagram.py`.

## Report back
PR link and the list of hardware checks still open.
