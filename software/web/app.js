const $ = id => document.getElementById(id);
const demo = globalThis.catFeederDemo || null;
let owner = demo ? 'demo' : sessionStorage.getItem('owner') || '';
let selected = null, current = null, latest = null, connected = false, loading = false, submitting = false;
let requestId = null, feedbackCommandId = null;
let settingsSnapshot = null, settingsDevice = null, settingsDirty = false, settingsSaving = false;
let settingsFeedbackRevision = null;
let scanSession = null, scanBusy = false, renderedScanId = null;
const labels = { 'feed.requested': 'Feed requested', 'feed.accepted': 'Feeder accepted request', 'feed.completed': 'Motor cycle completed', 'feed.failed': 'Feed failed', 'feed.expired': 'Request expired', 'feed.uncertain': 'Feed outcome uncertain', 'feed.reconciled': 'Feeder checked', 'device.fault': 'Device fault', 'device.offline': 'Feeder went offline' };
const message = text => { $('message').textContent = text; };
Object.assign(labels, { 'settings.requested': 'Settings saved', 'settings.applied': 'Device acknowledged settings' });
async function api(path, data, method = data === undefined ? 'GET' : 'POST') {
  if (demo) return demo.api(path, data, method);
  const response = await fetch(`/api${path}`, { method, headers: { Authorization: `Bearer ${owner}`, ...(data === undefined ? {} : { 'Content-Type': 'application/json' }) },
    body: data === undefined ? undefined : JSON.stringify(data), signal: AbortSignal.timeout(10_000) });
  const result = await response.json();
  if (!response.ok) { const error = new Error(result.error || 'Request failed'); error.status = response.status; throw error; }
  return result;
}
function locked() {
  return !connected || !current?.online || Boolean(current?.status.fault) || submitting || scanBusy || ['waiting', 'detected'].includes(scanSession?.state) || ['queued', 'accepted', 'uncertain'].includes(latest?.state);
}
function updateButton() { $('feed-button').disabled = locked(); }
function showLogin() {
  $('login').hidden = false; $('dashboard').hidden = true; $('logout').hidden = true;
}
function showDashboard() {
  $('login').hidden = true; $('dashboard').hidden = false; $('logout').hidden = false;
}
function renderHistory(events) {
  $('history').replaceChildren(); $('no-history').hidden = events.length > 0;
  for (const event of events) {
    const li = document.createElement('li'), detail = document.createElement('div'), time = document.createElement('time');
    detail.textContent = labels[event.type] || event.type;
    const small = document.createElement('small');
    small.textContent = event.payload.detail || event.payload.fault || event.payload.note ||
      (event.payload.portions ? `${event.payload.portions} portion(s) · ${(event.payload.portions / 32).toFixed(3)} cup nominal` : '');
    detail.append(small); time.dateTime = new Date(event.created_at).toISOString();
    time.textContent = new Date(event.created_at).toLocaleString([], { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    li.append(detail, time); $('history').append(li);
  }
}
async function refresh() {
  if (!owner || loading) return;
  loading = true;
  try {
    const { devices } = await api('/devices');
    if (!owner) return;
    connected = true; showDashboard();
    if (!devices.some(d => d.id === selected)) selected = devices[0]?.id || null;
    $('devices').replaceChildren();
    for (const d of devices) {
      const button = document.createElement('button'); button.textContent = d.name;
      button.className = d.id === selected ? 'selected' : '';
      button.onclick = () => {
        if ((settingsDirty || settingsSaving || scanBusy || ['waiting', 'detected'].includes(scanSession?.state)) && selected !== d.id) { message('Save or cancel your setup before switching feeders.'); return; }
        selected = d.id; requestId = null; refresh();
      };
      $('devices').append(button);
    }
    current = devices.find(d => d.id === selected) || null;
    $('empty').hidden = Boolean(current); $('device-content').hidden = !current;
    $('device-name').textContent = current?.name || 'Your feeders';
    $('connection').textContent = current ? (current.online ? '● Connected' : '○ Offline') : 'No feeders';
    $('connection').className = `badge ${current?.online ? '' : 'offline'}`;
    if (!current) return;
    const id = current.id;
    const [history, configuration, scans] = await Promise.all([api(`/devices/${id}/history`), api(`/devices/${id}/configuration`), api(`/devices/${id}/scans`)]);
    if (selected !== id || !owner) return;
    $('subtitle').textContent = current.simulated ? 'A safe place to test your feeding routine.' : 'A little more peace of mind, wherever you are.';
    $('simulation').hidden = !current.simulated;
    $('online').textContent = current.online ? 'Online' : 'Offline';
    $('last-seen').textContent = current.lastSeen ? `Last seen ${new Date(current.lastSeen).toLocaleTimeString()}` : 'No heartbeat yet';
    $('rotor').textContent = current.status.rotor || 'Unknown'; $('lid').textContent = current.status.lid || 'Unknown';
    $('fault').hidden = !current.status.fault; $('fault').textContent = current.status.fault || '';
    latest = history.commands[0] || null;
    if (history.commands.some(c => c.id === requestId)) requestId = null;
    if (latest?.id === feedbackCommandId && !['queued', 'accepted'].includes(latest.state)) {
      message(''); feedbackCommandId = null;
    }
    $('command-state').textContent = latest ? latest.state.charAt(0).toUpperCase() + latest.state.slice(1) : 'Nothing pending';
    const descriptions = { queued: 'Waiting for the feeder to accept. Expires after two minutes.', accepted: 'Accepted by the feeder. Waiting for its motor-cycle result.', completed: 'The feeder reported its motor cycle completed. Food volume is not measured.', failed: 'The feeder reported a failure. Check the activity log.', expired: 'The feeder did not accept in time. This request will not execute.', uncertain: 'No result received. Do not assume this feed succeeded or retry it.', reconciled: 'The feeder was checked. This command will not execute again.' };
    $('command-detail').textContent = latest ? `${latest.portions} portion(s). ${descriptions[latest.state] || ''}` : 'Your next feeding request will appear here.';
    $('reconcile').hidden = latest?.state !== 'uncertain';
    renderHistory(history.events);
    renderSettings(configuration, id);
    if (!scanBusy) renderScan(scans.scan);
  } catch (error) {
    connected = false;
    if (error.status === 401) { owner = ''; sessionStorage.removeItem('owner'); showLogin(); }
    $('connection').textContent = 'Connection lost'; $('connection').className = 'badge offline';
    message(error.message);
  } finally { loading = false; updateButton(); }
}
$('login-form').onsubmit = async event => { event.preventDefault(); owner = $('owner-token').value.trim(); $('owner-token').value = ''; sessionStorage.setItem('owner', owner); message(''); await refresh(); await pushState(); };
$('logout').onclick = () => {
  if (demo) { location.reload(); return; }
  owner = ''; selected = null; current = null; latest = null; requestId = null; settingsSnapshot = null; settingsDevice = null; settingsDirty = false; scanSession = null; renderedScanId = null; sessionStorage.removeItem('owner'); showLogin(); message('');
};
$('less').onclick = () => { $('portions').value = Math.max(1, Number($('portions').value) - 1); volume(); };
$('more').onclick = () => { $('portions').value = Math.min(16, Number($('portions').value) + 1); volume(); };
function volume() { requestId = null; const n = Number($('portions').value); $('volume').textContent = `About ${(n * 7.393).toFixed(1)} mL · ${n}/32 cup`; }
$('portions').oninput = volume;
$('feed-form').onsubmit = async event => {
  event.preventDefault(); if (locked()) return;
  const portions = Number($('portions').value);
  if (!Number.isInteger(portions) || portions < 1 || portions > 16) { message('Choose 1–16 portions.'); return; }
  requestId ||= crypto.randomUUID(); submitting = true; updateButton();
  try {
    await api(`/devices/${selected}/commands`, { id: requestId, portions }); feedbackCommandId = requestId; requestId = null;
    message('Feed requested. Waiting for the feeder to accept.');
  } catch (error) { message(error.message); }
  finally { submitting = false; await refresh(); }
};
$('resolve').onclick = async () => {
  if (latest?.state !== 'uncertain') return;
  const note = $('reconcile-note').value.trim();
  if (!note) { message('Describe the physical check before clearing this request.'); return; }
  try { await api(`/devices/${selected}/commands/${latest.id}/reconcile`, { confirmed: true, note }); $('reconcile-note').value = ''; message('Feeder check recorded.'); await refresh(); }
  catch (error) { message(error.message); }
};
function keyBytes(text) { return Uint8Array.from(atob(text.replaceAll('-', '+').replaceAll('_', '/')), c => c.charCodeAt(0)); }
function updateSettingsControls() {
  $('add-meal').disabled = $('meal-rows').children.length >= 8;
  $('add-cat').disabled = $('cat-rows').children.length >= 8 || $('access-policy').value === 'allow_all';
  $('cat-rows').hidden = $('access-policy').value === 'allow_all';
  // Hidden cat fields must not block saving an all-cats policy.
  for (const input of $('cat-rows').querySelectorAll('input')) input.disabled = $('access-policy').value === 'allow_all';
}
function markSettingsDirty() { settingsDirty = true; updateSettingsControls(); }
function addSettingsRow(kind, values = {}) {
  const row = document.createElement('div'); row.className = 'settings-row';
  const fields = kind === 'meal' ? [['time', 'Meal time', 'time'], ['portions', 'Portions per meal', 'number']] : [['name', 'Cat name', 'text'], ['chip', 'Microchip number', 'text']];
  for (const [key, title, type] of fields) {
    const label = document.createElement('label'), input = document.createElement('input');
    label.textContent = title; input.type = type; input.dataset.key = key; input.required = true;
    input.value = values[key] ?? (key === 'portions' ? 1 : '');
    if (key === 'portions') { input.min = 1; input.max = 16; input.step = 1; }
    if (key === 'name') input.maxLength = 40;
    if (key === 'chip') { input.pattern = '[0-9]{15}'; input.maxLength = 15; input.inputMode = 'numeric'; }
    label.append(input); row.append(label);
  }
  const remove = document.createElement('button'); remove.type = 'button'; remove.className = 'secondary'; remove.textContent = 'Remove';
  remove.setAttribute('aria-label', kind === 'meal' ? 'Remove meal' : 'Remove cat');
  remove.onclick = () => { row.remove(); markSettingsDirty(); }; row.append(remove);
  $(kind === 'meal' ? 'meal-rows' : 'cat-rows').append(row); updateSettingsControls();
}
function renderSettings(data, id) {
  if (data.synced && data.desiredRevision === settingsFeedbackRevision) { message(''); settingsFeedbackRevision = null; }
  const changedDevice = settingsDevice !== id;
  if (changedDevice) { settingsDirty = false; settingsDevice = id; }
  const known = data.desired || data.reported;
  $('settings-fields').disabled = !known || settingsSaving;
  $('settings-sync').textContent = !data.reported ? 'Waiting for device settings' : data.desired ? (data.synced ? 'Applied on device' : 'Saved · awaiting device') : 'Device settings received';
  $('settings-help').textContent = !known ? 'The feeder must report its current settings before you can edit them.' :
    current?.simulated ? 'Simulator settings are stored and acknowledged locally. This does not validate physical feeding or RFID access.' : 'Save a change, then wait for the feeder to acknowledge it. Offline devices keep their last applied settings.';
  if (settingsDirty || settingsSaving) {
    if (data.desiredRevision !== settingsSnapshot?.desiredRevision) $('settings-sync').textContent = 'Changed elsewhere · reload before saving';
    return;
  }
  if (!changedDevice && JSON.stringify(settingsSnapshot) === JSON.stringify(data)) return;
  settingsSnapshot = data;
  $('meal-rows').replaceChildren(); $('cat-rows').replaceChildren();
  if (!known) { $('time-zone').value = ''; return; }
  $('time-zone').value = known.timeZone; $('access-policy').value = known.accessPolicy;
  for (const slot of known.schedule) addSettingsRow('meal', slot);
  for (const cat of known.cats) addSettingsRow('cat', cat);
  updateSettingsControls();
}
function readSettingsDraft() {
  const collect = parent => [...$(parent).children].map(row => Object.fromEntries([...row.querySelectorAll('input')].map(input => [input.dataset.key, input.dataset.key === 'portions' ? Number(input.value) : input.value.trim()])));
  return { timeZone: $('time-zone').value.trim(), schedule: collect('meal-rows'), accessPolicy: $('access-policy').value,
    cats: $('access-policy').value === 'allow_all' ? [] : collect('cat-rows') };
}
function renderScan(scan = scanSession) {
  scanSession = scan;
  const active = ['waiting', 'detected'].includes(scan?.state);
  const cats = readSettingsDraft().cats;
  const existing = scan?.chip && cats.find(cat => cat.chip === scan.chip);
  const supported = current?.status.capabilities?.rfidScan === true;
  $('scan-cat').disabled = scanBusy || active || !supported || !connected || !current?.online || Boolean(current?.status.fault) || current?.status.rotor !== 'idle' || cats.length >= 8 || ['queued', 'accepted', 'uncertain'].includes(latest?.state);
  $('save-settings').disabled = active || scanBusy;
  $('cancel-scan').hidden = !active; $('cancel-scan').disabled = scanBusy;
  $('scan-naming').hidden = scan?.state !== 'detected' || Boolean(existing);
  $('save-scanned-cat').disabled = scanBusy;
  if (renderedScanId !== scan?.id) { $('scan-name').value = ''; renderedScanId = scan?.id || null; }
  const states = { waiting: 'Scanning… let one cat put its head in the feeder opening. Waiting up to 60 seconds.',
    detected: existing ? `This chip is already listed as ${existing.name}. Cancel to scan another cat.` : 'Chip detected. You can let the cat move away, then enter its name.',
    cancelled: 'Scan cancelled. No cat was added.', expired: 'Scan expired. Tap Scan cat to try again.', saved: 'Cat saved. Check the settings acknowledgement below.' };
  $('scan-status').textContent = !supported ? 'Scanning will be available when the connected feeder reports RFID scan support.' :
    states[scan?.state] || (current?.simulated ? 'Demo scan: a fictional sample chip will appear after you tap Scan cat.' : 'The feeder’s RFID reader detects the chip; your phone does not scan it.');
  $('scan-chip').textContent = scan?.chip ? `Detected microchip: ${scan.chip}` : '';
  updateButton();
}
$('scan-cat').onclick = async () => {
  scanBusy = true; renderScan();
  try { renderScan(await api(`/devices/${selected}/scans`, {})); message(''); }
  catch (error) { message(error.message); }
  finally { scanBusy = false; renderScan(); }
};
$('cancel-scan').onclick = async () => {
  if (!scanSession) return;
  scanBusy = true; renderScan();
  try { renderScan(await api(`/devices/${selected}/scans/${scanSession.id}`, undefined, 'DELETE')); }
  catch (error) { message(error.message); }
  finally { scanBusy = false; renderScan(); }
};
$('save-scanned-cat').onclick = async () => {
  const name = $('scan-name').value.trim();
  if (!name) { message('Enter your cat’s name.'); $('scan-name').focus(); return; }
  if (scanSession?.state !== 'detected' || !$('settings-form').reportValidity()) return;
  scanBusy = true; settingsSaving = true; $('settings-fields').disabled = true;
  try {
    const result = await api(`/devices/${selected}/scans/${scanSession.id}/enroll`, { name, baseRevision: settingsSnapshot.desiredRevision, settings: readSettingsDraft() });
    settingsDirty = false; settingsSaving = false; settingsFeedbackRevision = result.configuration.desiredRevision;
    renderSettings(result.configuration, selected); renderScan(result.scan); message('Cat saved. Waiting for the feeder to apply its settings.');
  } catch (error) { message(error.message); }
  finally { scanBusy = false; settingsSaving = false; $('settings-fields').disabled = !settingsSnapshot?.reported; renderScan(); }
};
$('scan-name').onkeydown = event => { if (event.key === 'Enter') { event.preventDefault(); $('save-scanned-cat').click(); } };
$('settings-form').oninput = event => { if (event.target.id !== 'scan-name') markSettingsDirty(); };
$('access-policy').onchange = markSettingsDirty;
$('add-meal').onclick = () => { addSettingsRow('meal'); markSettingsDirty(); };
$('add-cat').onclick = () => { addSettingsRow('cat'); markSettingsDirty(); };
$('reload-settings').onclick = async () => {
  try { const data = await api(`/devices/${selected}/configuration`); settingsDirty = false; renderSettings(data, selected); message('Settings reloaded.'); }
  catch (error) { message(error.message); }
};
$('settings-form').onsubmit = async event => {
  event.preventDefault(); if (!settingsSnapshot || settingsSaving || scanBusy || ['waiting', 'detected'].includes(scanSession?.state)) return;
  const data = { baseRevision: settingsSnapshot.desiredRevision, settings: readSettingsDraft() };
  settingsSaving = true; $('settings-fields').disabled = true;
  try {
    const result = await api(`/devices/${selected}/configuration`, data, 'PUT');
    settingsFeedbackRevision = result.synced ? null : result.desiredRevision;
    settingsSaving = false; settingsDirty = false; renderSettings(result, selected);
    message(result.synced ? '' : 'Settings saved. Waiting for the device acknowledgement.');
  } catch (error) { message(error.message); }
  finally { settingsSaving = false; $('settings-fields').disabled = !settingsSnapshot?.reported; }
};
let registration;
async function pushState() {
  if (!owner) return;
  if (demo) { $('push-status').textContent = 'Demo only. No real notifications are sent.'; $('push').disabled = true; return; }
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !window.isSecureContext) {
    $('push-status').textContent = 'Web push needs a supported browser and HTTPS (or localhost).'; $('push').disabled = true; return;
  }
  try {
    registration = await navigator.serviceWorker.register('/sw.js');
    const sub = await registration.pushManager.getSubscription();
    const { publicKey } = await api('/push/key');
    $('push').disabled = !publicKey;
    $('push').textContent = sub ? 'Disable notifications' : 'Enable notifications';
    $('push-status').textContent = !publicKey ? 'Push service is not configured on this server yet.' : sub ? 'Enabled for this browser. Delivery depends on your browser and network.' : 'Feed outcomes, faults and offline alerts. Off until you enable them.';
    if (sub && publicKey) await api('/push/subscriptions', sub.toJSON());
  } catch (error) { $('push-status').textContent = error.message; }
}
$('push').onclick = async () => {
  $('push').disabled = true;
  try {
    registration = await navigator.serviceWorker.ready;
    let sub = await registration.pushManager.getSubscription();
    if (sub) {
      const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(sub.endpoint));
      const id = [...new Uint8Array(digest)].map(n => n.toString(16).padStart(2, '0')).join('');
      await api(`/push/subscriptions/${id}`, undefined, 'DELETE');
      if (!await sub.unsubscribe()) throw new Error('Browser could not remove the subscription');
    } else {
      const permission = await Notification.requestPermission();
      if (permission !== 'granted') throw new Error('Notifications were not permitted. You can change this in browser settings.');
      const { publicKey } = await api('/push/key');
      sub = await registration.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(publicKey) });
      await api('/push/subscriptions', sub.toJSON());
    }
    message(''); await pushState();
  } catch (error) { message(error.message); }
  finally { $('push').disabled = false; }
};
if (demo) {
  $('logout').textContent = 'Reset demo';
  $('demo-condition').onchange = event => { demo.setCondition(event.target.value); refresh(); };
}
if (owner) { await refresh(); await pushState(); } else showLogin();
setInterval(refresh, 3000);
