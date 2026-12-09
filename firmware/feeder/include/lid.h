#pragma once
#include <Arduino.h>
#include <ESP32Servo.h>
// Lid servo with slow, rate-limited motion and auto-detach after each move.
class Lid {
 public:
  enum Mode { AUTO, FORCE_OPEN, FORCE_CLOSED, MANUAL };
  void begin(int pin);
  void update();
  void open();
  void close();
  void setAngle(int deg);              // bench calibration
  bool moving() const { return moving_; }
  bool isClosed() const { return target_ == closedDeg_; }
  Mode mode = AUTO;
 private:
  Servo servo_;
  int pin_;
  float pos_ = 0; int target_ = 0;
  int openDeg_ = 0, closedDeg_ = 0;
  bool moving_ = false, attached_ = false;
  uint32_t lastMs_ = 0, doneMs_ = 0;
};
