# Repository development handoff

GitHub is the source of truth for code, setup, scope, known limitations and the
next steps. No AI chat, cloud snapshot or external artifact is needed to resume
software development. Read `AGENTS.md`, `FEATURE_PHASES.md` and
`MVP_VALIDATION.md` first. Phase 1 remains active; phases 2 and 3 are locked until
the owner explicitly unlocks each one. Product/enclosure design stays with Claude.

## Reproduce the development environment

Requirements: Git, Node.js 24+, uv, Python 3.12 (uv can locate/install it), a
C++11 compiler and Bash. Chromium is needed for browser checks.

From the repository root:

```sh
bash tools/setup_environment.sh
source .venv/bin/activate
bash firmware/feeder/tests/host/run.sh
cd software
npm test
npm run test:browser
```

The setup script uses the checked-in Python dependency snapshot and npm lockfile.
It also prepares the original CAD/drawing dependencies for the design workstream;
it does not change or generate CAD. For software-only development, `npm ci`
in `software/` is sufficient. The C++ host tests require no Python packages.
Browser tests use installed Chromium or Playwright's downloaded Chromium; see
`software/README.md`. CI installs its browser and runs these tests on GitHub.

For firmware builds, activate the Python environment and run from
`firmware/feeder/`:

```sh
pio test -e native
pio run -e esp32dev_nowifi
# Wi-Fi compilation with documented example values (not real credentials):
# copy include/secrets.h.example to ignored include/secrets.h only if absent,
# then run pio run -e esp32dev. Preserve any existing real secrets.h.
```

Do not bypass package TLS/checksum verification. The onboarding Cloud machine
currently denies `api.registry.platformio.org` and `dl.registry.platformio.org`;
those narrow network additions were proposed in its settings. This is an
infrastructure limitation, not an instruction to skip the GitHub firmware CI.

## Start the app and simulated device

From `software/`, run `npm start`, and in another terminal run `npm run simulate`.
The default port is 3000. The service creates a private ignored
`.data/owner-token`; use that token in the app login. Never put it in GitHub,
chat, logs or a URL. Device credentials, SQLite state and the simulator journal
are also private runtime data under `.data/`. Recreate credentials in a new
installation; recover real user data from secure storage/backups, not Git.
See `software/README.md` for binding, HTTPS, VAPID configuration and operation.

## What is implemented

- Firmware: bounded feeds, strict console input, safe settings loads, persistent
  scheduled-minute claims, validated RFID fields, authorized-cat lid reopening,
  coil release during servo pauses, homing and Hall watchdog.
- Software: owner/device authentication, SQLite API and events, idempotent feed
  lifecycle, expiry and uncertain-feed reconciliation, status/history, revisioned
  schedule/cat settings, browser app, simulator and notification retry outbox.
- Later phases remain locked in code and documented separately.

This work is published separately on `codex/phase-1-mvp`, based on commit
`12a3eaa`. Newer work on `main`, including the LAN firmware web page and RFID
motor-noise guard, has not been merged into this branch. The attempted local
merge was cancelled at the owner's request. Reconcile overlapping firmware
changes in a future review before merging; do not replace `main` with this
branch or force-push it. Nothing in this branch authorizes a merge to `main`.

## What is not finished

The ESP32 is not connected to the cloud API yet. Implement and bench-test a
nonblocking, verified-HTTPS adapter with credential provisioning, durable command
reservation/outcome retries, telemetry and transactional settings application.
Simulated settings acknowledgements do not validate real schedules or RFID/lid
behavior. Persisted schedule claims favor skipping an interrupted meal over
replaying unmeasured food.

Physical calibration, motor/servo power and lid checks, real chip reads, public
HTTPS deployment and real-phone push delivery remain open. Keep those boxes
unchecked in `MVP_VALIDATION.md` until real evidence exists. Do not unlock Phase 2
or 3 merely because local or GitHub tests pass.
