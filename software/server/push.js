import webpush from 'web-push';
import { createHash } from 'node:crypto';
import { fail } from './store.js';

export function subscribe(store, subscription) {
  let url;
  try { url = new URL(subscription?.endpoint); } catch { fail(400, 'Invalid push endpoint'); }
  // Browser push services only: do not turn subscriptions into arbitrary URL requests.
  const host = url.hostname;
  if (url.protocol !== 'https:' || url.username || url.password || url.port || url.hash ||
      !(host === 'fcm.googleapis.com' || host === 'updates.push.services.mozilla.com' ||
        host === 'web.push.apple.com' || host.endsWith('.notify.windows.com'))) fail(400, 'Unsupported push service');
  const keys = subscription.keys;
  if (!keys || typeof keys.p256dh !== 'string' || typeof keys.auth !== 'string' ||
      !/^[A-Za-z0-9_-]+$/.test(keys.p256dh) || !/^[A-Za-z0-9_-]+$/.test(keys.auth) ||
      Buffer.from(keys.p256dh, 'base64url').length !== 65 || Buffer.from(keys.p256dh, 'base64url')[0] !== 4 ||
      Buffer.from(keys.auth, 'base64url').length !== 16 || subscription.endpoint.length > 2048) fail(400, 'Invalid push keys');
  const clean = { endpoint: subscription.endpoint, keys: { p256dh: keys.p256dh, auth: keys.auth } };
  const id = createHash('sha256').update(clean.endpoint).digest('hex');
  if (!store.get('SELECT id FROM subscriptions WHERE id=?', id) && store.get('SELECT count(*) AS n FROM subscriptions').n >= 20) fail(409, 'Subscription limit reached');
  store.run('INSERT INTO subscriptions VALUES(?,?) ON CONFLICT(id) DO UPDATE SET subscription=excluded.subscription', id, JSON.stringify(clean));
  return { id };
}

export function createDispatcher(store, vapid, send = webpush.sendNotification.bind(webpush)) {
  let running = false;
  return async () => {
    if (running || !vapid) return;
    running = true;
    try {
      const rows = store.all(`SELECT deliveries.*,subscriptions.subscription,events.device_id,events.type,events.command_id,devices.name,devices.simulated
        FROM deliveries JOIN subscriptions ON subscriptions.id=subscription_id JOIN events ON events.id=event_id JOIN devices ON devices.id=events.device_id
        WHERE deliveries.state='pending' AND next_at<=? LIMIT 20`, store.now());
      for (const row of rows) {
        const descriptions = { 'feed.completed': 'Motor cycle completed; food amount is not measured.',
          'feed.failed': 'Feed failed. Check your feeder.', 'feed.uncertain': 'Feed outcome unknown. Check before requesting more.',
          'device.fault': 'Your feeder reported a fault.', 'device.offline': 'Your feeder went offline.' };
        const payload = JSON.stringify({ title: `${row.simulated ? '[Simulator] ' : ''}${row.name}`, body: descriptions[row.type] || 'Feeder update',
          eventId: row.event_id, deviceId: row.device_id });
        try {
          await send(JSON.parse(row.subscription), payload, { vapidDetails: vapid, TTL: 300, timeout: 10_000 });
          store.run("UPDATE deliveries SET state='sent',attempts=attempts+1,last_error=NULL WHERE event_id=? AND subscription_id=?", row.event_id, row.subscription_id);
        } catch (error) {
          if ([404, 410].includes(error.statusCode)) {
            store.run('DELETE FROM subscriptions WHERE id=?', row.subscription_id);
          } else {
            const attempts = row.attempts + 1;
            // Keep a bounded retry history. An accepted push is not proof of display on a phone.
            store.run('UPDATE deliveries SET state=?,attempts=?,next_at=?,last_error=? WHERE event_id=? AND subscription_id=?',
              attempts >= 8 ? 'failed' : 'pending', attempts, store.now() + Math.min(3600_000, 1000 * 2 ** attempts),
              `Push service error ${Number(error.statusCode) || 'network'}`, row.event_id, row.subscription_id);
          }
        }
      }
    } finally { running = false; }
  };
}
