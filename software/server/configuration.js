import { fail } from './errors.js';
export function validChip(chip) {
  return typeof chip === 'string' && /^\d{15}$/.test(chip) && Number(chip.slice(0, 3)) > 0 &&
    BigInt(chip.slice(3)) > 0n && BigInt(chip.slice(3)) < (1n << 38n);
}
export function validateSettings(settings) {
  if (!settings || typeof settings !== 'object' || Array.isArray(settings)) fail(400, 'Settings are required');
  if (Object.keys(settings).some(k => !['timeZone', 'schedule', 'accessPolicy', 'cats'].includes(k))) fail(400, 'Unsupported setting');
  if (typeof settings.timeZone !== 'string' || settings.timeZone.length > 64) fail(400, 'Use a valid IANA time zone');
  try { new Intl.DateTimeFormat('en', { timeZone: settings.timeZone }); } catch { fail(400, 'Use a valid IANA time zone'); }
  if (!Array.isArray(settings.schedule) || settings.schedule.length > 8) fail(400, 'Use at most eight meals');
  const times = new Set();
  const schedule = settings.schedule.map(slot => {
    if (!slot || typeof slot.time !== 'string' || !/^([01]\d|2[0-3]):[0-5]\d$/.test(slot.time) || !Number.isInteger(slot.portions) || slot.portions < 1 || slot.portions > 16) fail(400, 'Each meal needs HH:MM and 1–16 portions');
    if (times.has(slot.time)) fail(400, 'Meal times must be unique');
    times.add(slot.time); return { time: slot.time, portions: slot.portions };
  }).sort((a, b) => a.time.localeCompare(b.time));
  if (!['allow_all', 'allow_list'].includes(settings.accessPolicy)) fail(400, 'Invalid access policy');
  if (!Array.isArray(settings.cats) || settings.cats.length > 8) fail(400, 'Use at most eight cats');
  const chips = new Set();
  const cats = settings.cats.map(cat => {
    if (!cat || typeof cat.name !== 'string' || !cat.name.trim() || cat.name.length > 40 ||
        !validChip(cat.chip)) fail(400, 'Each cat needs a name and a valid 15-digit ISO microchip number');
    if (chips.has(cat.chip)) fail(400, 'Microchip numbers must be unique');
    chips.add(cat.chip); return { name: cat.name.trim(), chip: cat.chip };
  });
  if (settings.accessPolicy === 'allow_list' && cats.length === 0) fail(400, 'Add at least one cat before restricting access');
  if (settings.accessPolicy === 'allow_all' && cats.length > 0) fail(400, 'Remove the cat list or choose restricted access');
  return { timeZone: settings.timeZone, schedule, accessPolicy: settings.accessPolicy, cats };
}
export const simulatorDefaults = () => ({ timeZone: 'America/Chicago',
  schedule: [{ time: '07:00', portions: 4 }, { time: '18:00', portions: 4 }], accessPolicy: 'allow_all', cats: [] });
