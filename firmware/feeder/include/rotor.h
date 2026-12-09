#pragma once
#include <Arduino.h>
// Non-blocking half-step driver for the 28BYJ-48 via ULN2003, plus hall homing.
class Rotor {
 public:
  enum State { IDLE, HOMING, MOVING, FAULT };
  void begin(int in1, int in2, int in3, int in4, int hallPin);
  void update();                       // call every loop()
  bool home();                         // start homing
  bool dispense(int portions);         // start a move of N portions
  void stop();
  void setPaused(bool p) { paused_ = p; }   // used to never run with the servo
  void setStepsPerPortion(long s) { stepsPerPortion_ = s; }
  long stepsPerPortion() const { return stepsPerPortion_; }
  bool jog(long steps);                // raw move, for bring-up
  State state() const { return state_; }
  bool busy() const { return state_ == HOMING || state_ == MOVING; }
  bool homed() const { return homed_; }
  bool hallActive() const { return digitalRead(hall_) == LOW; }
  const char* stateName() const;
  const char* lastFault() const { return fault_; }
  long position() const { return pos_; }
 private:
  void stepOnce(int dir);
  void coilsOff();
  int pins_[4]; int hall_;
  int phase_ = 0;
  long pos_ = 0, remaining_ = 0, homeTravel_ = 0, sinceHall_ = 0;
  long stepsPerPortion_ = 0;
  bool homed_ = false, paused_ = false, lastHall_ = false;
  uint32_t lastStepUs_ = 0, periodUs_ = 2000;
  State state_ = IDLE;
  const char* fault_ = "";
};
