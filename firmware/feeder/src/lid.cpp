#include "lid.h"
#include "config.h"

void Lid::begin(int pin) {
  pin_ = pin;
  openDeg_ = LID_OPEN_DEG; closedDeg_ = LID_CLOSED_DEG;
  ESP32PWM::allocateTimer(0);
  servo_.setPeriodHertz(50);
  // The servo's real position at boot is unknown: go to "open" once at full speed.
  pos_ = openDeg_; target_ = openDeg_;
  servo_.attach(pin_, 500, 2400); attached_ = true;
  servo_.write(openDeg_);
  doneMs_ = millis(); moving_ = true; lastMs_ = millis();
}

void Lid::open()  { target_ = openDeg_; }
void Lid::close() { target_ = closedDeg_; }
void Lid::setAngle(int deg) { target_ = constrain(deg, 0, 180); }

void Lid::update() {
  uint32_t now = millis();
  float dt = (now - lastMs_) / 1000.0f; lastMs_ = now;
  if ((int)roundf(pos_) != target_) {
    if (!attached_) { servo_.attach(pin_, 500, 2400); attached_ = true; }
    float step = LID_SPEED_DPS * dt;
    float err = target_ - pos_;
    pos_ += (fabsf(err) <= step) ? err : (err > 0 ? step : -step);
    servo_.write((int)roundf(pos_));
    moving_ = true; doneMs_ = now;
  } else if (moving_ && now - doneMs_ > SERVO_DETACH_MS) {
    servo_.detach(); attached_ = false; moving_ = false;   // no hum, no idle current
  }
}
