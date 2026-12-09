import test from 'node:test';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Store } from '../server/store.js';
import { createApp } from '../server/app.js';
import { createDispatcher, subscribe } from '../server/push.js';
function fixture(t) {
  let now = 1_800_000_000_000;
  const store = new Store(':memory:', () => now); t.after(() => store.close());
  const device = store.createDevice('Kitchen', true);
  const beat = () => store.heartbeat(device.id, { rotor: 'idle', lid: 'open', fault: null });
  const feed = (portions = 1) => store.createCommand(device.id, { id: randomUUID(), portions });
  return { store, device, beat, feed, advance: ms => { now += ms; } };
}
const subscription = () => ({ endpoint: 'https://fcm.googleapis.com/fcm/send/example', keys: {
  p256dh: Buffer.concat([Buffer.from([4]), Buffer.alloc(64, 1)]).toString('base64url'), auth: Buffer.alloc(16, 2).toString('base64url') } });
test('devices start offline and credentials stay out of list responses', t => {
  const { store, device, feed } = fixture(t);
  assert.equal(store.devices()[0].online, false); assert.throws(feed, /offline/);
  assert.throws(() => store.authenticateDevice(device.id, 'wrong'), /credentials/);
  store.authenticateDevice(device.id, device.token);
  assert.ok(!JSON.stringify(store.devices()).includes(device.token));
});
test('invalid portions and identifiers are rejected', t => {
  const { store, device, beat } = fixture(t); beat();
  for (const portions of [0, -1, 17, 1.5, '1', null]) assert.throws(() => store.createCommand(device.id, { id: randomUUID(), portions }), /1–16/);
  assert.throws(() => store.createCommand(device.id, { id: 'feed', portions: 1 }), /UUID/);
});
test('commands are idempotent; acceptance is not completion', t => {
  const { store, device, beat, feed } = fixture(t); beat(); const c = feed(4);
  assert.equal(store.createCommand(device.id, { id: c.id, portions: 4 }).id, c.id);
  assert.throws(() => store.createCommand(device.id, { id: c.id, portions: 2 }), /already used/);
  assert.throws(feed, /pending/);
  assert.equal(store.accept(device.id, c.id).state, 'accepted'); assert.equal(store.accept(device.id, c.id).state, 'accepted');
  assert.deepEqual(store.pending(device.id), []);
  assert.ok(!store.snapshot(device.id).events.some(e => e.type === 'feed.completed'));
});
test('results deduplicate and reject conflicting acknowledgements', t => {
  const { store, device, beat, feed } = fixture(t); beat(); const c = feed();
  const result = { eventId: randomUUID(), outcome: 'completed', detail: 'Motor cycle completed' };
  assert.throws(() => store.result(device.id, c.id, result), /not accepted/);
  store.accept(device.id, c.id); store.result(device.id, c.id, result); store.result(device.id, c.id, result);
  assert.equal(store.snapshot(device.id).events.filter(e => e.type === 'feed.completed').length, 1);
  assert.throws(() => store.result(device.id, c.id, { ...result, outcome: 'failed' }), /conflict/);
  assert.throws(() => store.result(device.id, c.id, { ...result, eventId: randomUUID() }), /finished/);
});
test('expired commands cannot execute, including at deadline', t => {
  const { store, device, beat, feed, advance } = fixture(t); beat(); const c = feed(); advance(120_000);
  assert.deepEqual(store.pending(device.id), []); assert.throws(() => store.accept(device.id, c.id), /no longer executable/);
  store.maintenance(); store.maintenance();
  assert.equal(store.snapshot(device.id).commands[0].state, 'expired');
  assert.equal(store.snapshot(device.id).events.filter(e => e.type === 'feed.expired').length, 1);
});
test('unknown outcomes block feeds; late completion reconciles them', t => {
  const { store, device, beat, feed, advance } = fixture(t); beat(); const c = feed(); store.accept(device.id, c.id);
  advance(120_000); store.maintenance(); beat();
  assert.equal(store.snapshot(device.id).commands[0].state, 'uncertain'); assert.throws(feed, /reconciliation/); assert.deepEqual(store.pending(device.id), []);
  store.result(device.id, c.id, { eventId: randomUUID(), outcome: 'completed', detail: 'Late acknowledgement' });
  assert.equal(store.snapshot(device.id).commands[0].state, 'completed'); feed();
});
test('manual reconciliation requires explicit confirmation and a note', t => {
  const { store, device, beat, feed, advance } = fixture(t); beat(); const c = feed(); store.accept(device.id, c.id);
  advance(120_000); store.maintenance(); beat();
  assert.throws(() => store.reconcile(device.id, c.id, { confirmed: false, note: 'checked' }), /Confirm/);
  assert.throws(() => store.reconcile(device.id, c.id, { confirmed: true, note: '' }), /Confirm/);
  store.reconcile(device.id, c.id, { confirmed: true, note: 'Checked bowl and rotor' });
  assert.equal(store.snapshot(device.id).commands[0].state, 'reconciled'); assert.throws(() => store.accept(device.id, c.id), /no longer/); feed();
});
test('fault and offline alerts emit once per transition', t => {
  const { store, device, beat, feed, advance } = fixture(t);
  const fault = () => store.heartbeat(device.id, { rotor: 'fault', lid: 'open', fault: 'Hall timeout' });
  fault(); fault(); assert.throws(feed, /fault/); advance(90_000); store.maintenance(); store.maintenance();
  let events = store.snapshot(device.id).events;
  assert.equal(events.filter(e => e.type === 'device.fault').length, 1); assert.equal(events.filter(e => e.type === 'device.offline').length, 1);
  beat(); advance(90_000); store.maintenance(); events = store.snapshot(device.id).events;
  assert.equal(events.filter(e => e.type === 'device.offline').length, 2);
});
test('devices cannot acknowledge other devices’ commands', t => {
  const { store, beat, feed } = fixture(t); beat(); const c = feed(), other = store.createDevice('Other', true);
  assert.throws(() => store.accept(other.id, c.id), /not found/);
});
test('SQLite restart retains accepted work without redelivery', t => {
  const dir = mkdtempSync(join(tmpdir(), 'feeder-test-')); t.after(() => rmSync(dir, { recursive: true, force: true }));
  const path = join(dir, 'db.sqlite'); let store = new Store(path);
  const d = store.createDevice('Kitchen', true); store.heartbeat(d.id, { rotor: 'idle', lid: 'open', fault: null });
  const c = store.createCommand(d.id, { id: randomUUID(), portions: 1 }); store.accept(d.id, c.id); store.close();
  store = new Store(path); t.after(() => store.close());
  assert.deepEqual(store.pending(d.id), []); assert.equal(store.snapshot(d.id).commands[0].state, 'accepted');
});
test('push is opt-in and arbitrary URL destinations are rejected', t => {
  const { store, device, beat, feed } = fixture(t); beat(); const c = feed(); store.accept(device.id, c.id);
  store.result(device.id, c.id, { eventId: randomUUID(), outcome: 'completed', detail: '' }); assert.equal(store.all('SELECT * FROM deliveries').length, 0);
  for (const endpoint of ['https://127.0.0.1/private', 'https://fcm.googleapis.com:444/private']) assert.throws(() => subscribe(store, { ...subscription(), endpoint }), /Unsupported/);
  assert.throws(() => subscribe(store, { ...subscription(), keys: {} }), /keys/);
});
test('notification outbox retries errors, deduplicates subscriptions, and sends once', async t => {
  const { store, device, advance } = fixture(t); const sub = subscribe(store, subscription()); subscribe(store, subscription());
  assert.equal(store.all('SELECT * FROM subscriptions').length, 1);
  store.heartbeat(device.id, { rotor: 'fault', lid: 'open', fault: 'Jam' }); let calls = 0;
  const dispatch = createDispatcher(store, {}, async (_sub, payload) => { calls++; assert.match(payload, /Simulator/); if (calls === 1) throw { statusCode: 503 }; });
  await dispatch(); assert.equal(store.get('SELECT * FROM deliveries').state, 'pending'); await dispatch(); assert.equal(calls, 1);
  advance(3000); await dispatch(); await dispatch(); assert.equal(calls, 2); assert.equal(store.get('SELECT * FROM deliveries').state, 'sent');
  store.run('DELETE FROM subscriptions WHERE id=?', sub.id); assert.equal(store.all('SELECT * FROM deliveries').length, 0);
});
test('expired subscriptions are removed and delivery retries are bounded', async t => {
  const { store, device, advance } = fixture(t); subscribe(store, subscription()); store.heartbeat(device.id, { rotor: 'fault', lid: 'open', fault: 'Jam' });
  await createDispatcher(store, {}, async () => { throw { statusCode: 410 }; })(); assert.equal(store.all('SELECT * FROM subscriptions').length, 0);
  subscribe(store, subscription()); store.heartbeat(device.id, { rotor: 'fault', lid: 'open', fault: 'New fault' });
  const dispatch = createDispatcher(store, {}, async () => { throw { statusCode: 503 }; });
  for (let i = 0; i < 9; i++) { await dispatch(); advance(3600_000); }
  assert.equal(store.get('SELECT * FROM deliveries').state, 'failed'); assert.equal(store.get('SELECT * FROM deliveries').attempts, 8);
});
test('HTTP flow authenticates owner/device roles and serves the app', async t => {
  const { store } = fixture(t), secret = 'owner-secret-for-http-test-at-least-32-characters';
  const app = createApp({ store, ownerToken: secret }); await new Promise(resolve => app.listen(0, '127.0.0.1', resolve));
  t.after(() => new Promise(resolve => app.close(resolve))); const base = `http://127.0.0.1:${app.address().port}`;
  const request = (path, key, data) => fetch(base + path, { method: data === undefined ? 'GET' : 'POST', headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' }, body: data === undefined ? undefined : JSON.stringify(data) });
  assert.equal((await fetch(base + '/')).status, 200); assert.equal((await request('/api/devices', 'wrong')).status, 401);
  const provision = await request('/api/devices', secret, { name: 'HTTP simulator', simulated: true }); assert.equal(provision.status, 201); const d = await provision.json();
  assert.equal((await request('/api/devices', d.token)).status, 401); const prefix = `/api/device/${d.id}`;
  assert.equal((await request(prefix + '/heartbeat', secret, { rotor: 'idle', lid: 'open', fault: null })).status, 401);
  assert.equal((await request(prefix + '/heartbeat', d.token, { rotor: 'idle', lid: 'open', fault: null })).status, 200);
  const id = randomUUID(); assert.equal((await request(`/api/devices/${d.id}/commands`, secret, { id, portions: 2 })).status, 201);
  assert.equal((await (await request(prefix + '/commands', d.token)).json()).commands.length, 1);
  assert.equal((await request(prefix + `/commands/${id}/accept`, d.token, {})).status, 200);
  assert.equal((await request(prefix + `/commands/${id}/result`, d.token, { eventId: randomUUID(), outcome: 'completed', detail: 'Simulated motor cycle' })).status, 200);
  assert.equal((await (await request(`/api/devices/${d.id}/history`, secret)).json()).commands[0].state, 'completed');
});
