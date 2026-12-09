// Cat Feeder firmware. Features are compiled in by deployment phase (include/phases.h):
//   Phase 1  core feeding: rotor homing + portions, FEED button, LED, serial console,
//            NTP meal schedule (needs Wi-Fi)
//   Phase 2  cat access: FDX-B allow-list and lid servo
//   Phase 3  local web page at http://catfeeder.local
// Serial console at 115200 for bring-up and calibration (type "help").
#include "phases.h"
#include <Arduino.h>
#include <Preferences.h>
#include <time.h>
#include <string.h>
#include "config.h"
#include "rotor.h"
#include "settings.h"
#include "control.h"
#include "schedule.h"
#if FEATURE_LIGHTBAR
#  include <Adafruit_NeoPixel.h>
#endif

#if FEATURE_CAT_ACCESS
#  include "lid.h"
#  include "fdxb.h"
#  include "access.h"
#endif

#if FEATURE_WIFI
#  include "secrets.h"
#  include <WiFi.h>
#endif
#if FEATURE_WEB
#  include <WebServer.h>
#  include <ESPmDNS.h>
#endif

// ======================================================================== Phase 1: core feeding
Rotor rotor;
Preferences prefs;
FeedQueue feedQueue;
ScheduleSlot sched[MAX_SCHEDULE]; int nSched = 0;
uint32_t feedsToday = 0;            // portions dispensed since local midnight (or boot)
bool hallMonitoring = false;
uint32_t hallStartedMs = 0, hallPrintedMs = 0;
#if FEATURE_LIGHTBAR
Adafruit_NeoPixel lightbar(LIGHTBAR_PIXELS, PIN_LIGHTBAR, NEO_GRB + NEO_KHZ800);
#endif
#if FEATURE_SCHEDULE
ScheduleGate scheduleGate;
int lastYday = -1;
#endif

// ======================================================================== Phase 2: cat access
#if FEATURE_CAT_ACCESS
Lid lid;
FdxbParser rfidParser;
HardwareSerial RfidSerial(2);
CatAccess catAccess;
uint64_t tags[MAX_TAGS]; int nTags = 0;   // key = country<<38 | id
bool learnNext = false;
char lastTag[24] = "none"; bool lastTagAllowed = false;
uint32_t lastAllowedMs = 0;   // for the light bar

static uint64_t tagKey(const FdxbTag& t) { return ((uint64_t)t.country << 38) | t.id; }
static void formatKey(uint64_t k, char* s, size_t n) {
  FdxbTag t{(uint16_t)(k >> 38), k & ((1ULL << 38) - 1), true}; t.format(s, n);
}
#endif

// ======================================================================== Phase 3: web page
#if FEATURE_WEB
WebServer web(80);
#endif

static bool lidMoving() {
#if FEATURE_CAT_ACCESS
  return lid.moving();
#else
  return false;
#endif
}

// ------------------------------------------------------------------ persistence
void saveAll() {
  prefs.putBytes("sched", sched, sizeof(ScheduleSlot) * nSched); prefs.putInt("nsched", nSched);
#if FEATURE_CAT_ACCESS
  prefs.putBytes("tags", tags, sizeof(uint64_t) * nTags); prefs.putInt("ntags", nTags);
#endif
  prefs.putLong("spp", rotor.stepsPerPortion());
}

void loadAll() {
  // First boot or corrupt storage: 7:00 and 18:00, 4 portions (1/8 cup) each.
  sched[0] = {7, 0, 4}; sched[1] = {18, 0, 4};
  nSched = loadRecords(prefs, "nsched", "sched", sched, 2);
  for (int i = 0; i < nSched; ++i) {
    if (!validScheduleSlot(sched[i])) {
      sched[0] = {7, 0, 4}; sched[1] = {18, 0, 4}; nSched = 2;
      Serial.println("[settings] invalid schedule; using defaults");
      break;
    }
  }
#if FEATURE_CAT_ACCESS
  nTags = loadRecords(prefs, "ntags", "tags", tags, 0);   // phase-1 boards keep any stored tags untouched
#endif
  const long spp = prefs.getLong("spp", DEFAULT_STEPS_PER_PORTION);
  rotor.setStepsPerPortion(spp > 100 && spp < 2000 ? spp : DEFAULT_STEPS_PER_PORTION);
}

// ------------------------------------------------------------------ feeding
bool requestFeed(int portions, const char* why) {
  if (rotor.state() == Rotor::FAULT) { Serial.println("[feed] rejected: rotor fault; home first"); return false; }
  if (!feedQueue.enqueue(portions)) { Serial.println("[feed] rejected: invalid portions or queue full"); return false; }
  Serial.printf("[feed] %d portion(s) queued (%s)\n", portions, why);
  return true;
}

void serviceFeedQueue() {
  if (rotor.state() == Rotor::FAULT) {
    if (feedQueue.clear()) Serial.println("[feed] pending portions cancelled after rotor fault");
    return;  // Explicit recovery must not replay stale requests.
  }
  if (feedQueue.pending() == 0 || rotor.busy() || lidMoving()) return;
  if (!rotor.homed()) { rotor.home(); return; }
  int n = feedQueue.pending();
  if (rotor.dispense(n)) { feedQueue.consume(n); feedsToday += n; }
}

// ------------------------------------------------------------------ RFID + lid (phase 2)
#if FEATURE_CAT_ACCESS
void serviceRfid() {
  FdxbTag t;
  while (RfidSerial.available()) {
    uint8_t b = RfidSerial.read();
    if (RFID_IGNORE_WHILE_MOVING && rotor.busy()) continue;   // stepper noise guard
    if (!rfidParser.push(b, t)) continue;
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
    catAccess.observe(allowed, millis());
    if (allowed) lastAllowedMs = millis() | 1;   // 0 means "never"
    Serial.printf("[rfid] %s %s\n", s, allowed ? "allowed" : "NOT allowed");
    strncpy(lastTag, s, sizeof lastTag); lastTag[sizeof lastTag - 1] = 0; lastTagAllowed = allowed;
  }
}

void serviceLidLogic() {
  if (lid.mode == Lid::FORCE_OPEN) { lid.open(); return; }
  if (lid.mode == Lid::FORCE_CLOSED) { lid.close(); return; }
  if (lid.mode == Lid::MANUAL) return;
  if (nTags != 0 && catAccess.shouldClose(millis())) { if (!lid.isClosed()) Serial.println("[lid] closing"); lid.close(); }
  else { if (lid.isClosed()) Serial.println("[lid] opening"); lid.open(); }
}
#endif

// ------------------------------------------------------------------ time / schedule
#if FEATURE_SCHEDULE
void serviceSchedule() {
  struct tm tm;
  if (!getLocalTime(&tm, 0)) return;                 // not synced yet
  if (tm.tm_yday != lastYday) { if (lastYday >= 0) feedsToday = 0; lastYday = tm.tm_yday; }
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
}
#endif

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
  else if (rotor.busy() || lidMoving()) on = true;                  // solid = moving
#if FEATURE_WIFI
  else if (WiFi.status() != WL_CONNECTED) on = (t / 1000) % 2;      // slow blink = no Wi-Fi
#endif
  else on = (t % 3000) < 60;                                        // heartbeat = OK
  digitalWrite(PIN_LED, on);
}

// Front light bar (phase 1 hardware, optional): blue = dispensing, amber blink = fault.
// Phase 2 adds red = lid closed for a foreign chip, green = allowed chip just read.
#if FEATURE_LIGHTBAR
void serviceLightbar() {
  static uint32_t last = 0xFFFFFFFF;
  uint32_t t = millis(), c = 0;
  if (rotor.state() == Rotor::FAULT) c = (t / 400) % 2 ? lightbar.Color(255, 120, 0) : 0;
#if FEATURE_CAT_ACCESS
  else if (lid.isClosed() && lid.mode == Lid::AUTO) c = lightbar.Color(255, 0, 0);
#endif
  else if (rotor.busy()) c = lightbar.Color(0, 60, 255);
#if FEATURE_CAT_ACCESS
  else if (lastAllowedMs && t - lastAllowedMs < 2000) c = lightbar.Color(0, 255, 40);
#endif
  if (c == last) return;
  last = c;
  lightbar.fill(c);
  lightbar.show();
}
#endif

// ------------------------------------------------------------------ console
void printStatus() {
  Serial.printf("phase %d (%s)  schedule=%d lightbar=%d cat-access=%d web=%d\n", FEEDER_PHASE, phaseName(FEEDER_PHASE),
                FEATURE_SCHEDULE, FEATURE_LIGHTBAR, FEATURE_CAT_ACCESS, FEATURE_WEB);
  Serial.printf("rotor: %s homed=%d pos=%ld hall=%s steps/portion=%ld %s\n", rotor.stateName(), rotor.homed(),
                rotor.position(), rotor.hallActive() ? "MAGNET" : "-", rotor.stepsPerPortion(), rotor.lastFault());
  Serial.printf("queued=%d fed today=%lu\n", feedQueue.pending(), (unsigned long)feedsToday);
#if FEATURE_CAT_ACCESS
  Serial.printf("lid: %s mode=%d  rfid bad frames=%lu  last chip=%s\n", lid.isClosed() ? "closed" : "open", lid.mode,
                (unsigned long)rfidParser.badFrames(), lastTag);
  for (int i = 0; i < nTags; i++) { char s[24]; formatKey(tags[i], s, sizeof s); Serial.printf("tag[%d] %s\n", i, s); }
#endif
#if FEATURE_WIFI
  struct tm tm; char buf[32] = "not synced";
  if (getLocalTime(&tm, 0)) strftime(buf, sizeof buf, "%Y-%m-%d %H:%M:%S", &tm);
  Serial.printf("wifi: %s ip=%s time=%s\n", WiFi.status() == WL_CONNECTED ? "up" : "down", WiFi.localIP().toString().c_str(), buf);
#endif
  for (int i = 0; i < nSched; i++) Serial.printf("sched[%d] %02u:%02u x%u\n", i, sched[i].hh, sched[i].mm, sched[i].portions);
}

void help() {
  Serial.println(F(
    "commands:\n"
    "  status                 everything at a glance\n"
    "  home                   find the hall flag\n"
    "  feed N                 dispense N portions (1..16, 1/32 cup each)\n"
    "  jog N                  raw half-steps (+/-, max one rev), for bring-up\n"
    "  spp N                  set steps per portion (101..1999, calibration), saved\n"
    "  hall                   print hall sensor for 10 s (turn rotor by hand)\n"
    "  sched add HH:MM N      add a feeding time\n"
    "  sched clear            remove all feeding times"));
#if FEATURE_CAT_ACCESS
  Serial.println(F(
    "  lid open|close|auto    force lid or return to RFID control\n"
    "  servo DEG              move servo to an angle (0..180, find open/closed angles)\n"
    "  learn                  next chip read is added to the allow-list\n"
    "  forget                 clear the allow-list (everyone allowed)"));
#endif
  Serial.println(F("  reboot"));
}

void handleLine(String l) {
  l.trim();
  if (!l.length()) return;
  int sp = l.indexOf(' ');
  String cmd = sp < 0 ? l : l.substring(0, sp), arg = sp < 0 ? "" : l.substring(sp + 1);
  if (cmd == "help") help();
  else if (cmd == "status") printStatus();
  else if (cmd == "home") Serial.println(rotor.home() ? "homing" : "busy");
  else if (cmd == "feed") {
    long n;
    if (parseInteger(arg.c_str(), 1, MAX_PORTIONS_PER_CMD, n)) requestFeed(static_cast<int>(n), "console");
    else Serial.println("usage: feed N (1..16)");
  }
  else if (cmd == "jog") {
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
  else if (cmd == "sched") {
    ScheduleSlot slot;
    if (arg == "clear") { nSched = 0; saveAll(); Serial.println("schedule cleared"); }
    else if (parseSchedule(arg.c_str(), slot) && nSched < MAX_SCHEDULE) {
      sched[nSched++] = slot; saveAll(); Serial.println("added");
    } else Serial.println("usage: sched add HH:MM N | sched clear (max 8 times)");
  }
#if FEATURE_CAT_ACCESS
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
  else if (cmd == "learn") { learnNext = true; Serial.println("present the chip to the reader..."); }
  else if (cmd == "forget") { nTags = 0; saveAll(); Serial.println("allow-list cleared"); }
#endif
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

// ------------------------------------------------------------------ web page (phase 3, http://catfeeder.local)
#if FEATURE_WEB
static const char PAGE_HEAD[] PROGMEM =
  "<!doctype html><html><head><meta name=viewport content='width=device-width,initial-scale=1'>"
  "<title>Cat Feeder</title><style>body{font:16px system-ui,sans-serif;max-width:560px;margin:16px auto;padding:0 12px}"
  "table{border-collapse:collapse;width:100%}td{padding:4px 6px;border-bottom:1px solid #ddd}"
  "button,input{font:inherit;padding:6px 10px;margin:2px}form{display:inline}.bad{color:#b00}</style></head><body>"
  "<h2>Cat Feeder</h2>";

static String esc(const char* s) { String o; for (; *s; s++) { if (*s == '<') o += "&lt;"; else if (*s == '&') o += "&amp;"; else o += *s; } return o; }

void webRoot() {
  String h = FPSTR(PAGE_HEAD);
  struct tm tm; char tbuf[32] = "not synced";
  if (getLocalTime(&tm, 0)) strftime(tbuf, sizeof tbuf, "%a %H:%M", &tm);
  h += "<table>";
  h += String("<tr><td>Time</td><td>") + tbuf + "</td></tr>";
  h += String("<tr><td>Rotor</td><td") + (rotor.state() == Rotor::FAULT ? " class=bad>" : ">") + rotor.stateName() +
       (rotor.homed() ? "" : " (not homed)") + " " + esc(rotor.lastFault()) + "</td></tr>";
  h += String("<tr><td>Fed today</td><td>") + String((unsigned long)feedsToday) + " portions (" + String(feedsToday / 32.0f, 2) + " cup)</td></tr>";
  h += String("<tr><td>Queued</td><td>") + String(feedQueue.pending()) + " portions</td></tr>";
#if FEATURE_CAT_ACCESS
  h += String("<tr><td>Lid</td><td>") + (lid.isClosed() ? "closed" : "open") + (lid.mode == Lid::AUTO ? " (auto)" : " (manual)") + "</td></tr>";
  h += String("<tr><td>Last chip</td><td>") + esc(lastTag) + (strcmp(lastTag, "none") ? (lastTagAllowed ? " allowed" : " <b class=bad>not allowed</b>") : "") + "</td></tr>";
#endif
  h += "</table><p>";
  h += "<form method=post action=/feed><input name=n type=number min=1 max=16 value=1 style='width:4em'><button>Feed now</button></form>";
  h += "<form method=post action=/home><button>Home rotor</button></form></p>";
  h += "<h3>Schedule</h3><table>";
  for (int i = 0; i < nSched; i++) {
    char row[64]; snprintf(row, sizeof row, "<tr><td>%02u:%02u</td><td>%u portions</td></tr>", sched[i].hh, sched[i].mm, sched[i].portions);
    h += row;
  }
  h += "</table><form method=post action=/sched><input name=t placeholder='07:00 4' size=8><button>Add</button></form>"
       "<form method=post action=/sched><input type=hidden name=clear value=1><button>Clear all</button></form>";
#if FEATURE_CAT_ACCESS
  h += String("<h3>Chips (") + String(nTags) + ")</h3><p>Empty list = every cat allowed.</p><ul>";
  for (int i = 0; i < nTags; i++) { char s[24]; formatKey(tags[i], s, sizeof s); h += String("<li>") + s + "</li>"; }
  h += "</ul><form method=post action=/learn><button>Learn next chip</button></form>";
  h += String(learnNext ? " <i>waiting for a chip&hellip;</i>" : "");
  h += "<form method=post action=/forget><button>Forget all chips</button></form>";
  h += "<h3>Lid</h3><form method=post action=/lid><button name=m value=auto>Auto</button><button name=m value=open>Hold open</button>"
       "<button name=m value=close>Hold closed</button></form>";
#endif
  h += String("<p style='color:#888'>Firmware phase ") + FEEDER_PHASE + " (" + phaseName(FEEDER_PHASE) + ")</p></body></html>";
  web.send(200, "text/html", h);
}

static void back() { web.sendHeader("Location", "/"); web.send(303); }

void webSetup() {
  web.on("/", HTTP_GET, webRoot);
  web.on("/feed", HTTP_POST, [] {
    long n;
    if (parseInteger(web.arg("n").c_str(), 1, MAX_PORTIONS_PER_CMD, n)) requestFeed(static_cast<int>(n), "web");
    back(); });
  web.on("/home", HTTP_POST, [] { rotor.home(); back(); });
  web.on("/sched", HTTP_POST, [] {
    ScheduleSlot slot;
    if (web.hasArg("clear")) { nSched = 0; saveAll(); }
    else if (nSched < MAX_SCHEDULE && parseSchedule((String("add ") + web.arg("t")).c_str(), slot)) { sched[nSched++] = slot; saveAll(); }
    back(); });
#if FEATURE_CAT_ACCESS
  web.on("/learn", HTTP_POST, [] { learnNext = true; back(); });
  web.on("/forget", HTTP_POST, [] { nTags = 0; saveAll(); back(); });
  web.on("/lid", HTTP_POST, [] {
    String m = web.arg("m");
    lid.mode = m == "open" ? Lid::FORCE_OPEN : m == "close" ? Lid::FORCE_CLOSED : Lid::AUTO; back(); });
#endif
  web.onNotFound([] { web.send(404, "text/plain", "not found"); });
  web.begin();
  MDNS.begin(HOSTNAME);
  MDNS.addService("http", "tcp", 80);
}
#endif

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.printf("\n== Cat Feeder, phase %d (%s) ==  type 'help'\n", FEEDER_PHASE, phaseName(FEEDER_PHASE));
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
#if FEATURE_LIGHTBAR
  lightbar.begin(); lightbar.setBrightness(LIGHTBAR_BRIGHTNESS); lightbar.clear(); lightbar.show();
#endif
  prefs.begin("feeder", false);
  rotor.begin(PIN_STEP_IN1, PIN_STEP_IN2, PIN_STEP_IN3, PIN_STEP_IN4, PIN_HALL);
  loadAll();
#if FEATURE_CAT_ACCESS
  lid.begin(PIN_SERVO);
  RfidSerial.begin(9600, SERIAL_8N1, PIN_RFID_RX, PIN_RFID_TX);
#endif
#if FEATURE_WIFI
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(HOSTNAME);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  configTzTime(TZ_INFO, NTP_1, NTP_2);
#endif
#if FEATURE_WEB
  webSetup();
#endif
  rotor.home();
}

void loop() {
  serviceConsole();
#if FEATURE_CAT_ACCESS
  serviceRfid();
  serviceLidLogic();
  lid.update();
#endif
  rotor.setPaused(lidMoving());         // never run the stepper and servo together (peak current)
  rotor.update();
  // Observe faults and discard pending work before a button can start recovery.
  serviceFeedQueue();
  serviceButton();
#if FEATURE_SCHEDULE
  serviceSchedule();
#endif
  serviceLed();
#if FEATURE_LIGHTBAR
  serviceLightbar();
#endif
  serviceHallMonitor();
#if FEATURE_WEB
  web.handleClient();
#endif
}
