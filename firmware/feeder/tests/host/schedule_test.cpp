#include "schedule.h"
#include <assert.h>
#include <stdio.h>
#include <stddef.h>
struct MealStore {
  int64_t saved = -1; bool fail = false; int writes = 0;
  int64_t getLong64(const char*, int64_t) { return saved; }
  size_t putLong64(const char*, int64_t value) { ++writes; if (fail) return 0; saved = value; return sizeof(value); }
};
int main() {
  ScheduleGate gate;
  assert(!gate.enter(1970, 0, 7, 0)); // no valid NTP sync
  assert(gate.enter(2026, 300, 1, 30));
  assert(!gate.enter(2026, 300, 1, 30));
  assert(gate.enter(2026, 300, 1, 59));
  assert(!gate.enter(2026, 300, 1, 0)); // DST fall-back
  assert(!gate.enter(2026, 300, 1, 30));
  assert(gate.enter(2026, 300, 2, 0));
  assert(gate.enter(2026, 301, 7, 0)); // same scheduled time next day
  assert(!gate.enter(2026, 300, 23, 59)); // backward date correction
  assert(gate.enter(2026, 364, 23, 59));
  assert(gate.enter(2027, 0, 7, 0));
  assert(!gate.enter(2027, 0, -1, 0));
  assert(!gate.enter(2027, 0, 24, 0));
  assert(!gate.enter(2027, 366, 0, 0));
  assert(!gate.enter(2027, 0, 0, 60));
  MealStore store;
  const int64_t meal = gate.minuteKey();
  assert(claimScheduledMinute(store, meal));
  ScheduleGate rebooted;
  assert(rebooted.enter(2027, 0, 7, 0));
  assert(!claimScheduledMinute(store, rebooted.minuteKey()) && store.writes == 1);
  assert(!claimScheduledMinute(store, meal - 1) && store.writes == 1);
  assert(rebooted.enter(2027, 0, 18, 0));
  store.fail = true; assert(!claimScheduledMinute(store, rebooted.minuteKey()));
  store.fail = false; assert(claimScheduledMinute(store, rebooted.minuteKey()));
  puts("Schedule: 20 regression cases passed");
}
