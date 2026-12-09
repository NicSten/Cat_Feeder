import test from 'node:test';
import assert from 'node:assert/strict';
import { Store } from '../server/store.js';
import { simulatorDefaults, validateSettings } from '../server/configuration.js';
import { release, featureEnabled } from '../server/features.js';
const heartbeat = configuration => ({ rotor: 'idle', lid: 'open', fault: null, configuration });
function setup(t) {
  const store = new Store(':memory:'); t.after(() => store.close());
  const device = store.createDevice('Config simulator', true);
  return { store, device, report: (revision, settings = simulatorDefaults()) => store.heartbeat(device.id, heartbeat({ revision, settings })) };
}
test('only MVP features are unlocked and the phase manifest is immutable', () => {
  assert.equal(release.activePhase, 4);
  assert.deepEqual(release.phases.map(p => p.state), ['active', 'active', 'active', 'active', 'locked', 'locked']);
  for (const feature of release.features) { assert.ok(feature.phase <= 4); assert.ok(featureEnabled(feature.id)); }
  assert.equal(featureEnabled('unknown-feature'), false);
  assert.throws(() => { release.phases[4].state = 'active'; }, TypeError);
});
test('settings require a reported baseline; desired state is never presented as applied', t => {
  const { store, device, report } = setup(t);
  assert.equal(store.configuration(device.id).reported, null);
  assert.throws(() => store.saveConfiguration(device.id, { baseRevision: 0, settings: simulatorDefaults() }), /report/);
  report(0); const desired = { ...simulatorDefaults(), schedule: [{ time: '08:30', portions: 3 }] };
  const saved = store.saveConfiguration(device.id, { baseRevision: 0, settings: desired });
  assert.equal(saved.desiredRevision, 1); assert.equal(saved.reportedRevision, 0); assert.equal(saved.synced, false);
  assert.deepEqual(saved.reported, simulatorDefaults());
  report(1, desired); assert.equal(store.configuration(device.id).synced, true);
});
test('stale revisions and incorrect acknowledgements cannot overwrite settings', t => {
  const { store, device, report } = setup(t); report(0);
  const settings = { ...simulatorDefaults(), schedule: [] };
  store.saveConfiguration(device.id, { baseRevision: 0, settings });
  assert.throws(() => store.saveConfiguration(device.id, { baseRevision: 0, settings }), /changed elsewhere/);
  assert.throws(() => report(1), /do not match/);
  assert.throws(() => report(2, settings), /Unknown/);
  report(1, settings); report(0);
  assert.equal(store.configuration(device.id).reportedRevision, 1);
  assert.equal(store.configuration(device.id).synced, true);
});
test('identical save and repeated acknowledgement do not create extra revisions/events', t => {
  const { store, device, report } = setup(t); report(0);
  const settings = simulatorDefaults(); store.saveConfiguration(device.id, { baseRevision: 0, settings });
  assert.equal(store.saveConfiguration(device.id, { baseRevision: 1, settings }).desiredRevision, 1);
  report(1, settings); report(1, settings);
  assert.equal(store.snapshot(device.id).events.filter(e => e.type === 'settings.applied').length, 1);
});
test('schedule bounds, time zones, duplicate times and unsupported fields are validated', () => {
  const bad = [
    { timeZone: 'not-a-zone' }, { schedule: [{ time: '24:00', portions: 1 }] },
    { schedule: [{ time: ['07:00'], portions: 1 }] },
    { schedule: [{ time: '07:00', portions: 0 }] }, { schedule: [{ time: '07:00', portions: 17 }] },
    { schedule: [{ time: '07:00', portions: 1.5 }] },
    { schedule: Array.from({ length: 9 }, (_, i) => ({ time: `0${i}:00`, portions: 1 })) },
    { schedule: [{ time: '07:00', portions: 1 }, { time: '07:00', portions: 2 }] }, { laterFeature: true },
  ];
  for (const change of bad) assert.throws(() => validateSettings({ ...simulatorDefaults(), ...change }));
  assert.deepEqual(validateSettings({ ...simulatorDefaults(), schedule: [] }).schedule, []);
});
test('cat policy validates full ISO IDs, duplicates and list limits', () => {
  const cat = { name: 'Miso', chip: '985141000123456' };
  assert.equal(validateSettings({ ...simulatorDefaults(), accessPolicy: 'allow_list', cats: [cat] }).cats[0].name, 'Miso');
  for (const change of [
    { accessPolicy: 'allow_list', cats: [] }, { accessPolicy: 'allow_all', cats: [cat] },
    { accessPolicy: 'allow_list', cats: [cat, cat] },
    { accessPolicy: 'allow_list', cats: [{ ...cat, chip: '985999999999999' }] },
    { accessPolicy: 'allow_list', cats: [{ ...cat, chip: '000141000123456' }] },
    { accessPolicy: 'allow_list', cats: [{ ...cat, name: '' }] },
  ]) assert.throws(() => validateSettings({ ...simulatorDefaults(), ...change }));
});
test('old devices can heartbeat without claiming any settings acknowledgement', t => {
  const { store, device } = setup(t); store.heartbeat(device.id, { rotor: 'idle', lid: 'open', fault: null });
  assert.equal(store.configuration(device.id).reportedRevision, null);
});
