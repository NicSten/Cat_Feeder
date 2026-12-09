#include "rotor.h"
#include "config.h"

// Half-step sequence for IN1..IN4 (blue, pink, yellow, orange)
static const uint8_t SEQ[8] = {0b1000, 0b1100, 0b0100, 0b0110, 0b0010, 0b0011, 0b0001, 0b1001};

void Rotor::begin(int in1, int in2, int in3, int in4, int hallPin) {
  pins_[0] = in1; pins_[1] = in2; pins_[2] = in3; pins_[3] = in4; hall_ = hallPin;
  for (int p : pins_) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  pinMode(hall_, INPUT);               // external 10k pull-up to 3V3
  stepsPerPortion_ = DEFAULT_STEPS_PER_PORTION;
  periodUs_ = (uint32_t)(1e6f / STEP_RATE_HZ);
  lastHall_ = hallActive();
}

void Rotor::stepOnce(int dir) {
  phase_ = (phase_ + (dir > 0 ? 1 : 7)) & 7;
  for (int i = 0; i < 4; i++) digitalWrite(pins_[i], (SEQ[phase_] >> (3 - i)) & 1);
  pos_ += dir;
}

void Rotor::coilsOff() { for (int p : pins_) digitalWrite(p, LOW); }   // 28BYJ holds by gearbox friction

void Rotor::setPaused(bool paused) {
  if (paused && !paused_) coilsOff();  // Pausing steps alone leaves motor current on.
  paused_ = paused;
}

bool Rotor::home() {
  if (busy()) return false;
  state_ = HOMING; homeTravel_ = 0; homed_ = false; fault_ = "";
  lastHall_ = hallActive();
  return true;
}

bool Rotor::dispense(int portions) {
  if (busy() || portions <= 0) return false;
  if (!homed_) { fault_ = "not homed"; return false; }
  remaining_ = (long)portions * stepsPerPortion_;
  state_ = MOVING; fault_ = "";
  return true;
}

bool Rotor::jog(long steps) {
  if (busy() || steps == 0) return false;
  remaining_ = steps; state_ = MOVING;
  return true;
}

void Rotor::stop() { remaining_ = 0; state_ = IDLE; coilsOff(); }

void Rotor::update() {
  if (!busy() || paused_) return;
  uint32_t now = micros();
  if (now - lastStepUs_ < periodUs_) return;
  lastStepUs_ = now;

  if (state_ == HOMING) {
    bool h = hallActive();
    if (h && !lastHall_) {             // falling edge on the output = magnet arrives
      remaining_ = HOME_OFFSET_STEPS;
      homed_ = true; sinceHall_ = 0;
      state_ = remaining_ ? MOVING : IDLE;
      if (state_ == IDLE) { coilsOff(); pos_ = 0; }
      lastHall_ = h;
      return;
    }
    lastHall_ = h;
    stepOnce(ROTOR_DIR);
    if (++homeTravel_ > HOME_TIMEOUT_STEPS) {
      state_ = FAULT; fault_ = "home timeout: no hall edge in 2 revs (jam, magnet or wiring)";
      coilsOff();
    }
    return;
  }

  // MOVING
  int dir = remaining_ > 0 ? 1 : -1;
  stepOnce(dir * ROTOR_DIR);
  remaining_ -= dir;

  // Jam watchdog: when turning forward we must see the hall flag about once per rev.
  bool h = hallActive();
  if (h && !lastHall_) sinceHall_ = 0; else sinceHall_++;
  lastHall_ = h;
  if (homed_ && dir > 0 && sinceHall_ > HALFSTEPS_PER_REV + HALFSTEPS_PER_REV / 4) {
    state_ = FAULT; fault_ = "jam? no hall edge for 1.25 revs"; remaining_ = 0; homed_ = false;
    coilsOff();
    return;
  }
  if (remaining_ == 0) { state_ = IDLE; coilsOff(); }
}

const char* Rotor::stateName() const {
  switch (state_) { case IDLE: return "idle"; case HOMING: return "homing"; case MOVING: return "moving"; default: return "FAULT"; }
}
