// All state is fictional, memory-only, and isolated from the real API.
function createDemo() {
  const id = '00000000-0000-4000-8000-000000000001';
  let condition = 'online', desiredRevision = 0, reportedRevision = 0, applyAt = 0;
  let reported = { timeZone: 'America/Chicago', schedule: [{ time: '07:00', portions: 4 }, { time: '18:00', portions: 4 }],
    accessPolicy: 'allow_list', cats: [{ name: 'Miso', chip: '985141000123456' }] };
  let desired = null;
  let scan = null;
  const commands = [], events = [];
  const copy = value => JSON.parse(JSON.stringify(value));
  function event(type, commandId, payload = {}) {
    events.unshift({ id: crypto.randomUUID(), device_id: id, type, command_id: commandId, payload, created_at: Date.now() });
  }
  function update() {
    if (scan && ['waiting', 'detected'].includes(scan.state) && scan.expires_at <= Date.now()) scan.state = 'expired';
    if (scan?.state === 'waiting' && condition === 'online' && Date.now() - scan.created_at >= 2000) {
      scan.state = 'detected'; scan.chip = '985141000654321'; scan.expires_at = Date.now() + 600_000;
    }
    for (const c of commands) {
      if (c.state === 'queued' && c.expires_at <= Date.now()) { c.state = 'expired'; event('feed.expired', c.id); }
      if (c.state === 'queued' && condition === 'online' && Date.now() - c.created_at >= 800) {
        c.state = 'accepted'; c.accepted_at = Date.now(); event('feed.accepted', c.id, { portions: c.portions });
      }
      if (c.state === 'accepted' && condition === 'fault') {
        c.state = 'failed'; event('feed.failed', c.id, { detail: 'Simulated rotor fault. No hardware moved.' });
      }
      if (c.state === 'accepted' && condition === 'online' && Date.now() - c.accepted_at >= 1800) {
        c.state = 'completed'; event('feed.completed', c.id, { portions: c.portions, detail: 'Demo motor cycle only. No food was dispensed.' });
      }
      if (c.state === 'accepted' && Date.now() - c.accepted_at >= 120_000) { c.state = 'uncertain'; event('feed.uncertain', c.id); }
    }
    if (applyAt && condition === 'online' && !commands.some(c => ['queued', 'accepted'].includes(c.state)) && Date.now() >= applyAt) {
      reported = copy(desired); reportedRevision = desiredRevision; applyAt = 0; event('settings.applied', null);
    }
  }
  const configuration = () => ({ desired: copy(desired), desiredRevision, reported: copy(reported), reportedRevision,
    synced: desired !== null && reportedRevision === desiredRevision });
  return {
    setCondition(value) {
      if (!['online', 'offline', 'fault'].includes(value)) return;
      if (value !== condition && value !== 'online') event(value === 'fault' ? 'device.fault' : 'device.offline', null, value === 'fault' ? { fault: 'Simulated rotor fault' } : {});
      condition = value; update();
    },
    async api(path, data, method) {
      update();
      if (path === '/devices' && method === 'GET') return { devices: [{ id, name: 'Kitchen feeder', simulated: true,
        online: condition !== 'offline', lastSeen: Date.now() - (condition === 'offline' ? 90_001 : 0), status: {
          rotor: condition === 'fault' ? 'fault' : commands.some(c => c.state === 'accepted') ? 'moving' : 'idle',
          lid: 'open', fault: condition === 'fault' ? 'Simulated rotor fault. Restore online to continue the demo.' : null, capabilities: { rfidScan: true } } }] };
      if (path === `/devices/${id}/scans`) {
        if (method === 'GET') return copy({ scan });
        if (method === 'POST') {
          if (scan && ['waiting', 'detected'].includes(scan.state)) return copy(scan);
          if (condition !== 'online' || commands.some(c => ['queued', 'accepted', 'uncertain'].includes(c.state))) fail(409, 'Wait until the demo feeder is online and idle.');
          if ((desired || reported).cats.length >= 8) fail(409, 'The feeder already has eight cats');
          scan = { id: crypto.randomUUID(), state: 'waiting', chip: null, created_at: Date.now(), expires_at: Date.now() + 60_000 };
          return copy(scan);
        }
      }
      if (scan && path === `/devices/${id}/scans/${scan.id}` && method === 'DELETE') {
        if (scan.state === 'saved') fail(409, 'This cat is already saved');
        scan.state = 'cancelled'; return copy(scan);
      }
      if (scan && path === `/devices/${id}/scans/${scan.id}/enroll` && method === 'POST') {
        if (scan.state !== 'detected') fail(409, 'Scan a cat before saving its name');
        if (data.baseRevision !== desiredRevision) fail(409, 'Settings changed; reload before saving.');
        const validated = validateSettings({ ...data.settings, accessPolicy: 'allow_list', cats: [...data.settings.cats, { name: data.name, chip: scan.chip }] });
        desired = validated; desiredRevision++; applyAt = Date.now() + 1000; scan.state = 'saved';
        event('settings.requested', null); return { scan: copy(scan), configuration: configuration() };
      }
      if (path === `/devices/${id}/history` && method === 'GET') return copy({ commands, events });
      if (path === `/devices/${id}/configuration`) {
        if (method === 'GET') return configuration();
        if (method === 'PUT') {
          if (data.baseRevision !== desiredRevision) fail(409, 'Settings changed; reload before saving.');
          const validated = validateSettings(data.settings);
          if (desired && JSON.stringify(desired) === JSON.stringify(validated)) return configuration();
          desired = validated; desiredRevision++; applyAt = Date.now() + 1000;
          event('settings.requested', null); return configuration();
        }
      }
      if (path === `/devices/${id}/commands` && method === 'POST') {
        const prior = commands.find(c => c.id === data.id);
        if (prior) { if (prior.portions !== data.portions) fail(409, 'Command ID conflict'); return copy(prior); }
        if (condition !== 'online') fail(409, 'Restore the demo feeder online before requesting a feed.');
        if (scan && ['waiting', 'detected'].includes(scan.state)) fail(409, 'Finish or cancel the cat scan first');
        if (!Number.isInteger(data.portions) || data.portions < 1 || data.portions > 16) fail(400, 'Choose 1–16 portions.');
        if (commands.some(c => ['queued', 'accepted', 'uncertain'].includes(c.state))) fail(409, 'A feed is pending.');
        const c = { id: data.id, portions: data.portions, state: 'queued', created_at: Date.now(), expires_at: Date.now() + 120_000, accepted_at: null };
        commands.unshift(c); event('feed.requested', c.id, { portions: c.portions }); return copy(c);
      }
      if (path.endsWith('/reconcile') && method === 'POST') {
        const c = commands.find(c => path === `/devices/${id}/commands/${c.id}/reconcile`);
        if (!c || c.state !== 'uncertain' || data.confirmed !== true || !data.note?.trim()) fail(400, 'Record a check of the simulated feeder.');
        c.state = 'reconciled'; event('feed.reconciled', c.id, { note: data.note }); return { ok: true };
      }
      if (path === '/release') return release;
      if (path === '/push/key') return { publicKey: null };
      fail(404, 'This action is not part of the demo.');
    },
  };
}
