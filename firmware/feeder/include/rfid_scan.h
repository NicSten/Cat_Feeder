#pragma once
#include "fdxb.h"

// Capture only. Enrollment/name confirmation belongs to the owner/app flow.
class RfidScan {
 public:
  enum State { IDLE, WAITING, DETECTED, EXPIRED, CANCELLED };
  bool start(uint32_t now) {
    if (active(now)) return false;
    state_ = WAITING; started_ = now; return true;
  }
  void update(uint32_t now) {
    const uint32_t timeout = state_ == WAITING ? 60000u : 600000u;
    if ((state_ == WAITING || state_ == DETECTED) && static_cast<uint32_t>(now - started_) >= timeout) state_ = EXPIRED;
  }
  bool active(uint32_t now) { update(now); return state_ == WAITING || state_ == DETECTED; }
  bool observe(const FdxbTag& tag, uint32_t now) {
    update(now);
    if (state_ != WAITING || !tag.animal || tag.country == 0 || tag.country > 999 || tag.id == 0 || tag.id >= (1ULL << 38)) return false;
    tag_ = tag; state_ = DETECTED; started_ = now; return true;
  }
  void cancel() { state_ = CANCELLED; }
  State state() const { return state_; }
  const FdxbTag& tag() const { return tag_; }
 private:
  State state_ = IDLE;
  uint32_t started_ = 0;
  FdxbTag tag_{};
};
