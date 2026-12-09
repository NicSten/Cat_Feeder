#pragma once
#include <stdint.h>

// One visit per forward local calendar minute during this boot. Clock rollback
// (including the repeated DST hour) cannot replay a scheduled feed. A forward
// jump visits only the current minute, never catches up missed meals.
class ScheduleGate {
 public:
  bool enter(int year, int dayOfYear, int hour, int minute) {
    if (year < 2020 || year > 9999 || dayOfYear < 0 || dayOfYear > 365 ||
        hour < 0 || hour > 23 || minute < 0 || minute > 59) return false;
    const int64_t key = (static_cast<int64_t>(year) * 366 + dayOfYear) * 1440 + hour * 60 + minute;
    if (key <= lastMinute_) return false;
    lastMinute_ = key;
    return true;
  }
  int64_t minuteKey() const { return lastMinute_; }
 private:
  int64_t lastMinute_ = -1;
};

// Commit the meal minute before queueing movement. A power loss may skip an
// interrupted meal, but rebooting must not intentionally replay it. Write only
// when a configured meal is due, not once per minute.
template <typename Store>
bool claimScheduledMinute(Store& store, int64_t minute) {
  if (minute < 0 || minute <= store.getLong64("lastmeal", -1)) return false;
  return store.putLong64("lastmeal", minute) == sizeof(minute);
}
