import { DatabaseSync } from 'node:sqlite';
import { createHash, randomBytes, randomUUID, timingSafeEqual } from 'node:crypto';
import { validateSettings, validChip } from './configuration.js';
import { fail } from './errors.js';
export { ApiError, fail } from './errors.js';
export const token = () => randomBytes(32).toString('base64url');
const hash = value => createHash('sha256').update(value).digest('hex');
export const matches = (value, expected) => {
  if (typeof value !== 'string' || value.length > 256) return false;
  return timingSafeEqual(Buffer.from(hash(value)), Buffer.from(hash(expected)));
};
const uuid = value => typeof value === 'string' && /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(value);
const active = ['queued', 'accepted', 'uncertain'];
export class Store {
  constructor(path, clock = Date.now) {
    this.now = clock;
    this.db = new DatabaseSync(path);
    this.db.exec(`PRAGMA foreign_keys=ON; PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000;
      CREATE TABLE IF NOT EXISTS devices(id TEXT PRIMARY KEY,name TEXT NOT NULL, token_hash TEXT NOT NULL,
        simulated INTEGER NOT NULL,last_seen INTEGER,status TEXT NOT NULL DEFAULT '{}',offline_notified INTEGER NOT NULL DEFAULT 0);
      CREATE TABLE IF NOT EXISTS commands(id TEXT PRIMARY KEY,device_id TEXT NOT NULL REFERENCES devices(id),
        portions INTEGER NOT NULL,state TEXT NOT NULL,created_at INTEGER NOT NULL,expires_at INTEGER NOT NULL,accepted_at INTEGER);
      CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,device_id TEXT NOT NULL REFERENCES devices(id),
        type TEXT NOT NULL,command_id TEXT,payload TEXT NOT NULL,created_at INTEGER NOT NULL);
      CREATE TABLE IF NOT EXISTS subscriptions(id TEXT PRIMARY KEY,subscription TEXT NOT NULL);
      CREATE TABLE IF NOT EXISTS deliveries(event_id TEXT NOT NULL REFERENCES events(id),subscription_id TEXT NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
        state TEXT NOT NULL DEFAULT 'pending',attempts INTEGER NOT NULL DEFAULT 0,next_at INTEGER NOT NULL,last_error TEXT,
        PRIMARY KEY(event_id,subscription_id));
      CREATE TABLE IF NOT EXISTS configuration(device_id TEXT PRIMARY KEY REFERENCES devices(id),
        desired_revision INTEGER NOT NULL DEFAULT 0,desired TEXT,reported_revision INTEGER,reported TEXT);
      CREATE TABLE IF NOT EXISTS scans(id TEXT PRIMARY KEY,device_id TEXT NOT NULL REFERENCES devices(id),
        state TEXT NOT NULL,chip TEXT,created_at INTEGER NOT NULL,expires_at INTEGER NOT NULL);`);
  }
  close() { this.db.close(); }
  get(sql, ...args) { return this.db.prepare(sql).get(...args); }
  all(sql, ...args) { return this.db.prepare(sql).all(...args); }
  run(sql, ...args) { return this.db.prepare(sql).run(...args); }
  transaction(fn) {
    this.db.exec('BEGIN IMMEDIATE');
    try { const result = fn(); this.db.exec('COMMIT'); return result; }
    catch (error) { this.db.exec('ROLLBACK'); throw error; }
  }
  device(id) {
    const device = this.get('SELECT * FROM devices WHERE id=?', id);
    return device || fail(404, 'Feeder not found');
  }
  authenticateDevice(id, secret) {
    const d = this.device(id);
    if (typeof secret !== 'string' || secret.length > 256 || !timingSafeEqual(Buffer.from(hash(secret)), Buffer.from(d.token_hash))) fail(401, 'Invalid device credentials');
  }
  createDevice(name, simulated) {
    if (typeof name !== 'string' || !name.trim() || name.length > 60 || typeof simulated !== 'boolean') fail(400, 'Name and simulated flag are required');
    const id = randomUUID(), secret = token();
    this.run('INSERT INTO devices(id,name,token_hash,simulated) VALUES(?,?,?,?)', id, name.trim(), hash(secret), Number(simulated));
    return { id, name: name.trim(), simulated, token: secret };
  }
  devices() {
    return this.all('SELECT id,name,simulated,last_seen,status FROM devices ORDER BY rowid').map(d => ({
      id: d.id, name: d.name, simulated: Boolean(d.simulated), lastSeen: d.last_seen,
      online: d.last_seen !== null && this.now() - d.last_seen < 90_000, status: JSON.parse(d.status),
    }));
  }
  event(deviceId, type, commandId, payload, id = randomUUID()) {
    this.run('INSERT INTO events VALUES(?,?,?,?,?,?)', id, deviceId, type, commandId, JSON.stringify(payload), this.now());
    if (['feed.completed', 'feed.failed', 'device.fault', 'device.offline', 'feed.uncertain'].includes(type)) {
      this.run('INSERT INTO deliveries(event_id,subscription_id,next_at) SELECT ?,id,? FROM subscriptions', id, this.now());
    }
    return id;
  }
  heartbeat(deviceId, data) {
    const allowed = ['idle', 'homing', 'moving', 'fault'];
    if (!data || !allowed.includes(data.rotor) || !['open', 'closed', 'moving'].includes(data.lid) ||
        !(data.fault === null || (typeof data.fault === 'string' && data.fault.length > 0 && data.fault.length <= 200))) fail(400, 'Invalid heartbeat');
    const configuration = data.configuration === undefined ? null : this.validateReportedConfiguration(deviceId, data.configuration);
    return this.transaction(() => {
      const d = this.device(deviceId), prior = JSON.parse(d.status);
      const status = { rotor: data.rotor, lid: data.lid, fault: data.fault,
        capabilities: data.capabilities === undefined ? prior.capabilities || {} : { rfidScan: data.capabilities?.rfidScan === true } };
      this.run('UPDATE devices SET last_seen=?,status=?,offline_notified=0 WHERE id=?', this.now(), JSON.stringify(status), deviceId);
      if (data.fault && data.fault !== prior.fault) this.event(deviceId, 'device.fault', null, { fault: data.fault });
      if (configuration) this.reportConfiguration(deviceId, configuration);
      return { ok: true };
    });
  }
  configuration(deviceId) {
    this.device(deviceId);
    const row = this.get('SELECT * FROM configuration WHERE device_id=?', deviceId);
    return { desiredRevision: row?.desired_revision || 0, desired: row?.desired ? JSON.parse(row.desired) : null,
      reportedRevision: row?.reported_revision ?? null, reported: row?.reported ? JSON.parse(row.reported) : null,
      synced: Boolean(row?.desired && row.reported_revision === row.desired_revision && row.reported === row.desired) };
  }
  saveConfiguration(deviceId, data, inTransaction = false) {
    if (!Number.isSafeInteger(data?.baseRevision) || data.baseRevision < 0) fail(400, 'A base revision is required');
    const settings = validateSettings(data.settings);
    const save = () => {
      const current = this.configuration(deviceId);
      if (current.desiredRevision !== data.baseRevision) fail(409, 'Settings changed elsewhere. Reload before saving');
      // Require an actual baseline before creating a replacement configuration.
      if (!current.reported) fail(409, 'Wait for the feeder to report its current settings');
      if (current.desired && JSON.stringify(current.desired) === JSON.stringify(settings)) return current;
      const revision = current.desiredRevision + 1;
      this.run(`INSERT INTO configuration(device_id,desired_revision,desired) VALUES(?,?,?)
        ON CONFLICT(device_id) DO UPDATE SET desired_revision=excluded.desired_revision,desired=excluded.desired`, deviceId, revision, JSON.stringify(settings));
      this.event(deviceId, 'settings.requested', null, { revision });
      return this.configuration(deviceId);
    };
    return inTransaction ? save() : this.transaction(save);
  }
  validateReportedConfiguration(deviceId, data) {
    if (!Number.isSafeInteger(data?.revision) || data.revision < 0) fail(400, 'Invalid reported settings revision');
    const settings = validateSettings(data.settings), current = this.configuration(deviceId);
    if (data.revision > current.desiredRevision) fail(409, 'Unknown settings revision');
    if (data.revision === current.desiredRevision && data.revision > 0 && JSON.stringify(settings) !== JSON.stringify(current.desired)) fail(409, 'Reported settings do not match that revision');
    return { revision: data.revision, settings };
  }
  reportConfiguration(deviceId, data) {
    const current = this.configuration(deviceId);
    if (current.reportedRevision !== null && data.revision < current.reportedRevision) return;
    this.run(`INSERT INTO configuration(device_id,reported_revision,reported) VALUES(?,?,?)
      ON CONFLICT(device_id) DO UPDATE SET reported_revision=excluded.reported_revision,reported=excluded.reported`, deviceId, data.revision, JSON.stringify(data.settings));
    if (data.revision > 0 && data.revision !== current.reportedRevision) this.event(deviceId, 'settings.applied', null, { revision: data.revision });
  }
  createCommand(deviceId, data) {
    if (!data || !uuid(data.id) || !Number.isInteger(data.portions) || data.portions < 1 || data.portions > 16) fail(400, 'Feed requires a UUID and 1–16 portions');
    return this.transaction(() => {
      const device = this.device(deviceId);
      const prior = this.get('SELECT * FROM commands WHERE id=?', data.id);
      if (prior) {
        if (prior.device_id !== deviceId || prior.portions !== data.portions) fail(409, 'Command ID already used for another request');
        return prior;
      }
      if (device.last_seen === null || this.now() - device.last_seen >= 90_000) fail(409, 'Feeder is offline');
      if (JSON.parse(device.status).fault) fail(409, 'Clear the feeder fault first');
      if (this.currentScan(deviceId)?.state.match(/^(waiting|detected)$/)) fail(409, 'Finish or cancel the cat scan first');
      if (this.all('SELECT state FROM commands WHERE device_id=?', deviceId).some(c => active.includes(c.state))) fail(409, 'A feed is pending or needs reconciliation');
      const now = this.now();
      this.run('INSERT INTO commands VALUES(?,?,?,?,?,?,NULL)', data.id, deviceId, data.portions, 'queued', now, now + 120_000);
      this.event(deviceId, 'feed.requested', data.id, { portions: data.portions });
      return this.get('SELECT * FROM commands WHERE id=?', data.id);
    });
  }
  currentScan(deviceId) {
    this.device(deviceId);
    this.run("UPDATE scans SET state='expired' WHERE device_id=? AND state IN ('waiting','detected') AND expires_at<=?", deviceId, this.now());
    return this.get('SELECT * FROM scans WHERE device_id=? ORDER BY created_at DESC,rowid DESC LIMIT 1', deviceId) || null;
  }
  startScan(deviceId) {
    return this.transaction(() => {
      const d = this.device(deviceId), status = JSON.parse(d.status), current = this.currentScan(deviceId);
      if (current && ['waiting', 'detected'].includes(current.state)) return current;
      if (d.last_seen === null || this.now() - d.last_seen >= 90_000) fail(409, 'Connect the feeder before scanning');
      if (!status.capabilities?.rfidScan) fail(409, 'This feeder has not reported RFID scan support');
      if (status.fault || status.rotor !== 'idle' || this.all('SELECT state FROM commands WHERE device_id=?', deviceId).some(c => active.includes(c.state))) fail(409, 'Wait until the feeder is idle and clear faults before scanning');
      const config = this.configuration(deviceId), settings = config.desired || config.reported;
      if (!settings) fail(409, 'Wait for the feeder settings before scanning');
      if (settings.cats.length >= 8) fail(409, 'The feeder already has eight cats');
      const id = randomUUID();
      this.run('INSERT INTO scans VALUES(?,?,?,?,?,?)', id, deviceId, 'waiting', null, this.now(), this.now() + 60_000);
      return this.currentScan(deviceId);
    });
  }
  scanResult(deviceId, id, data) {
    if (!validChip(data?.chip)) fail(400, 'Reader must report a valid ISO microchip');
    return this.transaction(() => {
      this.currentScan(deviceId);
      const scan = this.get('SELECT * FROM scans WHERE device_id=? AND id=?', deviceId, id);
      if (!scan) fail(404, 'Scan not found');
      if (['detected', 'saved'].includes(scan.state) && scan.chip === data.chip) return scan;
      if (scan.state !== 'waiting') fail(409, 'Scan is no longer waiting for a chip');
      this.run("UPDATE scans SET state='detected',chip=?,expires_at=? WHERE id=?", data.chip, this.now() + 600_000, id);
      return this.currentScan(deviceId);
    });
  }
  cancelScan(deviceId, id) {
    this.currentScan(deviceId);
    const scan = this.get('SELECT * FROM scans WHERE id=? AND device_id=?', id, deviceId);
    if (!scan) fail(404, 'Scan not found');
    if (scan.state === 'saved') fail(409, 'This cat is already saved');
    this.run("UPDATE scans SET state='cancelled' WHERE id=? AND state IN ('waiting','detected')", id);
    return this.currentScan(deviceId);
  }
  enrollScan(deviceId, id, data) {
    if (typeof data?.name !== 'string' || !data.name.trim() || data.name.length > 40 || !Array.isArray(data.settings?.cats)) fail(400, 'Enter a cat name');
    // Expiry must persist even when the following enrollment transaction rejects.
    this.currentScan(deviceId);
    return this.transaction(() => {
      const scan = this.get('SELECT * FROM scans WHERE device_id=? AND id=?', deviceId, id);
      if (scan?.state === 'saved') {
        const configuration = this.configuration(deviceId);
        if (configuration.desired?.cats.some(cat => cat.chip === scan.chip && cat.name === data.name.trim())) return { scan, configuration };
      }
      if (!scan || scan.state !== 'detected') fail(409, 'Scan a cat before saving its name');
      const settings = { ...data.settings, accessPolicy: 'allow_list', cats: [...data.settings.cats, { name: data.name.trim(), chip: scan.chip }] };
      const configuration = this.saveConfiguration(deviceId, { baseRevision: data.baseRevision, settings }, true);
      this.run("UPDATE scans SET state='saved' WHERE id=?", id);
      return { scan: this.currentScan(deviceId), configuration };
    });
  }
  pending(deviceId) {
    this.device(deviceId);
    return this.all("SELECT * FROM commands WHERE device_id=? AND state='queued' AND expires_at>? ORDER BY created_at LIMIT 1", deviceId, this.now());
  }
  accept(deviceId, id) {
    return this.transaction(() => {
      const c = this.get('SELECT * FROM commands WHERE id=? AND device_id=?', id, deviceId);
      if (!c) fail(404, 'Command not found');
      if (c.state === 'accepted') return c; // Repeated acknowledgement is harmless.
      if (c.state !== 'queued' || c.expires_at <= this.now()) fail(409, 'Command is no longer executable');
      this.run("UPDATE commands SET state='accepted',accepted_at=? WHERE id=?", this.now(), id);
      this.event(deviceId, 'feed.accepted', id, { portions: c.portions });
      return this.get('SELECT * FROM commands WHERE id=?', id);
    });
  }
  result(deviceId, id, data) {
    if (!data || !uuid(data.eventId) || !['completed', 'failed'].includes(data.outcome) ||
        typeof data.detail !== 'string' || data.detail.length > 200) fail(400, 'Invalid command result');
    return this.transaction(() => {
      const c = this.get('SELECT * FROM commands WHERE id=? AND device_id=?', id, deviceId);
      if (!c) fail(404, 'Command not found');
      const prior = this.get('SELECT * FROM events WHERE id=?', data.eventId);
      const payload = { detail: data.detail, portions: c.portions };
      if (prior) {
        if (prior.device_id !== deviceId || prior.command_id !== id || prior.type !== `feed.${data.outcome}` || prior.payload !== JSON.stringify(payload)) fail(409, 'Event ID conflict');
        return { ok: true };
      }
      if (!['accepted', 'uncertain'].includes(c.state)) fail(409, 'Command was not accepted or already finished');
      this.run('UPDATE commands SET state=? WHERE id=?', data.outcome, id);
      this.event(deviceId, `feed.${data.outcome}`, id, payload, data.eventId);
      return { ok: true };
    });
  }
  reconcile(deviceId, id, data) {
    if (data?.confirmed !== true || typeof data.note !== 'string' || !data.note.trim() || data.note.length > 200) fail(400, 'Confirm a physical check and provide a note');
    return this.transaction(() => {
      const c = this.get('SELECT * FROM commands WHERE id=? AND device_id=?', id, deviceId);
      if (!c || c.state !== 'uncertain') fail(409, 'Only uncertain commands can be reconciled');
      this.run("UPDATE commands SET state='reconciled' WHERE id=?", id);
      this.event(deviceId, 'feed.reconciled', id, { note: data.note });
      return { ok: true };
    });
  }
  maintenance() {
    this.transaction(() => {
      for (const c of this.all("SELECT * FROM commands WHERE state='queued' AND expires_at<=?", this.now())) {
        this.run("UPDATE commands SET state='expired' WHERE id=?", c.id);
        this.event(c.device_id, 'feed.expired', c.id, {});
      }
      for (const c of this.all("SELECT * FROM commands WHERE state='accepted' AND accepted_at<=?", this.now() - 120_000)) {
        this.run("UPDATE commands SET state='uncertain' WHERE id=?", c.id);
        this.event(c.device_id, 'feed.uncertain', c.id, {});
      }
      for (const d of this.all('SELECT * FROM devices WHERE last_seen IS NOT NULL AND last_seen<=? AND offline_notified=0', this.now() - 90_000)) {
        this.run('UPDATE devices SET offline_notified=1 WHERE id=?', d.id);
        this.event(d.id, 'device.offline', null, {});
      }
    });
  }
  snapshot(deviceId) {
    this.device(deviceId);
    return { commands: this.all('SELECT * FROM commands WHERE device_id=? ORDER BY created_at DESC,rowid DESC LIMIT 50', deviceId),
      events: this.all('SELECT * FROM events WHERE device_id=? ORDER BY created_at DESC,rowid DESC LIMIT 100', deviceId).map(e => ({ ...e, payload: JSON.parse(e.payload) })) };
  }
}
