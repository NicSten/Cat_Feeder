#pragma once
#include <stdint.h>
#include "config.h"

// RFID policy only; manual servo modes remain a separate bring-up control.
class CatAccess {
 public:
  void observe(bool allowed, uint32_t now) {
    if (allowed) { allowedSeen_ = true; lastAllowed_ = now; }
    else { foreignSeen_ = true; lastForeign_ = now; }
  }
  bool shouldClose(uint32_t now) const {
    const bool allowedRecent = allowedSeen_ && static_cast<uint32_t>(now - lastAllowed_) < LID_GRACE_MS;
    const bool foreignRecent = foreignSeen_ && static_cast<uint32_t>(now - lastForeign_) < LID_REOPEN_MS;
    // An authorized cat must be able to reopen a lid closed for a foreign tag.
    return foreignRecent && !allowedRecent;
  }
 private:
  bool allowedSeen_ = false, foreignSeen_ = false;
  uint32_t lastAllowed_ = 0, lastForeign_ = 0;
};
