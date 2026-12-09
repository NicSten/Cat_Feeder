# Device HTTP protocol v1

JSON over HTTPS, except localhost simulation. Device endpoints use
`Authorization: Bearer DEVICE_TOKEN`; owner endpoints use a separate owner
token. IDs are UUID strings. All times are server Unix epoch milliseconds.
Tokens must not be placed in URLs or logs. Responses use JSON; errors have an
`error` string and an appropriate 4xx status. Bodies are limited to 8 KiB.

| Method | Path | Role | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | public | Readiness and protocol version |
| POST | `/api/devices` | owner | Provision `{name, simulated}`; returns device token once |
| GET | `/api/devices` | owner | Status, last heartbeat and explicit simulated flag |
| GET | `/api/devices/:id/history` | owner | Recent commands/events |
| GET | `/api/release` | owner | Active phase, locked phases, MVP feature manifest |
| GET | `/api/devices/:id/configuration` | owner | Desired/reported settings and revision acknowledgement |
| PUT | `/api/devices/:id/configuration` | owner | `{baseRevision,settings}`; optimistic concurrency |
| GET | `/api/device/:id/configuration` | device | Fetch desired settings; null means do not overwrite existing settings |
| POST | `/api/devices/:id/commands` | owner | Request `{id: UUID, portions: 1..16}` |
| POST | `/api/devices/:id/commands/:command/reconcile` | owner | `{confirmed:true,note}` after checking an uncertain feed |
| POST | `/api/device/:id/heartbeat` | device | `{rotor,lid,fault}` |
| GET | `/api/device/:id/commands` | device | `{protocolVersion:1,commands:[...]}` queued and unexpired only |
| POST | `/api/device/:id/commands/:command/accept` | device | Accept before motion; repeated acceptance is idempotent |
| POST | `/api/device/:id/commands/:command/result` | device | `{eventId:UUID,outcome:"completed" or "failed",detail}` |
| GET | `/api/push/key` | owner | VAPID public key, or null if unavailable |
| POST | `/api/push/subscriptions` | owner | Browser-generated push subscription |
| DELETE | `/api/push/subscriptions/:id` | owner | Disable a subscription; ID is endpoint SHA-256 hex |
| GET | `/api/push/status` | owner | Subscriber count and delivery-state counts |

Heartbeat rotor states: `idle`, `homing`, `moving`, `fault`. Lid states: `open`,
`closed`, `moving`. `fault` is null or a nonempty message up to 200 characters.
Devices are offline after 90 seconds without a heartbeat. Readiness comes from
server receipt time, never an untrusted device timestamp. Send a heartbeat at
least every 30 seconds; polling alone does not imply a healthy device.

Commands include `id`, `device_id`, `portions`, `state`, `created_at`,
`expires_at`, and nullable `accepted_at`. Acceptance must reach the server before
`expires_at`. A network error is not evidence of rejection or completion.

```mermaid
stateDiagram-v2
  queued --> accepted: device acknowledges before expiry
  queued --> expired: acceptance window elapsed
  accepted --> completed: motor cycle confirmed
  accepted --> failed: explicit device failure
  accepted --> uncertain: outcome timeout
  uncertain --> completed: late confirmation
  uncertain --> failed: late failure
  uncertain --> reconciled: owner checks physical feeder
```

Persist a device-side reservation BEFORE accepting or moving. After acceptance,
record the command UUID and outcome durably; retries of result acknowledgements
must reuse the same event UUID and payload. After a device restart, report any
ambiguous accepted command rather than executing it again. Do not retry a motor
move based on an HTTP timeout. A queued command already reserved locally but
not acknowledged must be discarded safely, not executed on a later poll.

An owner retry must use the same command UUID and identical portions. Reusing
an ID with a different payload returns 409. Repeated result acknowledgement
with the same event ID and contents is safe. A new conflicting result returns
409. Commands from another device are rejected.

`completed` means a reported motor cycle, not measured food or successful
consumption. `reconciled` means an owner check, not a completed feed. Neither
server nor simulator currently persists or synchronizes the ESP32 local schedule.

## Revisioned MVP settings

Configuration responses contain `desiredRevision`, nullable `desired`, nullable
`reportedRevision`, nullable `reported`, and `synced`. A new device has no desired
settings and must retain its local settings. Before owner edits are allowed,
the device must report its baseline configuration through a heartbeat:

```json
{
  "rotor": "idle", "lid": "open", "fault": null,
  "configuration": {
    "revision": 0,
    "settings": {
      "timeZone": "America/Chicago",
      "schedule": [{"time": "07:00", "portions": 4}],
      "accessPolicy": "allow_all", "cats": []
    }
  }
}
```

Owner updates use `PUT` with the last read `baseRevision` and a complete
`settings` replacement. Conflicts return 409; reload before retrying. The server
increments the desired revision and records `settings.requested`. Offline
updates may be saved, but are not marked applied until acknowledged.

Settings support a valid IANA time zone, zero to eight unique `HH:MM` meals with
1–16 portions each, and either `allow_all` with an empty cat list or `allow_list`
with one to eight unique `{name,chip}` records. `chip` is the full 15-digit ISO
number; its national ID must fit 38 bits. An empty schedule disables automatic
meals. An empty restricted list is rejected rather than silently allowing all.

The adapter must map the IANA zone to correct device-local time rules, validate
and persist the entire replacement while motors are idle, then include the
applied revision and exact settings in its heartbeat. Firmware time-zone mapping
and transactional application are not implemented yet. Never acknowledge merely
fetching the desired document. Settings acknowledgements do not feed the motor
or replay meals from earlier in the day.

Matching current revisions with mismatched payloads are rejected. Older reports
cannot roll the reported revision back. `settings.applied` is emitted once per
new acknowledged revision. The simulator saves these settings to its journal,
but does not model scheduled meals or physical RFID/lid behavior.

## Phase boundaries

`GET /api/release` describes Phase 1 and the two locked later phases. No endpoint
can unlock a phase. Unknown features are unavailable; future feature work needs
a user-authorized, code-reviewed change to the phase manifest and phase plan.

## Scan a cat, then name it (MVP setup)

A heartbeat may advertise `capabilities: {"rfidScan":true}` only when the
connected adapter can arm the real reader and report fresh reads. Old devices
without this capability cannot start app scans. Simulators advertise it but
always label their results as fictional.

| Method | Path | Role | Purpose |
| --- | --- | --- | --- |
| POST | `/api/devices/:id/scans` | owner | Start/resume the one active capture session |
| GET | `/api/devices/:id/scans` | owner | Current session/status |
| DELETE | `/api/devices/:id/scans/:scan` | owner | Cancel without adding a cat |
| GET | `/api/device/:id/scans` | device | Poll the session to arm/cancel the reader |
| POST | `/api/device/:id/scans/:scan/result` | device | Fresh `{chip:"985141000654321"}` result |
| POST | `/api/devices/:id/scans/:scan/enroll` | owner | `{name,baseRevision,settings}` confirms the cat |

The session waits 60 seconds for a valid 15-digit ISO chip; after detection it
allows ten minutes for naming. States are `waiting`, `detected`, `saved`,
`cancelled`, `expired`. The first valid chip wins. Repeated identical results
are safe; a different chip cannot replace it. Cancelled/expired sessions reject
late results. Repeated start returns the existing active session.

Detection never authorizes a cat. Enrollment validates the name, duplicate
chips, eight-cat limit, full settings and base revision, then atomically adds
the captured chip to the desired allow-list and marks the session saved.
Unrelated draft schedule settings are preserved. A repeated successful enroll
with the same name returns the current configuration without adding another
cat/revision. Settings still need a device acknowledgement before being applied.

Feeds and scans exclude each other. The physical adapter must arm a capture-only
reader session, drain old serial input/discard partial frames before arming,
hold the lid open, inhibit feed/home/jog movement during setup, and stop capture
on cancel, expiry, or confirmed enrollment/application. Never map this API to the
legacy `learn` command: that command grants access immediately. After a device
restart do not report a cached chip as a new scan result.

The firmware has a bounded capture-only `scan [status|cancel]` console workflow
and host tests. The ESP32 HTTPS adapter remains unimplemented, so the real
reader-to-app flow still needs that integration and physical validation.
The HTTP simulator supports `--no-scan` for testing a no-chip timeout; otherwise
it reports a fictional chip after two seconds. The standalone demo does the same.
