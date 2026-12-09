import test from 'node:test';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { Store } from '../server/store.js';
import { createApp } from '../server/app.js';
import { simulatorDefaults } from '../server/configuration.js';
function fixture(t) {
  let now = 1_800_000_000_000;
  const store = new Store(':memory:', () => now); t.after(() => store.close());
  const device = store.createDevice('Scan simulator', true);
  const beat = (extra = {}) => store.heartbeat(device.id, { rotor: 'idle', lid: 'open', fault: null, capabilities: { rfidScan: true }, configuration: { revision: 0, settings: simulatorDefaults() }, ...extra });
  return { store, device, beat, advance: ms => { now += ms; } };
}
const chip = '985141000654321';
test('scanning requires a connected idle capable feeder and a settings baseline', t => {
  const { store, device, beat, advance } = fixture(t);
  assert.throws(() => store.startScan(device.id), /Connect/);
  beat({ capabilities: {} }); assert.throws(() => store.startScan(device.id), /support/);
  beat({ rotor: 'moving' }); assert.throws(() => store.startScan(device.id), /idle/);
  beat({ fault: 'Jam' }); assert.throws(() => store.startScan(device.id), /fault/);
  beat(); advance(90_000); assert.throws(() => store.startScan(device.id), /Connect/);
});
test('a fresh scan captures one chip without authorizing it; start/result retries are harmless', t => {
  const { store, device, beat } = fixture(t); beat();
  const scan = store.startScan(device.id); assert.equal(store.startScan(device.id).id, scan.id);
  assert.equal(store.scanResult(device.id, scan.id, { chip }).state, 'detected');
  assert.equal(store.scanResult(device.id, scan.id, { chip }).chip, chip);
  assert.throws(() => store.scanResult(device.id, scan.id, { chip: '985141000123456' }), /no longer/);
  assert.deepEqual(store.configuration(device.id).reported.cats, []);
  assert.equal(store.configuration(device.id).desired, null);
});
test('name and scan enrollment commit together, preserve schedule, and do not repeat on retry', t => {
  const { store, device, beat } = fixture(t); beat(); const scan = store.startScan(device.id);
  store.scanResult(device.id, scan.id, { chip });
  const data = { name: 'Luna', baseRevision: 0, settings: simulatorDefaults() };
  assert.throws(() => store.enrollScan(device.id, scan.id, { ...data, name: ' ' }), /name/);
  const result = store.enrollScan(device.id, scan.id, data);
  assert.equal(result.scan.state, 'saved'); assert.equal(result.configuration.synced, false);
  assert.deepEqual(result.configuration.desired.cats, [{ name: 'Luna', chip }]);
  assert.equal(result.configuration.desired.accessPolicy, 'allow_list');
  assert.deepEqual(result.configuration.desired.schedule, simulatorDefaults().schedule);
  assert.equal(store.enrollScan(device.id, scan.id, data).configuration.desiredRevision, 1);
});
test('timeout and cancellation reject late reader results and do not add cats', t => {
  const { store, device, beat, advance } = fixture(t); beat(); let scan = store.startScan(device.id);
  store.cancelScan(device.id, scan.id);
  assert.throws(() => store.scanResult(device.id, scan.id, { chip }), /no longer/);
  scan = store.startScan(device.id); advance(60_000);
  assert.equal(store.currentScan(device.id).state, 'expired');
  assert.throws(() => store.scanResult(device.id, scan.id, { chip }), /no longer/);
  beat(); scan = store.startScan(device.id); store.scanResult(device.id, scan.id, { chip }); advance(600_000);
  assert.throws(() => store.enrollScan(device.id, scan.id, { name: 'Late', baseRevision: 0, settings: simulatorDefaults() }), /Scan a cat/);
  assert.equal(store.configuration(device.id).desired, null);
});
test('scans and feeds exclude each other', t => {
  const { store, device, beat } = fixture(t); beat(); let scan = store.startScan(device.id);
  assert.throws(() => store.createCommand(device.id, { id: randomUUID(), portions: 1 }), /scan/);
  store.cancelScan(device.id, scan.id); store.createCommand(device.id, { id: randomUUID(), portions: 1 });
  assert.throws(() => store.startScan(device.id), /idle/);
});
test('invalid chips, duplicate cats and stale settings cannot consume a detected scan', t => {
  const { store, device, beat } = fixture(t); beat(); const scan = store.startScan(device.id);
  assert.throws(() => store.scanResult(device.id, scan.id, { chip: 'not-a-chip' }), /ISO/);
  store.scanResult(device.id, scan.id, { chip });
  store.saveConfiguration(device.id, { baseRevision: 0, settings: simulatorDefaults() });
  assert.throws(() => store.enrollScan(device.id, scan.id, { name: 'Luna', baseRevision: 0, settings: simulatorDefaults() }), /changed elsewhere/);
  assert.equal(store.currentScan(device.id).state, 'detected');
  const settings = { ...simulatorDefaults(), accessPolicy: 'allow_list', cats: [{ name: 'Already here', chip }] };
  assert.throws(() => store.enrollScan(device.id, scan.id, { name: 'Duplicate', baseRevision: 1, settings }), /unique/);
  assert.equal(store.currentScan(device.id).state, 'detected');
});
test('scan endpoints enforce owner/device roles and device scoping', async t => {
  const { store, device, beat } = fixture(t); beat(); const other = store.createDevice('Other', true);
  const owner = 'test-owner-token'; const app = createApp({ store, ownerToken: owner });
  await new Promise(resolve => app.listen(0, '127.0.0.1', resolve)); t.after(() => new Promise(resolve => app.close(resolve)));
  const base = `http://127.0.0.1:${app.address().port}/api`;
  async function request(path, key, data, method = data ? 'POST' : 'GET') {
    return fetch(base + path, { method, headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' }, body: data ? JSON.stringify(data) : undefined });
  }
  const r = await request(`/devices/${device.id}/scans`, owner, {}); assert.equal(r.status, 201); const scan = await r.json();
  assert.equal((await request(`/devices/${device.id}/scans`, device.token, {})).status, 401);
  assert.equal((await request(`/device/${device.id}/scans/${scan.id}/result`, owner, { chip })).status, 401);
  assert.equal((await request(`/device/${other.id}/scans/${scan.id}/result`, other.token, { chip })).status, 404);
  assert.equal((await request(`/device/${device.id}/scans/${scan.id}/result`, device.token, { chip })).status, 200);
  assert.equal((await request(`/devices/${device.id}/scans/${scan.id}/enroll`, owner, { name: 'Luna', baseRevision: 0, settings: simulatorDefaults() })).status, 200);
});
