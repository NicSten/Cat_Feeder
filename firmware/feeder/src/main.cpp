// Cat Feeder MVP firmware
//   - homes the rotor on the hall flag, dispenses N x 60 deg portions
//   - feeds on an NTP schedule (Wi-Fi) and on the FEED button
//   - reads FDX-B chips and closes the lid for cats not on the allow-list
//   - serial console at 115200 for bring-up and calibration (type "help")
#include <Arduino.h>
#include <Preferences.h>
#include <time.h>
#include "config.h"
#include "rotor.h"
#include "lid.h"
#include "fdxb.h"
#include "settings.h"
#include "control.h"
#include "schedule.h"
#include "access.h"
#include "rfid_scan.h"

#if !defined(FEEDER_NO_WIFI)
#  if __has_include("secrets.h")
#    include "secrets.h"
#    include <WiFi.h>
#  else
#    warning "include/secrets.h missing: building without Wi-Fi (copy secrets.h.example)"
#    define FEEDER_NO_WIFI
#  endif
#endif

Rotor rotor;
Lid lid;
FdxbParser rfidParser;
Preferences prefs;
HardwareSerial RfidSerial(2);

ScheduleSlot sched[MAX_SCHEDULE]; int nSched = 0;
uint64_t tags[MAX_TAGS]; int nTags = 0;   // key = country<<38 | id
bool learnNext = false;
ScheduleGate scheduleGate;

CatAccess catAccess;
RfidScan rfidScan;
FeedQueue feedQueue;
bool hallMonitoring = false;
uint32_t hallStartedMs = 0, hallPrintedMs = 0;

static uint64_t tagKey(const FdxbTag& t) { return ((uint64_t)t.country << 38) | t.id; }

// ------------------------------------------------------------------ persistence
void saveAll() {
  prefs.putBytes("sched", sched, sizeof(ScheduleSlot) * nSched); prefs.putInt("nsched", nSched);
  prefs.putBytes("tags", tags, sizeof(uint64_t) * nTags); prefs.putInt("ntags", nTags);
  prefs.putLong("spp", rotor.stepsPerPortion());
}
void loadAll() {
  // First boot or corrupt storage: 7:00 and 18:00, 4 portions each.
  sched[0] = {7, 0, 4}; sched[1] = {18, 0, 4};
  nSched = loadRecords(prefs, "nsched", "sched", sched, 2);
  for (int i = 0; i < nSched; ++i) {
    if (!validScheduleSlot(sched[i])) {
      sched[0] = {7, 0, 4}; sched[1] = {18, 0, 4}; nSched = 2;
      Serial.println("[settings] invalid schedule; using defaults");
      break;
    }
  }
  nTags = loadRecords(prefs, "ntags", "tags", tags, 0);
  const long spp = prefs.getLong("spp", DEFAULT_STEPS_PER_PORTION);
  rotor.setStepsPerPortion(spp > 100 && spp < 2000 ? spp : DEFAULT_STEPS_PER_PORTION);
}

// ------------------------------------------------------------------ feeding
void requestFeed(int portions, const char* why) {
  if (rfidScan.active(millis())) { Serial.println("[feed] rejected: finish or cancel cat scan first"); return; }
  if (rotor.state() == Rotor::FAULT) { Serial.println("[feed] rejected: rotor fault; home first"); return; }
  if (!feedQueue.enqueue(portions)) { Serial.println("[feed] rejected: invalid portions or queue full"); return; }
  Serial.printf("[feed] %d portion(s) queued (%s)\n", portions, why);
}

void serviceFeedQueue() {
  if (rfidScan.active(millis())) return;
  if (rotor.state() == Rotor::FAULT) {
    if (feedQueue.clear()) Serial.println("[feed] pending portions cancelled after rotor fault");
    return;  // Explicit recovery must not replay stale requests.
  }
  if (feedQueue.pending() == 0 || rotor.busy() || lid.moving()) return;
  if (!rotor.homed()) { rotor.home(); return; }
  int n = feedQueue.pending();
  if (rotor.dispense(n)) feedQueue.consume(n);
}

// ------------------------------------------------------------------ RFID + lid logic
void serviceRfid() {
  FdxbTag t;
  while (RfidSerial.available()) {
    if (!rfidParser.push(RfidSerial.read(), t)) continue;
    char s[24]; t.format(s, sizeof s);
    if (rfidScan.observe(t, millis())) Serial.printf("[scan] detected %s; not enrolled (confirm name in app)\n", s);
    uint64_t k = tagKey(t);
    if (learnNext) {
      bool dup = false; for (int i = 0; i < nTags; i++) dup |= tags[i] == k;
      if (!dup && nTags < MAX_TAGS) { tags[nTags++] = k; saveAll(); }
      Serial.printf("[rfid] learned %s (%d tags)\n", s, nTags);
      learnNext = false;
    }
    bool allowed = nTags == 0;                         // empty list = everyone allowed
    for (int i = 0; i < nTags; i++) allowed |= tags[i] == k;
    catAccess.observe(allowed, millis());
    Serial.printf("[rfid] %s %s\n", s, allowed ? "allowed" : "NOT allowed");
  }
}

void serviceLidLogic() {
  if (rfidScan.active(millis())) { lid.open(); return; } // Hold access open during explicit setup.
  if (lid.mode == Lid::FORCE_OPEN) { lid.open(); return; }
  if (lid.mode == Lid::FORCE_CLOSED) { lid.close(); return; }
  if (lid.mode == Lid::MANUAL) return;
  if (nTags != 0 && catAccess.shouldClose(millis())) { if (!lid.isClosed()) Serial.println("[lid] closing"); lid.close(); }
  else { if (lid.isClosed()) Serial.println("[lid] opening"); lid.open(); }
}

// ------------------------------------------------------------------ time / schedule
void serviceSchedule() {
#if !defined(FEEDER_NO_WIFI)
  struct tm tm;
  if (!getLocalTime(&tm, 0)) return;                 // not synced yet
  if (!scheduleGate.enter(tm.tm_year + 1900, tm.tm_yday, tm.tm_hour, tm.tm_min)) return;
  bool due = false;
  for (int i = 0; i < nSched; ++i) due |= sched[i].hh == tm.tm_hour && sched[i].mm == tm.tm_min;
  if (!due) return;
  if (!claimScheduledMinute(prefs, scheduleGate.minuteKey())) {
    Serial.println("[schedule] skipped: already claimed or persistence failed");
    return;
  }
  for (int i = 0; i < nSched; i++)
    if (sched[i].hh == tm.tm_hour && sched[i].mm == tm.tm_min) requestFeed(sched[i].portions, "schedule");
#endif
}

// ------------------------------------------------------------------ button + LED
void serviceButton() {
  static bool last = HIGH; static uint32_t downMs = 0; static bool longDone = false;
  bool b = digitalRead(PIN_BUTTON);
  uint32_t now = millis();
  if (b == LOW && last == HIGH) { downMs = now; longDone = false; }
  if (b == LOW && !longDone && now - downMs > 2000) {
    longDone = true;
    if (rfidScan.active(now)) Serial.println("[btn] cancel cat scan before homing");
    else { Serial.println("[btn] long press: home"); rotor.home(); }
  }
  if (b == HIGH && last == LOW && !longDone && now - downMs > 40) requestFeed(1, "button");
  last = b;
}

void serviceLed() {
  uint32_t t = millis();
  bool on;
  if (rotor.state() == Rotor::FAULT) on = (t / 150) % 2;           // fast blink = fault
  else if (rotor.busy() || lid.moving()) on = true;                 // solid = moving
#if !defined(FEEDER_NO_WIFI)
  else if (WiFi.status() != WL_CONNECTED) on = (t / 1000) % 2;      // slow blink = no Wi-Fi
#endif
  else on = (t % 3000) < 60;                                        // heartbeat = OK
  digitalWrite(PIN_LED, on);
}

// ------------------------------------------------------------------ console
void printStatus() {
  Serial.printf("rotor: %s homed=%d pos=%ld hall=%s steps/portion=%ld %s\n", rotor.stateName(), rotor.homed(),
                rotor.position(), rotor.hallActive() ? "MAGNET" : "-", rotor.stepsPerPortion(), rotor.lastFault());
  Serial.printf("lid: %s mode=%d  rfid bad frames=%lu  queued=%d\n", lid.isClosed() ? "closed" : "open", lid.mode,
                (unsigned long)rfidParser.badFrames(), feedQueue.pending());
#if !defined(FEEDER_NO_WIFI)
  struct tm tm; char buf[32] = "not synced";
  if (getLocalTime(&tm, 0)) strftime(buf, sizeof buf, "%Y-%m-%d %H:%M:%S", &tm);
  Serial.printf("wifi: %s ip=%s time=%s\n", WiFi.status() == WL_CONNECTED ? "up" : "down", WiFi.localIP().toString().c_str(), buf);
#endif
  for (int i = 0; i < nSched; i++) Serial.printf("sched[%d] %02u:%02u x%u\n", i, sched[i].hh, sched[i].mm, sched[i].portions);
  for (int i = 0; i < nTags; i++) {
    FdxbTag t{(uint16_t)(tags[i] >> 38), tags[i] & ((1ULL << 38) - 1), true}; char s[24]; t.format(s, sizeof s);
    Serial.printf("tag[%d] %s\n", i, s);
  }
}

void help() {
  Serial.println(F(
    "commands:\n"
    "  status                 everything at a glance\n"
    "  home                   find the hall flag\n"
    "  feed N                 dispense N portions (1/32 cup each)\n"
    "  jog N                  raw half-steps (+/-), for bring-up\n"
    "  spp N                  set steps per portion (calibration), saved\n"
    "  hall                   print hall sensor for 10 s (turn rotor by hand)\n"
    "  lid open|close|auto    force lid or return to RFID control\n"
    "  servo DEG              move servo to an angle (find open/closed angles)\n"
    "  learn                  next chip read is added to the allow-list\n"
    "  scan [status|cancel]   capture a chip without enrolling it\n"
    "  forget                 clear the allow-list (everyone allowed)\n"
    "  sched add HH:MM N      add a feeding time\n"
    "  sched clear            remove all feeding times\n"
    "  reboot"));
}

void handleLine(String l) {
  l.trim();
  if (!l.length()) return;
  int sp = l.indexOf(' ');
  String cmd = sp < 0 ? l : l.substring(0, sp), arg = sp < 0 ? "" : l.substring(sp + 1);
  if (cmd == "help") help();
  else if (cmd == "status") printStatus();
  else if (cmd == "home") {
    if (rfidScan.active(millis())) Serial.println("cancel cat scan before homing");
    else Serial.println(rotor.home() ? "homing" : "busy");
  }
  else if (cmd == "feed") {
    long n;
    if (parseInteger(arg.c_str(), 1, MAX_PORTIONS_PER_CMD, n)) requestFeed(static_cast<int>(n), "console");
    else Serial.println("usage: feed N (1..16)");
  }
  else if (cmd == "jog") {
    if (rfidScan.active(millis())) { Serial.println("cancel cat scan before jogging"); return; }
    long steps;
    if (!parseInteger(arg.c_str(), -HALFSTEPS_PER_REV, HALFSTEPS_PER_REV, steps) || steps == 0)
      Serial.println("usage: jog N (nonzero, at most one revolution)");
    else Serial.println(rotor.jog(steps) ? "jogging" : "busy");
  }
  else if (cmd == "spp") {
    long v;
    if (parseInteger(arg.c_str(), 101, 1999, v) && !rotor.busy() && feedQueue.pending() == 0) {
      rotor.setStepsPerPortion(v); saveAll(); Serial.printf("steps/portion=%ld\n", v);
    } else Serial.println("usage: spp N (101..1999; rotor and queue must be idle)");
  }
  else if (cmd == "hall") { hallMonitoring = true; hallStartedMs = millis(); hallPrintedMs = hallStartedMs - 200; }
  else if (cmd == "lid") {
    if (arg == "open") lid.mode = Lid::FORCE_OPEN;
    else if (arg == "close") lid.mode = Lid::FORCE_CLOSED;
    else if (arg == "auto") lid.mode = Lid::AUTO;
    else { Serial.println("usage: lid open|close|auto"); return; }
    Serial.printf("lid mode %d\n", lid.mode);
  }
  else if (cmd == "servo") {
    long deg;
    if (!parseInteger(arg.c_str(), 0, 180, deg)) { Serial.println("usage: servo DEG (0..180)"); return; }
    lid.mode = Lid::MANUAL; lid.setAngle(static_cast<int>(deg));
    Serial.printf("servo -> %ld deg (manual; 'lid auto' to resume)\n", deg);
  }
  else if (cmd == "scan") {
    if (arg == "cancel") { rfidScan.cancel(); Serial.println("[scan] cancelled; no cat added"); }
    else if (arg == "status") {
      rfidScan.update(millis());
      if (rfidScan.state() == RfidScan::DETECTED) { char s[24]; rfidScan.tag().format(s, sizeof s); Serial.printf("[scan] detected %s (not enrolled)\n", s); }
      else Serial.printf("[scan] state=%d\n", static_cast<int>(rfidScan.state()));
    } else if (arg.length()) Serial.println("usage: scan [status|cancel]");
    else if (rotor.busy() || rotor.state() == Rotor::FAULT || feedQueue.pending() || lid.mode != Lid::AUTO) Serial.println("[scan] wait for idle rotor and lid auto mode");
    else {
      learnNext = false;
      if (rfidScan.start(millis())) {
        while (RfidSerial.available()) RfidSerial.read();
        rfidParser.discardPartialFrame();
        Serial.println("[scan] place one cat at the opening; waiting 60 seconds");
      } else Serial.println("[scan] already active");
    }
  }
  else if (cmd == "learn") {
    if (rfidScan.active(millis())) Serial.println("cancel the capture-only scan before using legacy learn");
    else { learnNext = true; Serial.println("present the chip to the reader..."); }
  }
  else if (cmd == "forget") { nTags = 0; saveAll(); Serial.println("allow-list cleared"); }
  else if (cmd == "sched") {
    ScheduleSlot slot;
    if (arg == "clear") { nSched = 0; saveAll(); Serial.println("schedule cleared"); }
    else if (parseSchedule(arg.c_str(), slot) && nSched < MAX_SCHEDULE) {
      sched[nSched++] = slot; saveAll(); Serial.println("added");
    } else Serial.println("usage: sched add HH:MM N | sched clear");
  }
  else if (cmd == "reboot") ESP.restart();
  else Serial.println("unknown command; type help");
}

void serviceConsole() {
  static String line;
  static bool overflow = false;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      if (overflow) Serial.println("command rejected: line too long");
      else handleLine(line);
      line = ""; overflow = false;
    }
    else if (line.length() < 80) line += c;
    else overflow = true;
  }
}

void serviceHallMonitor() {
  if (!hallMonitoring) return;
  const uint32_t now = millis();
  if (now - hallStartedMs >= 10000) { hallMonitoring = false; return; }
  if (now - hallPrintedMs >= 200) {
    hallPrintedMs = now;
    Serial.println(rotor.hallActive() ? "MAGNET" : "-");
  }
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println("\n== Cat Feeder MVP ==  type 'help'");
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  prefs.begin("feeder", false);
  rotor.begin(PIN_STEP_IN1, PIN_STEP_IN2, PIN_STEP_IN3, PIN_STEP_IN4, PIN_HALL);
  loadAll();
  lid.begin(PIN_SERVO);
  RfidSerial.begin(9600, SERIAL_8N1, PIN_RFID_RX, PIN_RFID_TX);
#if !defined(FEEDER_NO_WIFI)
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  configTzTime(TZ_INFO, NTP_1, NTP_2);
#endif
  rotor.home();
}

void loop() {
  serviceConsole();
  serviceRfid();
  serviceLidLogic();
  lid.update();
  rotor.setPaused(lid.moving());        // never run the stepper and servo together (peak current)
  rotor.update();
  // Observe faults and discard pending work before a button can start recovery.
  serviceFeedQueue();
  serviceButton();
  serviceSchedule();
  serviceLed();
  serviceHallMonitor();
}
