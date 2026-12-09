# Cat Feeder software

For a no-login interactive demo, see [demo/README.md](demo/README.md).
The running app also serves it at `/demo`; it uses fictional browser-only data
and does not connect to the feeder or real API.

Cat setup uses **Scan cat → present one cat at the feeder opening → name it →
Save cat**. Detection alone does not authorize the cat. The app handles timeout,
cancel, duplicates and naming, and settings are applied only after device
acknowledgement. The demo/simulator use a fictional sample chip. Real app scans
require a connected adapter advertising RFID scan support; the ESP32 HTTPS
adapter remains unimplemented, so physical reader-to-app scanning is not yet
available. Manual chip entry remains available as a fallback.

A working local prototype: responsive browser app, authenticated HTTP service,
SQLite command/event storage, durable notification outbox, and a simulated
feeder. Node.js 24+ is required. No cloud account is needed for local development.

Only **Phase 1 (MVP)** is active. Phases 2 (competitor capabilities) and 3 (unmet
owner needs) remain locked until explicitly unlocked by the user. See
[feature scope](../docs/FEATURE_PHASES.md) and the short
[MVP validation checklist](../docs/MVP_VALIDATION.md).

**The ESP32 firmware is not connected to this HTTP service yet.** The simulator
exercises the real API but does not move hardware or dispense food. The app
currently supports status, remote feed requests, history, uncertain-feed
reconciliation, browser push enrollment, schedule editing and named cat-access
settings with revision acknowledgements. The settings editor is disabled until
the device reports a baseline. The simulator tests settings storage/sync, not
actual schedule execution or RFID/lid behavior. The physical feeder still uses
its local console until the HTTPS adapter is implemented. This is a single-owner prototype, not a
multi-household consumer authentication system.

## Run locally

From `software/`:

```sh
npm ci
npm start
# In a second terminal, also in software/:
npm run simulate
```

The server binds to localhost port 3000 by default. Open it in your browser.
Use the private token in `.data/owner-token` to sign in; do not commit or share
it. It grants owner access to every feeder on this server. The simulator reads
that file automatically and provisions a clearly labeled simulated device.
Device credentials and the simulator's recovery journal stay in ignored
`.data/simulator.json`. Stop the simulator with Ctrl+C. Restarting it reuses its
identity; accepted work is never intentionally replayed.

Set `HOST=0.0.0.0` only when binding beyond localhost is intentional. Use TLS
with a trusted certificate before accessing from another machine. Do not use a
plain HTTP public port. Put `.data` on a persistent private volume and back up
the SQLite database with SQLite's backup facilities. Live processes must be
restarted after environment restore. Only run one service instance and one
simulator per journal; notification claiming across multiple workers is not
implemented. Data retention and automatic database migrations are not yet added.

Optional simulator arguments:

```sh
npm run simulate -- --name 'Office simulator' --journal .data/office.json
npm run simulate -- --once  # exit after the next simulated feed
npm run simulate -- --fail  # simulate a rotor failure, then exit
```

## Tests

```sh
npm test                      # backend, real HTTP, persistence and push retry tests
npm run test:browser           # desktop + mobile-viewport end-to-end browser tests
bash ../firmware/feeder/tests/host/run.sh
```

Browser tests use `/usr/bin/chromium` by default; set `CHROMIUM_PATH` for another
installed Chromium. They launch a separate server on localhost:3001 and retain
screenshots under ignored `test-results/`. Mobile viewport checks do not replace
real Safari/iPhone notification testing. No assertions or external push services
are disabled to make these checks pass.

## Web push

Push is disabled unless all three environment variables are configured:

- `VAPID_PUBLIC_KEY`
- `VAPID_PRIVATE_KEY` (private; store securely)
- `VAPID_SUBJECT` (your real contact URL or `mailto:` contact)

Generate your own VAPID keys using the installed `web-push` package, keep the
private key outside tracked files, and reuse the same keypair across restarts.
The app asks for notification permission only when Enable notifications is
pressed. It reports when push is unavailable. Enrollment accepts known browser
push-service HTTPS destinations only. Those destinations need network egress
access on the deployed server (`fcm.googleapis.com`,
`updates.push.services.mozilla.com`, `web.push.apple.com`, or the exact Windows
push hostname used by your browser). Do not broaden network policy blindly.

Use a public HTTPS origin for real phones. iOS web push needs a supported iOS
version and a Home Screen web app; native APNs/FCM apps are not implemented.
A private authenticated Cloud preview is suitable for UI review but is not a
substitute for a deployed notification origin. Cloud provider, domain and actual
phone delivery remain to be chosen and validated.

Only subscribers receive notifications, and only for events after enrollment.
The outbox retries transient failures, stops after eight attempts, and removes
expired subscriptions. Push service acceptance does not prove a notification
was displayed. A crash after service acceptance but before recording success
can repeat a push; notification tags use the event ID to limit duplicate display.
Disable notifications before signing out on a shared device: signing out clears
the owner session but does not revoke browser notification permission.

## Command lifecycle

See [PROTOCOL.md](PROTOCOL.md). Commands are not sent to an offline or faulted
feeder, have a 120-second acceptance window, and are idempotent by UUID. There is
only one pending/accepted/uncertain remote command per device. The API never
reports a feed completed merely because it was queued or accepted.

The server never redelivers accepted commands. After 120 seconds without an
outcome, they become uncertain and block further feeds until a late result or
an explicit physical check. The device adapter must also journal before moving:
server deduplication alone cannot guarantee at-most-once motor movement. Avoid
claiming exactly-once food delivery. Physical quantity requires a real sensor.

## Remaining integration

- ESP32 nonblocking authenticated HTTPS transport, trusted CA management, device
  credential provisioning/rotation, durable command journal and result retries.
- Apply and report revisioned schedule/tag settings on the physical ESP32 while
  preserving offline local operation. The app/API/simulator portion exists.
- Consumer account sign-in, per-household authorization, pairing/revocation and
  recovery. The current owner-token bootstrap is for development.
- Deployment, notification credentials/contact, and real phone delivery checks.
- ESP32 compilation (currently blocked by PlatformIO registry policy) and bench
  checks of power, RFID, motor faults and lid behavior.

Product/enclosure design stays with Claude; this folder does not alter CAD.
