// Host unit tests for lid policy and schedule:  pio test -e native
#include <unity.h>
#include "policy.h"

static const LidPolicy P{1000, 5000};

void test_lid_open_when_nobody() { TEST_ASSERT_TRUE(P.decide(10000, 0, 0) == LidAction::OPEN); }
void test_lid_closes_for_foreign() { TEST_ASSERT_TRUE(P.decide(10000, 0, 9900) == LidAction::CLOSE); }
void test_lid_stays_if_allowed_recent() {
  // allowed cat read 500 ms ago, foreign just now: grace keeps the lid as is
  TEST_ASSERT_TRUE(P.decide(10000, 9500, 9990) == LidAction::NONE);
}
void test_lid_closes_after_grace() { TEST_ASSERT_TRUE(P.decide(10000, 8800, 9990) == LidAction::CLOSE); }
void test_lid_reopens_after_quiet() { TEST_ASSERT_TRUE(P.decide(20000, 0, 14000) == LidAction::OPEN); }
void test_lid_millis_wrap() {
  // millis() wrapped: foreign at 0xFFFFFF00, now = 0x100 (512 ms later) -> still closed
  TEST_ASSERT_TRUE(P.decide(0x100, 0, 0xFFFFFF00u) == LidAction::CLOSE);
}

void test_sched_fires_once_per_minute() {
  Schedule s; s.add(7, 0, 4, 16);
  TEST_ASSERT_EQUAL(0, s.due(6, 59));
  TEST_ASSERT_EQUAL(4, s.due(7, 0));
  TEST_ASSERT_EQUAL(0, s.due(7, 0));      // same minute again
  TEST_ASSERT_EQUAL(0, s.due(7, 1));
}
void test_sched_parse() {
  Schedule s;
  TEST_ASSERT_TRUE(s.addFromText("18:30 3", 16));
  TEST_ASSERT_TRUE(s.addFromText(" 7:05 40", 16));
  TEST_ASSERT_EQUAL(16, s.slots[1].portions);   // clamped
  TEST_ASSERT_FALSE(s.addFromText("25:00 1", 16));
  TEST_ASSERT_FALSE(s.addFromText("7:00", 16));
  TEST_ASSERT_FALSE(s.addFromText("7:00 2 x", 16));
  TEST_ASSERT_EQUAL(2, s.n);
}
void test_sched_full() {
  Schedule s; for (int i = 0; i < Schedule::MAX; i++) TEST_ASSERT_TRUE(s.add(i, 0, 1, 16));
  TEST_ASSERT_FALSE(s.add(23, 0, 1, 16));
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_lid_open_when_nobody); RUN_TEST(test_lid_closes_for_foreign); RUN_TEST(test_lid_stays_if_allowed_recent);
  RUN_TEST(test_lid_closes_after_grace); RUN_TEST(test_lid_reopens_after_quiet); RUN_TEST(test_lid_millis_wrap);
  RUN_TEST(test_sched_fires_once_per_minute); RUN_TEST(test_sched_parse); RUN_TEST(test_sched_full);
  return UNITY_END();
}
