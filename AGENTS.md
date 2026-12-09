# Cat Feeder: instructions for coding agents

- Read docs/FEATURE_PHASES.md and docs/MVP_VALIDATION.md before feature work.
  Phases are visible in code: firmware/feeder/include/phases.h (compile-time
  FEATURE_* flags), one PlatformIO env per phase, and software/server/features.js.
- Phases 1–4 (core feeding, cat access, local web page, cloud app) are the MVP
  and open for work. Phases 5 and 6 are locked until Nic explicitly unlocks each
  one. Tests passing or time elapsed do not unlock anything. Do not introduce
  their controls, dependencies, database features or firmware behavior early.
- New firmware features go behind a FEATURE_* flag for the phase they belong to.
  Every phase must keep building (CI builds phase1..phase3 and the bench build)
  and tests/host/phases_test.cpp must match the phase table.
- Preserve user changes. Never commit credentials (secrets.h, .env) or generated
  device journals.
- Keep automated, simulated, real-device and real-phone checks clearly
  distinguished. A simulator acknowledgement is not proof of ESP32 integration
  or food delivery. Report required hardware validation without claiming the MVP
  is complete.
- Firmware checks: bash firmware/feeder/tests/host/run.sh; PlatformIO tests and
  builds when registry access is available (GitHub Actions always has it).
  Never bypass TLS/checksums/policy.
- Software checks from software/: npm test; npm run test:browser.
- Pin map source of truth: electronics/tools/wiring_diagram.py and
  docs/electronics-build-manual.md. Change pins in firmware and drawings together.
- Pull requests to main are merged as soon as checks pass (Nic's standing rule).
