#pragma once
// Pure decision logic (no Arduino calls) so it can be unit-tested on the host.
#include <stdint.h>

// ---------------------------------------------------------------- lid
// Inputs are millisecond timestamps of the last allowed / foreign chip read (0 = never).
enum class LidAction { NONE, OPEN, CLOSE };

struct LidPolicy {
  uint32_t graceMs;    // allowed chip lost for > graceMs before a foreign chip may close the lid
  uint32_t reopenMs;   // reopen once no foreign chip has been read for reopenMs
  LidAction decide(uint32_t now, uint32_t lastAllowed, uint32_t lastForeign) const {
    bool foreignRecent = lastForeign && (uint32_t)(now - lastForeign) < reopenMs;
    bool allowedRecent = lastAllowed && (uint32_t)(now - lastAllowed) < graceMs;
    if (foreignRecent && !allowedRecent) return LidAction::CLOSE;
    if (!foreignRecent) return LidAction::OPEN;
    return LidAction::NONE;      // both cats present: leave the lid where it is
  }
};

// ---------------------------------------------------------------- schedule
struct Slot { uint8_t hh, mm, portions; };

struct Schedule {
  static constexpr int MAX = 8;
  Slot slots[MAX];
  int n = 0;
  int lastFiredMinute = -1;      // minute-of-day already handled, so each slot fires once
  bool add(int hh, int mm, int portions, int maxPortions);
  // Parse "HH:MM N" (e.g. "7:30 4"). Returns false on bad input.
  bool addFromText(const char* s, int maxPortions);
  // Call with the local time; returns portions due this minute (0 if none / already fired).
  int due(int hh, int mm);
};
