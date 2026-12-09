# Phase 1 validation

Work through one step at a time. Stop on a failure, fix it, and repeat that
step. Do not start Phase 2 or 3 while debugging this checklist. The user must
explicitly unlock each later phase.

## Local software pass (ready to review)

1. **Connect:** start the server and simulator using software/README.md; sign
   in and select the clearly labeled simulator. Expect online status. This
   does not connect the real feeder.
2. **Feed:** request one portion. Expect requested → accepted → completed;
   retrying the same command ID must not create another feed. Confirm that
   history says the result was simulated.
3. **Configure:** open Schedule & cat access. Change one meal and save. Tap
   Scan cat, wait for the simulated chip, enter a name and choose Save cat.
   Cancel a second scan to verify that no cat is added. Expect saved/awaiting
   first, then applied only after simulator acknowledgement. Reload and check
   persistence. The simulator validates storage/sync, not real meal timing or
   cat access. An all-cats policy clears the stored restriction list on save.
4. **Failure:** stop the simulator and wait 90 seconds. Expect offline status
   and feed controls disabled. An unknown feed outcome must block another
   feed until a late result or explicit feeder check.

Automated evidence is in software/test/ and firmware/feeder/tests/host/.
Desktop and mobile-viewport browser tests are not real phone tests. Do not mark
physical or notification checks passed based on these results.

## Required before calling the MVP complete (not yet validated)

- [ ] Enable the saved narrow PlatformIO registry access and compile ESP32
  Wi-Fi/no-Wi-Fi builds; run the PlatformIO native suite.
- [ ] Implement and test the nonblocking ESP32 HTTPS adapter, trusted CA,
  credential setup, durable command journal, telemetry and settings application.
  The browser and simulator protocol exist; the physical adapter does not yet.
- [ ] On hardware, calibrate portions and validate the feed button, homing,
  watchdog, power budget and slow lid movement. Test without a cat first.
- [ ] Verify authorized/foreign chips and loss-of-tag grace behavior with the
  actual reader/coil; check both allow-all and only-listed policies.
- [ ] Verify local schedules through Internet loss, restart and clock correction;
  confirm app settings apply only after device acknowledgement and persist
  offline. Power loss may skip a claimed meal; it must not replay it.
- [ ] Deploy to public HTTPS with persistent storage and secure VAPID settings;
  enable notifications on the intended phone, verify receipt, deny permission,
  disable notifications, and verify offline/fault delivery behavior.
- [ ] User reviews the MVP and explicitly accepts its remaining limitations.

Record hardware/phone results here as they happen. A code change or successful
simulator run is not approval to check these boxes or unlock a phase.
