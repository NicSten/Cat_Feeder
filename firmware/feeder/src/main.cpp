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

struct Slot { uint8_t hh, mm, portions; };
Slot sched[MAX_SCHEDULE]; int nSched = 0;
uint64_t tags[MAX_TAGS]; int nTags = 0;   // key = country<<38 | id
bool learnNext = false;
int lastFiredMinute = -1;

uint32_t lastAllowedMs = 0, lastForeignMs = 0;
bool foreignPresent = false;
int queuedPortions = 0;

static uint64_t tagKey(const FdxbTag& t) { return ((uint64_t)t.country << 38) | t.id; }

// ------------------------------------------------------------------ persistence
void saveAll() {
  prefs.putBytes("sched", sched, sizeof(Slot) * nSched); prefs.putInt("nsched", nSched);
  prefs.putBytes("tags", tags, sizeof(uint64_t) * nTags); prefs.putInt("ntags", nTags);
  prefs.putLong("spp", rotor.stepsPerPortion());
}
void loadAll() {
  nSched = prefs.getInt("nsched", -1);
  if (nSched < 0) {               // first boot defaults: 7:00 and 18:00, 4 portions (1/8 cup) each
    nSched = 2; sched[0] = {7, 0, 4}; sched[1] = {18, 0, 4};
  } else prefs.getBytes("sched", sched, sizeof(Slot) * nSched);
  nTags = prefs.getInt("ntags", 0);
  if (nTags) prefs.getBytes("tags", tags, sizeof(uint64_t) * nTags);
  rotor.setStepsPerPortion(prefs.getLong("spp", DEFAULT_STEPS_PER_PORTION));
}

// ------------------------------------------------------------------ feeding
void requestFeed(int portions, const char* why) {
  portions = constrain(portions, 1, MAX_PORTIONS_PER_CMD);
  queuedPortions += portions;
  Serial.printf("[feed] %d portion(s) queued (%s)\n", portions, why);
}

void serviceFeedQueue() {
  if (queuedPortions == 0 || rotor.busy() || lid.moving()) return;
  if (rotor.state() == Rotor::FAULT) return;          // needs "home" from the console or button
  if (!rotor.homed()) { rotor.home(); return; }
  int n = min(queuedPortions, MAX_PORTIONS_PER_CMD);
  if (rotor.dispense(n)) queuedPortions -= n;
}

// ------------------------------------------------------------------ RFID + lid logic
void serviceRfid() {
  FdxbTag t;
  while (RfidSerial.available()) {
    if (!rfidParser.push(RfidSerial.read(), t)) continue;
    char s[24]; t.format(s, sizeof s);
    uint64_t k = tagKey(t);
    if (learnNext) {
      bool dup = false; for (int i = 0; i < nTags; i++) dup |= tags[i] == k;
      if (!dup && nTags < MAX_TAGS) { tags[nTags++] = k; saveAll(); }
      Serial.printf("[rfid] learned %s (%d tags)\n", s, nTags);
      learnNext = false;
    }
    bool allowed = nTags == 0;                         // empty list = everyone allowed
    for (int i = 0; i < nTags; i++) allowed |= tags[i] == k;
    if (allowed) lastAllowedMs = millis(); else lastForeignMs = millis();
    Serial.printf("[rfid] %s %s\n", s, allowed ? "allowed" : "NOT allowed");
  }
}

void serviceLidLogic() {
  if (lid.mode == Lid::FORCE_OPEN) { lid.open(); return; }
  if (lid.mode == Lid::FORCE_CLOSED) { lid.close(); return; }
  if (lid.mode == Lid::MANUAL) return;
  uint32_t now = millis();
  bool foreignRecent = lastForeignMs && now - lastForeignMs < LID_REOPEN_MS;
  bool allowedRecent = lastAllowedMs && now - lastAllowedMs < LID_GRACE_MS;
  if (foreignRecent && !allowedRecent) { if (!lid.isClosed()) Serial.println("[lid] closing"); lid.close(); }
  else if (!foreignRecent) { if (lid.isClosed()) Serial.println("[lid] opening"); lid.open(); }
}

// ------------------------------------------------------------------ time / schedule
void serviceSchedule() {
#if !defined(FEEDER_NO_WIFI)
  struct tm tm;
  if (!getLocalTime(&tm, 0)) return;                 // not synced yet
  int minuteOfDay = tm.tm_hour * 60 + tm.tm_min;
  if (minuteOfDay == lastFiredMinute) return;
  lastFiredMinute = minuteOfDay;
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
  if (b == LOW && !longDone && now - downMs > 2000) { longDone = true; Serial.println("[btn] long press: home"); rotor.home(); }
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
                (unsigned long)rfidParser.badFrames(), queuedPortions);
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
  else if (cmd == "home") Serial.println(rotor.home() ? "homing" : "busy");
  else if (cmd == "feed") requestFeed(max(1, (int)arg.toInt()), "console");
  else if (cmd == "jog") Serial.println(rotor.jog(arg.toInt()) ? "jogging" : "busy");
  else if (cmd == "spp") { long v = arg.toInt(); if (v > 100 && v < 2000) { rotor.setStepsPerPortion(v); saveAll(); } Serial.printf("steps/portion=%ld\n", rotor.stepsPerPortion()); }
  else if (cmd == "hall") { uint32_t t0 = millis(); while (millis() - t0 < 10000) { Serial.println(rotor.hallActive() ? "MAGNET" : "-"); delay(200); } }
  else if (cmd == "lid") { lid.mode = arg == "open" ? Lid::FORCE_OPEN : arg == "close" ? Lid::FORCE_CLOSED : Lid::AUTO; Serial.printf("lid mode %d\n", lid.mode); }
  else if (cmd == "servo") { lid.mode = Lid::MANUAL; lid.setAngle(arg.toInt()); Serial.printf("servo -> %ld deg (manual; 'lid auto' to resume)\n", arg.toInt()); }
  else if (cmd == "learn") { learnNext = true; Serial.println("present the chip to the reader..."); }
  else if (cmd == "forget") { nTags = 0; saveAll(); Serial.println("allow-list cleared"); }
  else if (cmd == "sched") {
    int h, m, n;
    if (arg == "clear") { nSched = 0; saveAll(); Serial.println("schedule cleared"); }
    else if (sscanf(arg.c_str(), "add %d:%d %d", &h, &m, &n) == 3 && nSched < MAX_SCHEDULE && h < 24 && m < 60 && n > 0) {
      sched[nSched++] = {(uint8_t)h, (uint8_t)m, (uint8_t)min(n, MAX_PORTIONS_PER_CMD)}; saveAll(); Serial.println("added");
    } else Serial.println("usage: sched add HH:MM N | sched clear");
  }
  else if (cmd == "reboot") ESP.restart();
  else Serial.println("unknown command; type help");
}

void serviceConsole() {
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { handleLine(line); line = ""; }
    else if (line.length() < 80) line += c;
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
  serviceButton();
  serviceSchedule();
  serviceFeedQueue();
  serviceLed();
}
