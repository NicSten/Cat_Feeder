# Cat Feeder workstream and release boundaries

- This workspace owns firmware, software, electronics integration, cloud,
  notifications and the app. Product/enclosure design and CAD stay with Claude.
- Preserve user changes. Use the existing checkout; do not create a worktree
  unless requested. Never commit credentials or generated device journals.
- Read docs/FEATURE_PHASES.md and docs/MVP_VALIDATION.md before feature work.
- Only Phase 1 (MVP) is unlocked. Phases 2 and 3 require an explicit user request
  to unlock each phase. Tests passing or time elapsed do not unlock anything.
- Phase 2 will research competing feeders and select a small feature batch.
  Phase 3 will research unmet owner needs and select a separate small batch.
  Do not introduce their controls, dependencies, database features or firmware
  behavior early. Keep their research and acceptance criteria separate.
- Fixes and refinements to Phase 1 remain allowed during MVP validation. Keep
  automated, simulated, real-device and real-phone checks clearly distinguished.
- A simulator acknowledgement is not proof of ESP32 integration or food delivery.
- Firmware checks: bash firmware/feeder/tests/host/run.sh; use PlatformIO tests
  and builds when registry access is available. Never bypass TLS/checksums/policy.
- Software checks from software/: npm test; npm run test:browser.
- Report required external/hardware validation without claiming MVP completion.
