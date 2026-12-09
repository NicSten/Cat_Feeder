# Try the Phase 1 app demo

`index.html` is a self-contained, no-install demo with the same UI as the app.
It is deliberately separate from the real server API and contains no real
credentials or user data. All feeder state is fictional and resets on reload.
It does not move a motor, send messages or deliver notifications.

## Try it

- With the app server running, open its **`/demo`** route. No token is required
  for this fictional demo; the real `/api` endpoints still require credentials.
- Or download `index.html` and open it with a normal browser that allows local
  HTML scripts. Some mobile file viewers and managed browsers block local HTML;
  use the hosted `/demo` route there instead. Direct `file:` navigation is
  blocked by policy in the Cloud test browser and has not been validated there.
- In a Codex Cloud environment, add port **3000** under **Edit Environment →
  HTTP Previews** and choose **Apply to this chat** for an owner-only hosted link.
  The environment's localhost URL does not work on your phone or computer.

First try only these:

1. Request one portion and watch the simulated result appear in Activity.
2. Open Schedule & cat access, change a meal and save it.
3. Use Try a scenario to switch offline, faulted, and back online.

Reset demo restores the sample state. No login or installation is needed.
Real phone push delivery and physical feeder operation are separate checks,
not part of this demo. Phases 2 and 3 remain locked.

## Rebuild and verify

From `software/`:

```sh
npm run build:demo
npm test
npm run test:browser
```

The builder embeds the app UI, CSS, shared settings validation and a fake
in-memory API into one file. CSP forbids network connections from the demo and
permits only the embedded script/style hashes. Tests check it at desktop and
mobile sizes and verify it keeps working after its network is disconnected.
`npm test` checks that the committed file matches its source; rebuild after UI
changes. This demo is a browser app, not an installed iOS/Android app.

## Scan and name a cat

Open **Schedule & cat access → Scan cat**. In the demo, a fictional chip appears
after about two seconds. Enter the cat's name and choose **Save cat**. This adds
the named cat to the listed-cats-only settings; it does not grant access merely
because a chip was detected. Cancel leaves the cat list unchanged. Scanning the
same sample cat again shows that it is already listed.

On real hardware the feeder's RFID reader performs the scan, not your phone.
Let one cat put its head at the feeder opening. The physical reader/app link
still needs the ESP32 cloud adapter and bench checks. This demo cannot scan a
real animal or a photo of its chip paperwork.
