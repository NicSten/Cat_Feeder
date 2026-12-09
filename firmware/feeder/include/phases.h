#pragma once
// ===========================================================================
// Deployment phases
//
// The feeder is brought up and released in phases. Each phase adds hardware and
// features on top of the previous one, so a phase-1 board (no reader, no servo)
// runs phase-1 firmware without errors and nothing from a later phase is
// compiled in. Pick the phase with a PlatformIO env (pio run -e phase2) or with
// -DFEEDER_PHASE=N. Keep this table in sync with docs/FEATURE_PHASES.md.
//
//   Phase 1  Core feeding      rotor homing + portions, FEED button, status LED,
//                              serial console + calibration, NTP meal schedule,
//                              front light bar (optional, LIGHTBAR_PIXELS = 0 if absent)
//   Phase 2  Cat access        FDX-B microchip reader, allow-list, lid servo
//   Phase 3  Local web page    http://catfeeder.local status + controls (home LAN)
//   Phase 4  Cloud app         ESP32 <-> software/ service link (not written yet;
//                              the service, app and simulator live in software/)
//   Phase 5+ Locked            research-gated features; Nic unlocks each phase
//
// FEEDER_NO_WIFI (bench build) turns off everything that needs Wi-Fi: the
// schedule (no clock) and the web page. Button and console still work.
// ===========================================================================

#ifndef FEEDER_PHASE
#define FEEDER_PHASE 3            // highest phase that is ready to flash today
#endif

#define FEEDER_PHASE_MAX_AVAILABLE 3   // phase 4 firmware does not exist yet

#if FEEDER_PHASE < 1 || FEEDER_PHASE > FEEDER_PHASE_MAX_AVAILABLE
#error "FEEDER_PHASE must be 1..3 (phase 4 firmware is not written yet; see docs/FEATURE_PHASES.md)"
#endif

// Wi-Fi is available unless this is a bench build or there are no credentials.
#if !defined(FEEDER_NO_WIFI) && defined(ARDUINO)
#  if !__has_include("secrets.h")
#    warning "include/secrets.h missing: building without Wi-Fi (copy secrets.h.example)"
#    define FEEDER_NO_WIFI
#  endif
#endif

// ---- Phase 1: core feeding -------------------------------------------------
#define FEATURE_FEEDING     1                       // rotor, button, LED, console
#if defined(FEEDER_NO_WIFI)
#  define FEATURE_WIFI      0
#else
#  define FEATURE_WIFI      1
#endif
#define FEATURE_SCHEDULE    (FEATURE_WIFI)          // needs NTP time
#define FEATURE_LIGHTBAR    (LIGHTBAR_PIXELS > 0)   // optional WS2812B hood bar (config.h)

// ---- Phase 2: cat access ---------------------------------------------------
#define FEATURE_CAT_ACCESS  (FEEDER_PHASE >= 2)     // RFID reader + allow-list + lid

// ---- Phase 3: local web page -----------------------------------------------
#define FEATURE_WEB         (FEEDER_PHASE >= 3 && FEATURE_WIFI)

// ---- Phase 4: cloud link (placeholder, always off until written) -----------
#define FEATURE_CLOUD       0

inline const char* phaseName(int phase) {
  switch (phase) {
    case 1: return "core feeding";
    case 2: return "cat access";
    case 3: return "local web page";
    case 4: return "cloud app";
    default: return "?";
  }
}
