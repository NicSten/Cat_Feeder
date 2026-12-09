# Feature phases

The user controls each unlock. Phase 1 is active. Phases 2 and 3 are locked.
Passing tests, a clean build, completing research, or publishing a snapshot does
not unlock a phase. Keep code, research, acceptance criteria and validation
batches separate. Product/enclosure design stays with Claude.

## Phase 1 — minimum viable feeder (active)

| ID | Minimum feature | What must work | Current evidence / remaining gap |
| --- | --- | --- | --- |
| MVP-01 | Basic setup | Owner sign-in, provision one feeder, credentials kept private, configure Wi-Fi/device access | Owner/device API and local simulator work. ESP32 HTTPS provisioning/transport still required |
| MVP-02 | Portion feeding | Physical button and app request; 1–16 portions in 1/32-cup increments | Firmware logic and app/API/simulator tested separately. Physical portion calibration and end-to-end ESP32 connection pending |
| MVP-03 | Daily schedule | Up to eight unique local meal times; stored offline; no repeated meal after reboot/clock rollback | Firmware guards and settings editor/sync tested. Device transport must apply app settings on ESP32; bench check pending |
| MVP-04 | Authorized cats | Scan a cat at the feeder, then name/save it; up to eight ISO microchips; allow-all or only listed cats; lid control | Capture-only firmware and app/API scan sessions are tested with simulation. No access is granted before name confirmation. Physical reader-to-app transport and RFID/lid validation remain pending |
| MVP-05 | Status and history | Online/offline, rotor/lid/fault status; distinguish requested, accepted, completed, failed and uncertain | API, browser and simulator flow tested. Real telemetry pending; completion means a motor cycle, not measured food |
| MVP-06 | Fault handling | Bounded queue, no replay after reconnect, motor watchdog, fault blocks remote feeds, explicit uncertain-result recovery | Host/HTTP/restart tests pass. Power, motor and lid behavior require real hardware |
| MVP-07 | Basic notifications | Explicit opt-in/out; motor-cycle outcome, fault, offline alerts; retries and expired subscription cleanup | Outbox/service-worker enrollment code tested locally; public HTTPS, VAPID contact/keys and real phone delivery pending |

No camera, voice, nutrition analytics, weight-based feeding, food-level claims,
subscriptions, multi-household accounts, social features or smart-home
integrations are included in this MVP. Their merit and priority have not yet
been researched. Do not add sensors or their UI as though measurements exist.

The MVP is **not yet hardware complete**. Track the few user-facing validation
steps in [MVP_VALIDATION.md](MVP_VALIDATION.md). Settings have separate desired
and device-reported revisions; “saved” never means “applied” without a matching
acknowledgement. Offline devices retain their previous settings.

## Phase 2 — other feeder capabilities (locked)

Research begins after the user unlocks Phase 2. First produce a source-linked,
dated comparison of relevant feeders, actual capabilities, requirements,
subscription costs and limitations. Separate advertised claims from independent
validation. Do not assume every competitor capability belongs in this product.

Then agree a small feature batch with its own checklist before implementation.
Reuse the stable MVP interfaces. Keep unselected features in this phase's
backlog. Do not crowd the MVP app with previews or inactive controls.

## Phase 3 — unmet owner needs (locked)

Research begins after the user unlocks Phase 3. Collect public owner complaints,
requests and workarounds with links/dates, group recurring needs, and separate
anecdotes from evidence of broad demand. Do not contact people without explicit
authorization. Consider pet welfare, reliability, privacy, hardware requirements
and ongoing service cost as part of prioritizing requests.

Propose another small batch with independent acceptance checks before coding.
Never mix Phase 3 requirements into a Phase 1 debugging session.

## Unlock procedure

1. Finish or explicitly waive the active phase's remaining validation items;
   record actual results and known limitations.
2. Wait for the user's explicit instruction to unlock the next phase.
3. Update this document and software/server/features.js in a reviewable change;
   keep the previous phase's MVP features enabled with state `validated`.
4. Research and propose a bounded batch for that phase before building it.
5. Keep later phases locked and regress the existing MVP tests.

There is deliberately no environment flag or HTTP endpoint that silently
unlocks phases. The manifest is immutable at runtime. Unknown feature IDs are
unavailable by default. See AGENTS.md for persistent workstream instructions.
