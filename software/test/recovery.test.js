import test from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { randomUUID } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { Store } from '../server/store.js';
import { createApp } from '../server/app.js';
async function until(check) {
  for (let i = 0; i < 100; i++) { if (check()) return; await delay(50); }
  assert.fail('Simulator recovery did not settle');
}
for (const accepted of [false, true]) test(`simulator restart does not replay ${accepted ? 'accepted' : 'reserved but unaccepted'} work`, async () => {
  const dir = mkdtempSync(join(tmpdir(), 'feeder-recovery-')), journalPath = join(dir, 'journal.json');
  const store = new Store(':memory:'), app = createApp({ store, ownerToken: 'test-owner' }); let child;
  try {
    await new Promise(resolve => app.listen(0, '127.0.0.1', resolve));
    const device = store.createDevice('Recovery simulator', true);
    store.heartbeat(device.id, { rotor: 'idle', lid: 'open', fault: null });
    const c = store.createCommand(device.id, { id: randomUUID(), portions: 1 });
    if (accepted) store.accept(device.id, c.id);
    writeFileSync(journalPath, JSON.stringify({ device, pending: { id: c.id, result: {
      eventId: randomUUID(), outcome: 'failed', detail: 'Interrupted before confirmed result; not replayed' } } }), { mode: 0o600 });
    child = spawn(process.execPath, ['tools/simulator.js', '--server', `http://127.0.0.1:${app.address().port}`, '--journal', journalPath], { stdio: 'ignore' });
    await until(() => {
      const journal = JSON.parse(readFileSync(journalPath, 'utf8'));
      return accepted ? store.snapshot(device.id).commands[0].state === 'failed' : journal.discarded === c.id;
    });
    await delay(1200);
    assert.equal(store.snapshot(device.id).commands[0].state, accepted ? 'failed' : 'queued');
    assert.equal(store.snapshot(device.id).events.filter(e => e.type === 'feed.completed').length, 0);
    assert.equal(store.snapshot(device.id).events.filter(e => e.type === 'feed.accepted').length, accepted ? 1 : 0);
  } finally {
    if (child && child.exitCode === null) { child.kill('SIGTERM'); await new Promise(resolve => child.once('exit', resolve)); }
    await new Promise(resolve => app.close(resolve)); store.close(); rmSync(dir, { recursive: true, force: true });
  }
});
