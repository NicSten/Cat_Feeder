import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { Store, token } from './store.js';
import { createApp } from './app.js';
import { createDispatcher } from './push.js';

const dataDir = resolve(process.env.FEEDER_DATA_DIR || '.data');
mkdirSync(dataDir, { recursive: true, mode: 0o700 });
const tokenPath = resolve(dataDir, 'owner-token');
if (!existsSync(tokenPath)) writeFileSync(tokenPath, token() + '\n', { mode: 0o600, flag: 'wx' });
const ownerToken = process.env.FEEDER_OWNER_TOKEN || readFileSync(tokenPath, 'utf8').trim();
if (ownerToken.length < 32) throw new Error('Owner token must contain at least 32 characters');
let vapid = null;
if (process.env.VAPID_PUBLIC_KEY && process.env.VAPID_PRIVATE_KEY && process.env.VAPID_SUBJECT) {
  vapid = { publicKey: process.env.VAPID_PUBLIC_KEY, privateKey: process.env.VAPID_PRIVATE_KEY, subject: process.env.VAPID_SUBJECT };
}
const store = new Store(resolve(dataDir, 'feeder.sqlite'));
const app = createApp({ store, ownerToken, vapidPublicKey: vapid?.publicKey });
const dispatch = createDispatcher(store, vapid);
const timer = setInterval(() => { store.maintenance(); dispatch().catch(() => console.error('Push dispatcher failed')); }, 5000);
app.listen(Number(process.env.PORT || 3000), process.env.HOST || '127.0.0.1', () => {
  console.log(`Cat Feeder listening on port ${process.env.PORT || 3000}; owner token file: ${tokenPath}`);
  console.log(vapid ? 'Web push configured' : 'Web push unavailable: configure VAPID keys and subject');
});
function stop() { clearInterval(timer); app.close(() => { store.close(); process.exit(0); }); app.closeIdleConnections(); }
process.on('SIGINT', stop); process.on('SIGTERM', stop);
