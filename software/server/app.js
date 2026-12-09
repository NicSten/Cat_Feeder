import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { ApiError, fail, matches } from './store.js';
import { subscribe } from './push.js';
import { release, featureEnabled } from './features.js';

const web = fileURLToPath(new URL('../web/', import.meta.url));
const files = { '/': ['index.html', 'text/html'], '/app.js': ['app.js', 'text/javascript'],
  '/style.css': ['style.css', 'text/css'], '/sw.js': ['sw.js', 'text/javascript'],
  '/manifest.webmanifest': ['manifest.webmanifest', 'application/manifest+json'], '/icon.svg': ['icon.svg', 'image/svg+xml'] };

async function body(req) {
  const chunks = []; let bytes = 0;
  if (!(req.headers['content-type'] || '').startsWith('application/json')) fail(415, 'Use application/json');
  for await (const chunk of req) {
    bytes += chunk.length;
    if (bytes > 8192) fail(413, 'Request too large');
    chunks.push(chunk);
  }
  try { return JSON.parse(Buffer.concat(chunks).toString('utf8')); } catch { fail(400, 'Invalid JSON'); }
}
export function createApp({ store, ownerToken, vapidPublicKey = null }) {
  const failures = new Map();
  return createServer(async (req, res) => {
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('Referrer-Policy', 'no-referrer');
    res.setHeader('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; worker-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'");
    res.setHeader('Cache-Control', 'no-store');
    const json = (status, value) => { res.writeHead(status, { 'Content-Type': 'application/json' }); res.end(JSON.stringify(value)); };
    try {
      const path = new URL(req.url, 'http://localhost').pathname;
      if (path === '/demo' && req.method === 'GET') {
        const html = await readFile(new URL('../demo/index.html', import.meta.url), 'utf8');
        const policy = html.match(/http-equiv="Content-Security-Policy" content="([^"]+)"/)?.[1];
        if (!policy) throw new Error('Demo security policy missing; rebuild the demo');
        res.setHeader('Content-Security-Policy', `${policy}; frame-ancestors 'none'`);
        res.writeHead(200, { 'Content-Type': 'text/html' }); res.end(html); return;
      }
      if (req.method === 'GET' && files[path]) {
        const [file, mime] = files[path];
        res.writeHead(200, { 'Content-Type': mime }); res.end(await readFile(web + file)); return;
      }
      if (path === '/health' && req.method === 'GET') { json(200, { ok: true, protocolVersion: 1 }); return; }
      if (!path.startsWith('/api/')) fail(404, 'Not found');
      const authorization = req.headers.authorization || '';
      const secret = authorization.startsWith('Bearer ') ? authorization.slice(7) : '';
      const address = req.socket.remoteAddress;
      const failure = failures.get(address);
      if (failure?.until > Date.now() && failure.count >= 20) fail(429, 'Too many authentication failures; try again in a minute');
      const parts = path.split('/').filter(Boolean);
      try {
        if (parts[1] === 'device') store.authenticateDevice(parts[2], secret);
        else if (!matches(secret, ownerToken)) fail(401, 'Owner token required');
      } catch (error) {
        if (failures.size >= 1000) failures.clear();
        failures.set(address, { count: failure?.until > Date.now() ? failure.count + 1 : 1, until: Date.now() + 60_000 });
        throw error;
      }
      store.maintenance();
      if (path === '/api/release' && req.method === 'GET') { json(200, release); return; }
      if (['devices', 'device'].includes(parts[1]) && parts[3] === 'scans') {
        if (!featureEnabled('cat-access')) fail(403, 'Cat setup is not enabled');
        const device = parts[1] === 'device', id = parts[2];
        if (parts.length === 4 && req.method === 'GET') json(200, { scan: store.currentScan(id) });
        else if (!device && parts.length === 4 && req.method === 'POST') json(201, store.startScan(id));
        else if (!device && parts.length === 5 && req.method === 'DELETE') json(200, store.cancelScan(id, parts[4]));
        else if (device && parts.length === 6 && parts[5] === 'result' && req.method === 'POST') json(200, store.scanResult(id, parts[4], await body(req)));
        else if (!device && parts.length === 6 && parts[5] === 'enroll' && req.method === 'POST') json(200, store.enrollScan(id, parts[4], await body(req)));
        else fail(404, 'Not found');
        return;
      }
      if (['devices', 'device'].includes(parts[1]) && parts[3] === 'configuration') {
        if (!featureEnabled('schedules') || !featureEnabled('cat-access')) fail(403, 'Settings are not enabled in this phase');
        if (parts.length !== 4) fail(404, 'Not found');
        if (req.method === 'GET') json(200, store.configuration(parts[2]));
        else if (parts[1] === 'devices' && req.method === 'PUT') json(200, store.saveConfiguration(parts[2], await body(req)));
        else fail(404, 'Not found');
        return;
      }
      if (parts[1] === 'device') {
        const id = parts[2];
        if (parts.length === 4 && parts[3] === 'heartbeat' && req.method === 'POST') json(200, store.heartbeat(id, await body(req)));
        else if (parts.length === 4 && parts[3] === 'commands' && req.method === 'GET') json(200, { protocolVersion: 1, commands: store.pending(id) });
        else if (parts.length === 6 && parts[3] === 'commands' && req.method === 'POST') {
          if (parts[5] === 'accept') json(200, store.accept(id, parts[4]));
          else if (parts[5] === 'result') json(200, store.result(id, parts[4], await body(req)));
          else fail(404, 'Not found');
        } else fail(404, 'Not found');
        return;
      }
      if (path === '/api/devices' && req.method === 'GET') json(200, { devices: store.devices() });
      else if (path === '/api/devices' && req.method === 'POST') {
        const data = await body(req); json(201, store.createDevice(data?.name, data?.simulated));
      } else if (parts[1] === 'devices' && parts.length === 4 && parts[3] === 'history' && req.method === 'GET') json(200, store.snapshot(parts[2]));
      else if (parts[1] === 'devices' && parts.length === 4 && parts[3] === 'commands' && req.method === 'POST') json(201, store.createCommand(parts[2], await body(req)));
      else if (parts[1] === 'devices' && parts.length === 6 && parts[3] === 'commands' && parts[5] === 'reconcile' && req.method === 'POST') json(200, store.reconcile(parts[2], parts[4], await body(req)));
      else if (path === '/api/push/key' && req.method === 'GET') json(200, { publicKey: vapidPublicKey });
      else if (path === '/api/push/subscriptions' && req.method === 'POST') {
        if (!vapidPublicKey) fail(503, 'Push is not configured');
        json(201, subscribe(store, await body(req)));
      } else if (parts[1] === 'push' && parts[2] === 'subscriptions' && parts.length === 4 && req.method === 'DELETE') {
        store.run('DELETE FROM subscriptions WHERE id=?', parts[3]); json(200, { ok: true });
      } else if (path === '/api/push/status' && req.method === 'GET') json(200, {
        subscriptions: store.get('SELECT count(*) AS n FROM subscriptions').n,
        deliveries: store.all('SELECT state,count(*) AS count FROM deliveries GROUP BY state'),
      }); else fail(404, 'Not found');
    } catch (error) {
      if (!res.headersSent) json(error instanceof ApiError ? error.status : 500,
        { error: error instanceof ApiError ? error.message : 'Internal server error' });
      else res.end();
      // Do not log bearer tokens, subscription endpoints, bodies, or credential-bearing errors.
      if (!(error instanceof ApiError)) console.error('Request failed:', error.name);
    }
  });
}
