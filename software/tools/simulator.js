import { readFileSync, writeFileSync, renameSync, existsSync, mkdirSync } from 'node:fs';
import { resolve, dirname } from 'node:path';
import { randomUUID } from 'node:crypto';
import { setTimeout as delay } from 'node:timers/promises';
import { simulatorDefaults } from '../server/configuration.js';
const args = process.argv.slice(2);
const option = (name, fallback) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : fallback; };
const base = option('--server', 'http://127.0.0.1:3000');
const address = new URL(base);
if (address.protocol !== 'https:' && !(address.protocol === 'http:' && ['127.0.0.1', 'localhost', '[::1]'].includes(address.hostname))) throw new Error('Use HTTPS outside localhost');
const journalPath = resolve(option('--journal', '.data/simulator.json'));
mkdirSync(dirname(journalPath), { recursive: true, mode: 0o700 });
function save(journal) { writeFileSync(journalPath + '.tmp', JSON.stringify(journal), { mode: 0o600 }); renameSync(journalPath + '.tmp', journalPath); }
async function call(path, secret, data) {
  const res = await fetch(base + '/api' + path, { method: data === undefined ? 'GET' : 'POST',
    headers: { Authorization: `Bearer ${secret}`, ...(data === undefined ? {} : { 'Content-Type': 'application/json' }) },
    body: data === undefined ? undefined : JSON.stringify(data), signal: AbortSignal.timeout(10_000) });
  const result = await res.json();
  if (!res.ok) { const error = new Error(result.error); error.status = res.status; throw error; }
  return result;
}
let journal;
if (existsSync(journalPath)) journal = JSON.parse(readFileSync(journalPath, 'utf8'));
else {
  const owner = readFileSync(resolve(option('--owner-token-file', '.data/owner-token')), 'utf8').trim();
  const device = await call('/devices', owner, { name: option('--name', 'Kitchen simulator'), simulated: true });
  journal = { device, pending: null }; save(journal);
}
if (!journal.device.simulated) throw new Error('Simulator refuses physical-device credentials');
if (!journal.configuration) { journal.configuration = { revision: 0, settings: simulatorDefaults() }; save(journal); }
const path = '/device/' + journal.device.id;
const request = (suffix, data) => call(path + suffix, journal.device.token, data);
async function sendResult() {
  if (!journal.pending) return;
  await request(`/commands/${journal.pending.id}/result`, journal.pending.result);
  journal.pending = null; save(journal);
}
console.log(`Simulator connected: ${journal.device.name} (${journal.device.id}). No physical dispensing.`);
let stop = false;
process.on('SIGTERM', () => { stop = true; }); process.on('SIGINT', () => { stop = true; });
while (!stop) {
  try {
    const configuration = await request('/configuration');
    if (configuration.desired && configuration.desiredRevision > journal.configuration.revision) {
      journal.configuration = { revision: configuration.desiredRevision, settings: configuration.desired };
      save(journal); // Acknowledge only after the local settings file was saved.
    }
    await request('/heartbeat', { rotor: 'idle', lid: 'open', fault: null, configuration: journal.configuration, capabilities: { rfidScan: true } });
    const { scan } = await request('/scans');
    if (scan?.state === 'waiting' && Date.now() - scan.created_at >= 2000 && !args.includes('--no-scan')) {
      await request(`/scans/${scan.id}/result`, { chip: '985141000654321' });
    }
    if (journal.pending) {
      try { await sendResult(); }
      catch (error) {
        if (error.status === 409) { journal.discarded = journal.pending.id; journal.pending = null; save(journal); }
        else throw error;
      }
    }
    const { commands } = await request('/commands');
    for (const c of commands) {
      if (c.id === journal.discarded) continue;
      // Reserve durably BEFORE acceptance or motion. On restart, report failure,
      // never replay. If acceptance never arrived, the queued command expires.
      journal.pending = { id: c.id, result: { eventId: randomUUID(), outcome: 'failed', detail: 'Simulator interrupted before confirmed result; command not replayed' } };
      save(journal);
      await request(`/commands/${c.id}/accept`, {});
      await request('/heartbeat', { rotor: 'moving', lid: 'open', fault: null });
      await delay(500);
      journal.pending.result = { eventId: randomUUID(), outcome: args.includes('--fail') ? 'failed' : 'completed',
        detail: args.includes('--fail') ? 'Simulated rotor jam' : 'Simulated motor cycle only; no physical food dispensed' };
      save(journal); await sendResult();
      await request('/heartbeat', { rotor: args.includes('--fail') ? 'fault' : 'idle', lid: 'open', fault: args.includes('--fail') ? 'Simulated rotor jam' : null });
      console.log(`Simulated command ${c.id}: ${args.includes('--fail') ? 'failed' : 'completed'}`);
      if (args.includes('--once') || args.includes('--fail')) stop = true;
    }
  } catch (error) { console.error(`Simulator request failed (${error.status || 'network'}). Retrying without replaying accepted work.`); }
  if (!stop) await delay(1000);
}
