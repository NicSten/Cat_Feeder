#pragma once

#include <ctype.h>
#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "config.h"

struct ScheduleSlot { uint8_t hh, mm, portions; };

inline bool validScheduleSlot(const ScheduleSlot& slot) {
  return slot.hh < 24 && slot.mm < 60 && slot.portions >= 1 &&
         slot.portions <= MAX_PORTIONS_PER_CMD;
}

// Parse a complete decimal argument. Never turn malformed input into movement.
inline bool parseNumber(const char*& text, long& value) {
  errno = 0;
  char* end;
  const long candidate = strtol(text, &end, 10);
  if (end == text || errno == ERANGE) return false;
  text = end;
  value = candidate;
  return true;
}

inline bool parseInteger(const char* text, long minimum, long maximum, long& value) {
  long candidate;
  if (!parseNumber(text, candidate)) return false;
  while (isspace(static_cast<unsigned char>(*text))) ++text;
  if (*text || candidate < minimum || candidate > maximum) return false;
  value = candidate;
  return true;
}

inline bool parseSchedule(const char* text, ScheduleSlot& slot) {
  if (strncmp(text, "add ", 4) != 0) return false;
  text += 4;
  long hh, mm, portions;
  if (!parseNumber(text, hh) || *text != ':') return false;
  ++text;
  if (!parseNumber(text, mm) || !isspace(static_cast<unsigned char>(*text))) return false;
  if (!parseInteger(text, 1, MAX_PORTIONS_PER_CMD, portions) ||
      hh < 0 || hh > 23 || mm < 0 || mm > 59) return false;
  slot = {static_cast<uint8_t>(hh), static_cast<uint8_t>(mm), static_cast<uint8_t>(portions)};
  return true;
}

// One command's worth of pending portions, in addition to any active move.
// Reject whole requests rather than silently reducing or accumulating them.
class FeedQueue {
 public:
  bool enqueue(int portions) {
    if (portions < 1 || portions > MAX_PORTIONS_PER_CMD - pending_) return false;
    pending_ += portions;
    return true;
  }
  int pending() const { return pending_; }
  bool consume(int portions) {
    if (portions < 1 || portions > pending_) return false;
    pending_ -= portions;
    return true;
  }
  int clear() { const int discarded = pending_; pending_ = 0; return discarded; }
 private:
  int pending_ = 0;
};
