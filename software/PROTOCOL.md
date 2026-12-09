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

`GET /api/release` describes MVP phases 1–4 and the two locked later phases (5, 6). No endpoint
can unlock a phase. Unknown features are unavailable; future feature work needs
a user-authorized, code-reviewed change to the phase manifest and phase plan.
