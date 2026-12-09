// Release scope is a code-reviewed decision, never inferred from a test result.
// Later phases are intentionally unavailable until the owner explicitly unlocks them.
const deepFreeze = value => {
  for (const child of Object.values(value)) if (child && typeof child === 'object') deepFreeze(child);
  return Object.freeze(value);
};
// Deployment phases, shared with the firmware (firmware/feeder/include/phases.h) and
// docs/FEATURE_PHASES.md. Phases 1-4 together are the MVP. The app and this service
// are phase 4; they expose the device features that phases 1-3 put on the feeder.
export const release = deepFreeze({
  activePhase: 4,
  phases: [
    { id: 1, name: 'Core feeding', state: 'active' },
    { id: 2, name: 'Cat access', state: 'active' },
    { id: 3, name: 'Local web page', state: 'active' },
    { id: 4, name: 'Cloud app and notifications', state: 'active' },
    { id: 5, name: 'Other feeder capabilities', state: 'locked' },
    { id: 6, name: 'Unmet owner needs', state: 'locked' },
  ],
  features: [
    { id: 'feeding', phase: 1 }, { id: 'schedules', phase: 1 },
    { id: 'cat-access', phase: 2 },
    { id: 'setup', phase: 4 }, { id: 'status-history', phase: 4 },
    { id: 'fault-recovery', phase: 4 }, { id: 'notifications', phase: 4 },
  ],
});
export function featureEnabled(id) {
  const feature = release.features.find(f => f.id === id);
  return Boolean(feature && feature.phase <= release.activePhase &&
    ['active', 'validated'].includes(release.phases.find(p => p.id === feature.phase)?.state));
}
