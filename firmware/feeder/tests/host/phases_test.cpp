// Compiled once per phase by run.sh (-DFEEDER_PHASE=N, optional -DFEEDER_NO_WIFI).
// Checks that each phase turns on exactly the features documented in phases.h.
#include "phases.h"
#include "config.h"
#include <assert.h>
#include <stdio.h>
int main() {
  static_assert(FEATURE_FEEDING == 1, "feeding is always on");
  static_assert(FEATURE_CLOUD == 0, "phase 4 firmware does not exist yet");
  static_assert(FEATURE_CAT_ACCESS == (FEEDER_PHASE >= 2), "cat access starts in phase 2");
#if defined(FEEDER_NO_WIFI)
  static_assert(!FEATURE_WIFI && !FEATURE_SCHEDULE && !FEATURE_WEB, "bench build has no Wi-Fi features");
#else
  static_assert(FEATURE_WIFI && FEATURE_SCHEDULE, "schedule is phase 1 with Wi-Fi");
  static_assert(FEATURE_WEB == (FEEDER_PHASE >= 3), "web page starts in phase 3");
#endif
  static_assert(FEATURE_LIGHTBAR == (LIGHTBAR_PIXELS > 0), "light bar follows LIGHTBAR_PIXELS");
  assert(phaseName(FEEDER_PHASE)[0] != '?');
#if defined(FEEDER_NO_WIFI)
  printf("Phase %d (%s, no Wi-Fi): feature flags OK\n", FEEDER_PHASE, phaseName(FEEDER_PHASE));
#else
  printf("Phase %d (%s): feature flags OK\n", FEEDER_PHASE, phaseName(FEEDER_PHASE));
#endif
}
