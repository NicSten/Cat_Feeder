// Cat Feeder MVP firmware
//   - homes the rotor on the hall flag, dispenses N x 60 deg portions
//   - feeds on an NTP schedule (Wi-Fi) and on the FEED button
//   - reads FDX-B chips and closes the lid for cats not on the allow-list
//   - serial console at 115200 for bring-up and calibration (type "help")
#include <Arduino.h>
#include <Preferences.h>
#include <time.h>
#include <string.h>
#include "config.h"
#include "rotor.h"
#include "lid.h"
#include "fdxb.h"
#include "policy.h"
#include <Adafruit_NeoPixel.h>

#if !defined(FEEDER_NO_WIFI)
#  if __has_include("secrets.h")
#    include "secrets.h"
#    include <WiFi.h>
#    include <WebServer.h>
#    include <ESPmDNS.h>
#  else
#    warning "include/secrets.h missing: building without Wi-Fi (copy secrets.h.example)"
#    define FEEDER_NO_WIFI
#  endif
#endif

Rotor rotor;
Lid lid;
FdxbParser rfidParser;
Preferences prefs;
Adafruit_NeoPixel lightbar(LIGHTBAR_PIXELS, PIN_LIGHTBAR, NEO_GRB + NEO_KHZ800);
HardwareSerial RfidSerial(2);

Schedule sched;
const LidPolicy lidPolicy{LID_GRACE_MS, LID_REOPEN_MS};
uint64_t tags[MAX_TAGS]; int nTags = 0;   // key = country<<38 | id
bool learnNext = false;
char lastTag[24] = "none"; bool lastTagAllowed = false;
uint32_t feedsToday = 0;
#if !defined(FEEDER_NO_WIFI)
WebServer web(80);
#endif

uint32_t lastAllowedMs = 0, lastForeignMs = 0;
int queuedPortions = 0;

static uint64_t tagKey(const FdxbTag& t) { return ((uint64_t)t.country << 38) | t.id; }

// ------------------------------------------------------------------ persistence
void saveAll() {
  prefs.putBytes("sched", sched.slots, sizeof(Slot) * sched.n); prefs.putInt("nsched", sched.n);
  prefs.putBytes("tags", tags, sizeof(uint64_t) * nTags); prefs.putInt("ntags", nTags);
  prefs.putLong("spp", rotor.stepsPerPortion());
}
void loadAll() {
  int n = prefs.getInt("nsched", -1);
  if (n < 0) {                    // first boot defaults: 7:00 and 18:00, 4 portions (1/8 cup) each
    sched.add(7, 0, 4, MAX_PORTIONS_PER_CMD); sched.add(18, 0, 4, MAX_PORTIONS_PER_CMD);
  } else { sched.n = min(n, Schedule::MAX); prefs.getBytes("sched", sched.slots, sizeof(Slot) * sched.n); }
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
  if (rotor.dispense(n)) { queuedPortions -= n; feedsToday += n; }
}

// ------------------------------------------------------------------ RFID + lid logic
void serviceRfid() {
  FdxbTag t;
  while (RfidSerial.available()) {
    uint8_t b = RfidSerial.read();
    if (RFID_IGNORE_WHILE_MOVING && rotor.busy()) continue;   // noise guard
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
    if (allowed) lastAllowedMs = millis(); else lastForeignMs = millis();
    Serial.printf("[rfid] %s %s\n", s, allowed ? "allowed" : "NOT allowed");
    strncpy(lastTag, s, sizeof lastTag); lastTagAllowed = allowed;
  }
}

void serviceLidLogic() {
  if (lid.mode == Lid::FORCE_OPEN) { lid.open(); return; }
  if (lid.mode == Lid::FORCE_CLOSED) { lid.close(); return; }
  if (lid.mode == Lid::MANUAL) return;
  switch (lidPolicy.decide(millis(), lastAllowedMs, lastForeignMs)) {
    case LidAction::CLOSE: if (!lid.isClosed()) Serial.println("[lid] closing"); lid.close(); break;
    case LidAction::OPEN:  if (lid.isClosed()) Serial.println("[lid] opening"); lid.open(); break;
    default: break;
  }
}

// ------------------------------------------------------------------ time / schedule
void serviceSchedule() {
#if !defined(FEEDER_NO_WIFI)
  struct tm tm;
  if (!getLocalTime(&tm, 0)) return;                 // not synced yet
  if (tm.tm_hour == 0 && tm.tm_min == 0 && sched.lastFiredMinute != 0) feedsToday = 0;
  int p = sched.due(tm.tm_hour, tm.tm_min);
  if (p) requestFeed(p, "schedule");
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

// Front light bar: red = lid closed for a foreign chip, green = allowed chip just read,
// blue = dispensing, amber blink = fault, off otherwise.
void serviceLightbar() {
  if (LIGHTBAR_PIXELS == 0) return;
  static uint32_t last = 0xFFFFFFFF;
  uint32_t t = millis(), c = 0;
  if (rotor.state() == Rotor::FAULT) c = (t / 400) % 2 ? lightbar.Color(255, 120, 0) : 0;
  else if (lid.isClosed() && lid.mode == Lid::AUTO) c = lightbar.Color(255, 0, 0);
  else if (rotor.busy()) c = lightbar.Color(0, 60, 255);
  else if (lastAllowedMs && t - lastAllowedMs < 2000) c = lightbar.Color(0, 255, 40);
  if (c == last) return;
  last = c;
  lightbar.fill(c);
  lightbar.show();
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
  for (int i = 0; i < sched.n; i++) Serial.printf("sched[%d] %02u:%02u x%u\n", i, sched.slots[i].hh, sched.slots[i].mm, sched.slots[i].portions);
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
    if (arg == "clear") { sched.n = 0; saveAll(); Serial.println("schedule cleared"); }
    else if (arg.startsWith("add ") && sched.addFromText(arg.c_str() + 4, MAX_PORTIONS_PER_CMD)) { saveAll(); Serial.println("added"); }
    else Serial.println("usage: sched add HH:MM N | sched clear");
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


// ------------------------------------------------------------------ web page (http://catfeeder.local)
#if !defined(FEEDER_NO_WIFI)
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
  h += String("<tr><td>Lid</td><td>") + (lid.isClosed() ? "closed" : "open") + (lid.mode == Lid::AUTO ? " (auto)" : " (manual)") + "</td></tr>";
  h += String("<tr><td>Fed today</td><td>") + String((unsigned long)feedsToday) + " portions (" + String(feedsToday / 32.0f, 2) + " cup)</td></tr>";
  h += String("<tr><td>Last chip</td><td>") + esc(lastTag) + (strcmp(lastTag, "none") ? (lastTagAllowed ? " allowed" : " <b class=bad>not allowed</b>") : "") + "</td></tr>";
  h += "</table><p>";
  h += "<form method=post action=/feed><input name=n type=number min=1 max=16 value=1 style='width:4em'><button>Feed now</button></form>";
  h += "<form method=post action=/home><button>Home rotor</button></form></p>";
  h += "<h3>Schedule</h3><table>";
  for (int i = 0; i < sched.n; i++) {
    char row[64]; snprintf(row, sizeof row, "<tr><td>%02u:%02u</td><td>%u portions</td></tr>", sched.slots[i].hh, sched.slots[i].mm, sched.slots[i].portions);
    h += row;
  }
  h += "</table><form method=post action=/sched><input name=t placeholder='07:00 4' size=8><button>Add</button></form>"
       "<form method=post action=/sched><input type=hidden name=clear value=1><button>Clear all</button></form>";
  h += String("<h3>Chips (") + String(nTags) + ")</h3><p>Empty list = every cat allowed.</p><ul>";
  for (int i = 0; i < nTags; i++) {
    FdxbTag t{(uint16_t)(tags[i] >> 38), tags[i] & ((1ULL << 38) - 1), true}; char s[24]; t.format(s, sizeof s);
    h += String("<li>") + s + "</li>";
  }
  h += "</ul><form method=post action=/learn><button>Learn next chip</button></form>";
  h += String(learnNext ? " <i>waiting for a chip&hellip;</i>" : "");
  h += "<form method=post action=/forget><button>Forget all chips</button></form>";
  h += "<h3>Lid</h3><form method=post action=/lid><button name=m value=auto>Auto</button><button name=m value=open>Hold open</button>"
       "<button name=m value=close>Hold closed</button></form></body></html>";
  web.send(200, "text/html", h);
}

static void back() { web.sendHeader("Location", "/"); web.send(303); }

void webSetup() {
  web.on("/", HTTP_GET, webRoot);
  web.on("/feed", HTTP_POST, [] { requestFeed(max(1, (int)web.arg("n").toInt()), "web"); back(); });
  web.on("/home", HTTP_POST, [] { rotor.home(); back(); });
  web.on("/learn", HTTP_POST, [] { learnNext = true; back(); });
  web.on("/forget", HTTP_POST, [] { nTags = 0; saveAll(); back(); });
  web.on("/lid", HTTP_POST, [] {
    String m = web.arg("m");
    lid.mode = m == "open" ? Lid::FORCE_OPEN : m == "close" ? Lid::FORCE_CLOSED : Lid::AUTO; back(); });
  web.on("/sched", HTTP_POST, [] {
    if (web.hasArg("clear")) sched.n = 0; else sched.addFromText(web.arg("t").c_str(), MAX_PORTIONS_PER_CMD);
    saveAll(); back(); });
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
  Serial.println("\n== Cat Feeder MVP ==  type 'help'");
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  lightbar.begin(); lightbar.setBrightness(LIGHTBAR_BRIGHTNESS); lightbar.clear(); lightbar.show();
  prefs.begin("feeder", false);
  rotor.begin(PIN_STEP_IN1, PIN_STEP_IN2, PIN_STEP_IN3, PIN_STEP_IN4, PIN_HALL);
  loadAll();
  lid.begin(PIN_SERVO);
  RfidSerial.begin(9600, SERIAL_8N1, PIN_RFID_RX, PIN_RFID_TX);
#if !defined(FEEDER_NO_WIFI)
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(HOSTNAME);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  configTzTime(TZ_INFO, NTP_1, NTP_2);
  webSetup();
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
  serviceLightbar();
#if !defined(FEEDER_NO_WIFI)
  web.handleClient();
#endif
}
