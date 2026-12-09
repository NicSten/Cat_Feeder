#pragma once
#include <stdint.h>
// Pins and tuning. Which features are compiled in is decided by phases.h.
// ---------------------------------------------------------------------------
// Pin map: must match drawing CF-E-001 (electronics/drawings)
// ---------------------------------------------------------------------------
constexpr int PIN_STEP_IN1 = 25;   // ULN2003 IN1 -> blue
constexpr int PIN_STEP_IN2 = 26;   // ULN2003 IN2 -> pink
constexpr int PIN_STEP_IN3 = 27;   // ULN2003 IN3 -> yellow
constexpr int PIN_STEP_IN4 = 33;   // ULN2003 IN4 -> orange
constexpr int PIN_SERVO    = 13;   // MG90S signal (via 220R)
constexpr int PIN_HALL     = 32;   // A3144 out, 10k pull-up to 3V3, LOW = magnet
constexpr int PIN_RFID_RX  = 16;   // FDX-B reader TX (via BAT54 + 10k pull-up)
constexpr int PIN_RFID_TX  = 17;   // unused (reader is TX-only)
constexpr int PIN_BUTTON   = 4;    // feed button to GND, internal pull-up
constexpr int PIN_LED      = 23;   // status LED via 330R
constexpr int PIN_LIGHTBAR = 18;   // WS2812B data (hood light bar) via 330R

// ---------------------------------------------------------------------------
// Rotor / portioning
// 28BYJ-48: 64 half-steps per motor rev x 63.684 gearbox = ~4076 half-steps
// per output rev (often quoted as 4096). Rotor has 6 pockets: 60 deg = 1 portion.
// Tune STEPS_PER_PORTION after weighing 32 portions (see manual, calibration).
// ---------------------------------------------------------------------------
constexpr long  HALFSTEPS_PER_REV   = 4076;
constexpr int   POCKETS             = 6;
constexpr long  DEFAULT_STEPS_PER_PORTION = HALFSTEPS_PER_REV / POCKETS;  // 679
constexpr float STEP_RATE_HZ        = 500.0f;  // half-steps/s (~7.4 rpm). Max ~800 at 5 V
constexpr int   ROTOR_DIR           = +1;      // flip to -1 if the rotor turns the wrong way
constexpr long  HOME_OFFSET_STEPS   = 0;       // steps from hall edge to "pocket aligned"
constexpr long  HOME_TIMEOUT_STEPS  = HALFSTEPS_PER_REV * 2;
constexpr int   MAX_PORTIONS_PER_CMD = 16;     // 1/2 cup

// ---------------------------------------------------------------------------
// Lid servo (angles are servo degrees; set them on the bench first)
// ---------------------------------------------------------------------------
constexpr int   LID_OPEN_DEG    = 20;
constexpr int   LID_CLOSED_DEG  = 88;      // lid rotates 68 deg
constexpr float LID_SPEED_DPS   = 40.0f;   // slow close = pinch safety
constexpr unsigned long LID_GRACE_MS   = 1000;  // allowed tag lost > 1 s before closing
constexpr unsigned long LID_REOPEN_MS  = 5000;  // reopen after no foreign tag for 5 s
constexpr unsigned long SERVO_DETACH_MS = 800;  // stop driving the servo after a move

// ---------------------------------------------------------------------------
// Time / schedule
// ---------------------------------------------------------------------------
constexpr const char* TZ_INFO = "CST6CDT,M3.2.0,M11.1.0";   // America/Chicago
constexpr const char* NTP_1 = "pool.ntp.org";
constexpr const char* NTP_2 = "time.nist.gov";
constexpr int MAX_SCHEDULE = 8;
constexpr int MAX_TAGS     = 8;

// ---------------------------------------------------------------------------
// RFID noise guard: drop reader frames while the stepper runs (its switching can
// corrupt 134 kHz reads). The lid keeps its last state meanwhile.
// ---------------------------------------------------------------------------
constexpr bool RFID_IGNORE_WHILE_MOVING = true;

// Web page on http://catfeeder.local (home LAN only, no login)
constexpr const char* HOSTNAME = "catfeeder";

// Front light bar (WS2812B behind the hood slot). Set LIGHTBAR_PIXELS to 0 if not fitted.
#define LIGHTBAR_PIXELS 2                       // a macro so phases.h can test it with #if
constexpr uint8_t LIGHTBAR_BRIGHTNESS = 40;     // of 255; keep it gentle for cats at night
