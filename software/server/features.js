// Release scope is a code-reviewed decision, never inferred from a test result.
// Later phases are intentionally unavailable until the owner explicitly unlocks them.
const deepFreeze = value => {
  for (const child of Object.values(value)) if (child && typeof child === 'object') deepFreeze(child);
  return Object.freeze(value);
};
export const release = deepFreeze({
  activePhase: 1,
  phases: [
    { id: 1, name: 'Minimum viable feeder', state: 'active' },
    { id: 2, name: 'Other feeder capabilities', state: 'locked' },
    { id: 3, name: 'Unmet owner needs', state: 'locked' },
  ],
  features: [
    { id: 'feeding', phase: 1 }, { id: 'schedules', phase: 1 },
    { id: 'cat-access', phase: 1 }, { id: 'status-history', phase: 1 },
    { id: 'fault-recovery', phase: 1 }, { id: 'notifications', phase: 1 }, { id: 'setup', phase: 1 },
  ],
});
export function featureEnabled(id) {
  const feature = release.features.find(f => f.id === id);
  return Boolean(feature && feature.phase <= release.activePhase &&
    ['active', 'validated'].includes(release.phases.find(p => p.id === feature.phase)?.state));
}
