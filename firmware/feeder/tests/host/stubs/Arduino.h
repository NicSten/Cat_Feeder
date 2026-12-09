#pragma once
#include <stdint.h>
constexpr int LOW = 0, HIGH = 1, INPUT = 0, OUTPUT = 1;
inline int* fakePins() { static int pins[64] = {}; return pins; }
inline uint32_t& fakeTime() { static uint32_t now = 0; return now; }
inline void pinMode(int, int) {}
inline void digitalWrite(int pin, int value) { fakePins()[pin] = value; }
inline int digitalRead(int pin) { return fakePins()[pin]; }
inline uint32_t micros() { return fakeTime(); }
