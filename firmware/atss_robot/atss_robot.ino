// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// ATSS main controller: ESP32-WROOM-32, Arduino-ESP32 core 3.x.
// Decisions live in core/src/atss/controller.hpp, which the simulator also runs.
// This file only moves data between that code and the pins.
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <Wire.h>
#include <atomic>
#include <ATSS_Core.h>
#include "atss/controller.hpp"
#include "atss/link.hpp"
#include "pins.h"
#include "web.h"
using namespace atss;

static Controller ctl;                       // touched only by controlTask
static Quadrature encL, encR;
static portMUX_TYPE encMux = portMUX_INITIALIZER_UNLOCKED;
static SemaphoreHandle_t motorLock;
static QueueHandle_t commands;
static std::atomic<uint8_t> edges{0}, watchMask{0}, tripped{0}, shownState{0}, shownFault{0}, shownCover{0}, shownBattery{255};
static std::atomic<bool> imuOk{false}, gyroLost{false}, shownPower{false};
static std::atomic<uint32_t> alive{0};       // when the control task last ran, ms
struct Command { enum : uint8_t { Stop, Start, Continue } what; float w, h; };

// ---- motors ----------------------------------------------------------------
constexpr int kPwmHz = 20000, kPwmBits = 10, kPwmMax = 1023;
constexpr float kNoLoadSpeed = 0.41f;        // m/s at full duty: 130 rpm on a 60 mm wheel. Measure yours.
constexpr float kStartDuty = 0.08f;          // duty at which a wheel just begins to turn. Measure yours: docs/TEST_PLAN.md
static float duty(float v) { return v == 0 ? 0 : v / kNoLoadSpeed + (v > 0 ? kStartDuty : -kStartDuty); }
static void side(uint8_t a, uint8_t b, float u) {
  const int d = (int)(clampf(fabsf(u), 0, 1) * kPwmMax);
  ledcWrite(a, u >= 0 ? d : 0);
  ledcWrite(b, u >= 0 ? 0 : d);
}
static void brakeNow() {
  for (uint8_t p : {PIN_ML1, PIN_ML2, PIN_MR1, PIN_MR2}) ledcWrite(p, kPwmMax);
}
static void setMotors(bool brake, float l, float r) {
  xSemaphoreTake(motorLock, portMAX_DELAY);
  if (brake || tripped) brakeNow();          // a trip always wins over the control loop
  else { side(PIN_ML1, PIN_ML2, l); side(PIN_MR1, PIN_MR2, r); }
  xSemaphoreGive(motorLock);
}

// ---- edges: read every millisecond, and the wheels brake here without asking anyone ----
// The sensors' LEDs flash. A table answers only while they are on; a sunny floor behind
// the edge also answers while they are off, and that counts as "no table".
static uint8_t readCliffs() {
  uint8_t m = 0;
  for (int i = 0; i < kCliffs; ++i) if (digitalRead(PIN_CLIFF[i])) m |= 1 << i;
  return m;
}
static void safetyTask(void*) {
  constexpr uint8_t kAll = (1 << kCliffs) - 1;
  uint8_t none = 0, foreign = 0;             // no answer with the LEDs on; an answer with the LEDs off
  bool lit = true;
  for (;;) {
    vTaskDelay(1);
    const uint8_t a = readCliffs();
    delayMicroseconds(150);                  // twice: rejects motor noise
    const uint8_t b = readCliffs();
    if (lit) none = a & b; else foreign = kAll & ~(a | b);
    edges = none | foreign;
    const bool idle = shownState == (uint8_t)State::Idle;
    if (idle) foreign = 0;
    lit = !lit || idle;                      // steady while idle, so that the sensors can be measured with a meter
    digitalWrite(PIN_IR_LED, lit ? LOW : HIGH);
    const uint8_t trip = edges & watchMask;
    const bool hung = millis() - alive > 150;  // a control task that hangs must not leave the motors running
    if (!trip && !hung) continue;
    xSemaphoreTake(motorLock, portMAX_DELAY);
    tripped = tripped | trip;
    brakeNow();
    xSemaphoreGive(motorLock);
  }
}

// ---- encoders, gyro, bumpers, camera -----------------------------------------
static void IRAM_ATTR onEncL() { portENTER_CRITICAL_ISR(&encMux); encL.update(digitalRead(PIN_EL_A), digitalRead(PIN_EL_B)); portEXIT_CRITICAL_ISR(&encMux); }
static void IRAM_ATTR onEncR() { portENTER_CRITICAL_ISR(&encMux); encR.update(digitalRead(PIN_ER_A), digitalRead(PIN_ER_B)); portEXIT_CRITICAL_ISR(&encMux); }

constexpr uint8_t kMpu = 0x68;
static bool put(uint8_t dev, uint8_t reg, uint8_t v) { Wire.beginTransmission(dev); Wire.write(reg); Wire.write(v); return Wire.endTransmission() == 0; }
static bool get(uint8_t dev, uint8_t reg, int16_t& v) {  // two bytes, high one first
  Wire.beginTransmission(dev);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0 || Wire.requestFrom((int)dev, 2) != 2) return false;
  const int hi = Wire.read(), lo = Wire.read();
  v = (int16_t)((hi << 8) | lo);
  return true;
}
static bool readGyroZ(float& radPerSec) {
  int16_t v;
  if (!get(kMpu, 0x47, v)) return false;     // GYRO_ZOUT_H
  radPerSec = v / 131.0f * kPi / 180.0f;     // +-250 deg/s range
  return true;
}
static void readSwitches(uint8_t& bumper, bool& docked) {
  const int mv = analogReadMilliVolts(PIN_BUMP);  // nominal: 0, L 1055, R 1650, L+R 1964, latched 2269
  docked = mv >= 2110 && mv < 2700;               // latched: the bumpers cannot be read, and do not matter
  bumper = docked || mv < 500 ? 0 : mv < 1350 ? 1 : mv < 1800 ? 2 : 3;  // 3: both pressed, or a broken wire
}
constexpr int kBladeFrontUs = 500, kBladeBackUs = 2400;   // half a turn moves the tray's blade 165 mm; trim to your servo, swap if it turns the wrong way
static void setBlade(bool back) { ledcWrite(PIN_BLADE, (uint32_t)(back ? kBladeBackUs : kBladeFrontUs) * 16384 / 20000); }
static LinkReader eye;
static void pollCamera(Inputs& in) {
  for (int n = 0; Serial2.available() && n < 256; ++n) {
    const LinkReader::Event e = eye.feed((char)Serial2.read());
    if (e == LinkReader::Shot) { in.shot = true; in.shotAge = eye.ageMs * 1e-3f; }
    if (e == LinkReader::Map) { in.view = eye.map; break; }  // the next line can wait one tick
  }
}

// What the phone page shows. The control task writes it, the web task copies it.
struct Snapshot { uint8_t nx, ny, cell[CoverageMap::kMaxX * CoverageMap::kMaxY / 4]; float x, y, th; uint8_t items; Item item[ItemList::kMax]; };
static Snapshot shown;
static portMUX_TYPE shownMux = portMUX_INITIALIZER_UNLOCKED;
static void publish() {                      // 50 mm squares: 0 not wiped, 1 wiped, 2 dirt seen
  static Snapshot s;
  s.nx = (uint8_t)((ctl.map.nx + 1) / 2); s.ny = (uint8_t)((ctl.map.ny + 1) / 2);
  for (int j = 0; j < s.ny; ++j)
    for (int i = 0; i < s.nx; ++i) {
      int wiped = 0, dirt = 0, n = 0;
      for (int q = 0; q < 4; ++q) {
        const int a = 2 * i + (q & 1), b = 2 * j + (q >> 1);
        if (a >= ctl.map.nx || b >= ctl.map.ny) continue;
        ++n; wiped += ctl.map.get(a, b); dirt += ctl.map.dirty(a, b);
      }
      s.cell[j * s.nx + i] = dirt ? 2 : wiped * 2 >= n ? 1 : 0;
    }
  s.x = ctl.odo.pose.x; s.y = ctl.odo.pose.y; s.th = ctl.odo.pose.th; s.items = 0;
  for (int i = 0; i < ctl.items.n; ++i) if (ctl.items.item[i].confirmed()) s.item[s.items++] = ctl.items.item[i];
  portENTER_CRITICAL(&shownMux); shown = s; portEXIT_CRITICAL(&shownMux);
}

// Battery monitor INA226 on the gyro's I2C bus, address 0x40, 10 mOhm shunt in the
// battery's positive lead. Optional: without it the battery level is "unknown".
static void readBattery(float& level, bool& power) {  // 4S pack. Rough curve: check it against your cells.
  int16_t bus, shunt;
  if (!get(0x40, 2, bus) || !get(0x40, 1, shunt)) { level = -1; power = false; return; }
  static const float V[6] = {12.8f, 14.0f, 14.6f, 15.0f, 15.8f, 16.6f}, L[6] = {0, 0.1f, 0.3f, 0.5f, 0.8f, 1.0f};
  const float amps = shunt * 2.5e-6f / 0.010f, rest = bus * 1.25e-3f + amps * 0.12f;  // amps > 0: discharging, 0.12 ohm pack
  float now = rest >= V[5] ? 1 : 0;
  for (int i = 0; i < 5; ++i) if (rest >= V[i] && rest < V[i + 1]) now = L[i] + (L[i + 1] - L[i]) * (rest - V[i]) / (V[i + 1] - V[i]);
  level = level < 0 ? now : level + 0.02f * (now - level);
  power = amps < -0.10f;
}

// ---- liquid feelers of the vacuum version ----------------------------------------
// Touch chip MPR121, address 0x5A, on the ten steel strips ahead of the vacuum's
// roller. Water on a strip raises its capacitance like a finger would.
constexpr uint8_t kMpr = 0x5A, kWetOn = 14, kWetOff = 8;  // counts; tune them with a wet and a dry table
static bool feelersFound() {
  if (!put(kMpr, 0x80, 0x63)) return false;      // reset
  delay(2);
  bool ok = put(kMpr, 0x5E, 0);
  static const uint8_t base[8] = {1, 1, 14, 0, 1, 5, 1, 0};      // how fast the zero level follows
  for (int i = 0; i < 8; ++i) ok &= put(kMpr, 0x2B + i, base[i]);
  for (int i = 0; i < kFeelers; ++i) ok &= put(kMpr, 0x41 + 2 * i, kWetOn) && put(kMpr, 0x42 + 2 * i, kWetOff);
  return ok && put(kMpr, 0x5B, 0x11) && put(kMpr, 0x5C, 0x10) && put(kMpr, 0x5D, 0x20) && put(kMpr, 0x5E, 0x80 | kFeelers);
}
static uint16_t readFeelers() {
  int16_t v;
  if (!get(kMpr, 0x00, v)) return 0;         // this chip sends the low byte first
  return (uint16_t)(((v & 0xFF) << 8 | (v >> 8 & 0xFF)) & ((1 << kFeelers) - 1));
}
static bool hasFeelers = false;
static std::atomic<uint16_t> shownWet{0};

// ---- 100 Hz control ------------------------------------------------------------
static void controlTask(void*) {
  static Inputs in;
  int beat = 0;
  Pid pidL(1.5f, 6.0f, 0, 1.0f), pidR(1.5f, 6.0f, 0, 1.0f);
  const float dt = 0.01f, perTick = 2 * kPi * ctl.cfg.wheelRadius / ctl.cfg.ticksPerRev;
  int32_t lastL = 0, lastR = 0;
  float g = 0, bias = 0, sum = 0;
  int still = 0, imuMisses = 0;
  float level = -1;
  bool power = false;
  uint16_t wetLast = 0;
  TickType_t tick = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&tick, pdMS_TO_TICKS(10));
    if (xTaskGetTickCount() - tick > 10) tick = xTaskGetTickCount();  // a long search for a way is not caught up with
    alive = millis();
    portENTER_CRITICAL(&encMux);
    const int32_t l = encL.count, r = encR.count;
    portEXIT_CRITICAL(&encMux);
    in = Inputs();
    in.dLeft = (l - lastL) * perTick;
    in.dRight = (r - lastR) * perTick;
    const bool parked = l == lastL && r == lastR;
    lastL = l; lastR = r;

    imuMisses = readGyroZ(g) ? 0 : imuMisses + 1;  // a single failed reading: the last one still holds
    imuOk = imuMisses < 5;
    const bool resting = ctl.state() == State::Idle || ctl.state() == State::Done || ctl.state() == State::Fault;
    if (resting && parked) {                 // re-zero once a second while waiting
      sum += g;
      if (++still == 100) { bias = sum / 100; sum = 0; still = 0; }
    } else { sum = 0; still = 0; }
    in.gyroZ = g - bias;

    if (beat % 20 == 10) readBattery(level, power);
    in.battery = level;
    in.power = power;
    if (hasFeelers && beat % 2) { const uint16_t f = readFeelers(); in.wet = f & wetLast; wetLast = f; shownWet = in.wet; }  // twice in a row: not a spark from the motors
    pollCamera(in);
    readSwitches(in.bumper, in.docked);
    in.cliff = edges | tripped;

    Command c;
    if (xQueueReceive(commands, &c, 0) == pdTRUE) {
      if (c.what == Command::Stop) ctl.stop();
      else if (c.what == Command::Continue) { if (ctl.itemsRemoved()) { pidL.reset(); pidR.reset(); } }
      else if (resting) { gyroLost = false; ctl.dockEnabled = in.docked; ctl.start(c.w, c.h); pidL.reset(); pidR.reset(); }
    }
    if (!imuOk && !resting) { gyroLost = true; ctl.stop(); }  // heading unknown: stop rather than guess

    const Outputs o = ctl.step(in, dt);
    watchMask = ctl.watchMask();
    if (tripped && (o.brake || o.wheels.l <= 0 || o.wheels.r <= 0)) tripped = 0;  // controller has taken over
    if (o.brake) { pidL.reset(); pidR.reset(); setMotors(true, 0, 0); }
    else setMotors(false, pidL.update(o.wheels.l, in.dLeft / dt, dt, duty(o.wheels.l)),
                          pidR.update(o.wheels.r, in.dRight / dt, dt, duty(o.wheels.r)));
    digitalWrite(PIN_ROLLER, o.roller);
    digitalWrite(PIN_PUMP, o.pump || o.fan);  // the pump in the wiper version, the fan in the vacuum version
    digitalWrite(PIN_BUZZER, o.buzzer);
    setBlade(o.push);
    shownState = (uint8_t)ctl.state();
    shownFault = (uint8_t)ctl.fault();
    shownBattery = level < 0 ? 255 : (uint8_t)(100 * level);
    shownPower = power;
    shownCover = (uint8_t)(100 * ctl.map.fraction());
    if (++beat % 50 == 0) publish();
  }
}

// ---- web page ---------------------------------------------------------------------
static WebServer web(80);
static const char* describe() {
  static const char* const faults[] = {"", "Table size not supported", "Lost track of the edges. Check the size you typed, move other tables away and put me back in the corner", "Stuck at an edge. Please move me",
                                       "Too many obstacles. Please clear the table", "A wheel does not turn, or its encoder is not connected",
                                       "I cannot get off the container. Is it snapped onto the table?", "Could not get back to the container. Please carry me there",
                                       "Battery low. Please put me on the charger", "An edge sensor does not react. Clean the outer front ones, the side ones and the rear one",
                                       "I turn my wheels but do not feel it. Is something holding me, or is the gyro broken?"};
  if (millis() - alive > 1000) return "My program hangs. Switch me off and on again";
  if (!imuOk || gyroLost) return "Gyro not responding";
  switch ((State)shownState.load()) {
    case State::Idle: return "Ready";
    case State::Launch: return "Setting off";
    case State::Home: return "Backing onto the container";
    case State::Stow: return "Emptying and closing the container";
    case State::Charge: return "Charging, then I will finish the table";
    case State::Done: return "Finished";
    case State::Fault: return faults[shownFault];
    default: return "Cleaning";
  }
}
static WiFiServer stopServer(81);            // Stop has a door of its own: the page's server can wait 5 s for a silent browser
static void webTask(void*) {
  web.on("/", [] { web.send(200, "text/html", kPage); });
  web.on("/status", [] {
    char b[192];
    snprintf(b, sizeof b, "{\"text\":\"%s\",\"cover\":%u,\"battery\":%u,\"power\":%u,\"busy\":%u}", describe(), (unsigned)shownCover.load(), (unsigned)shownBattery.load(), (unsigned)shownPower.load(),
             (unsigned)(shownState != (uint8_t)State::Idle && shownState != (uint8_t)State::Done && shownState != (uint8_t)State::Fault));
    web.send(200, "application/json", b);
  });
  web.on("/start", HTTP_POST, [] {
    const float w = web.arg("w").toFloat() / 100, h = web.arg("h").toFloat() / 100;
    if (!imuOk) return web.send(200, "text/plain", "Gyro not responding");
    if (!(w >= 0.5f && w <= 2.5f && h >= 0.5f && h <= 1.5f)) return web.send(200, "text/plain", "Tables from 50 x 50 to 250 x 150 cm only");
    const Command c{Command::Start, w, h};
    web.send(200, "text/plain", xQueueSend(commands, &c, 0) == pdTRUE ? "ok" : "Busy");
  });
  web.on("/continue", HTTP_POST, [] {
    const Command c{Command::Continue, 0, 0};
    web.send(200, "text/plain", xQueueSend(commands, &c, 0) == pdTRUE ? "ok" : "Busy");
  });
  web.on("/map", [] {                        // "nx ny x y th|cells|x y r kind;..."
    static Snapshot s;
    portENTER_CRITICAL(&shownMux); s = shown; portEXIT_CRITICAL(&shownMux);
    static char b[2400];
    int n = snprintf(b, sizeof b, "%u %u %.3f %.3f %.3f|", s.nx, s.ny, s.x, s.y, s.th);
    for (int i = 0; i < s.nx * s.ny; ++i) b[n++] = (char)('0' + s.cell[i]);
    b[n++] = '|';
    for (int i = 0; i < s.items; ++i) n += snprintf(b + n, sizeof b - n, "%.3f %.3f %.3f %d;", s.item[i].x, s.item[i].y, s.item[i].r, s.item[i].kind());
    b[n] = 0;
    web.send(200, "text/plain", b);
  });
  web.begin();
  for (;;) { web.handleClient(); vTaskDelay(2); }
}

void setup() {
  for (uint8_t p : {PIN_ROLLER, PIN_PUMP, PIN_BUZZER}) { pinMode(p, OUTPUT); digitalWrite(p, LOW); }
  Serial.begin(115200);
  motorLock = xSemaphoreCreateMutex();
  commands = xQueueCreate(4, sizeof(Command));
  for (uint8_t p : {PIN_ML1, PIN_ML2, PIN_MR1, PIN_MR2}) ledcAttach(p, kPwmHz, kPwmBits);
  brakeNow();
  ledcAttach(PIN_BLADE, 50, 14);
  setBlade(false);
  for (uint8_t p : PIN_CLIFF) pinMode(p, INPUT_PULLUP);
  pinMode(PIN_IR_LED, OUTPUT);
  digitalWrite(PIN_IR_LED, LOW);             // LEDs on
  for (uint8_t p : {PIN_EL_A, PIN_EL_B, PIN_ER_A, PIN_ER_B}) pinMode(p, INPUT);
  Serial2.setRxBufferSize(512);
  Serial2.begin(115200, SERIAL_8N1, PIN_CAM_RX, -1);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!put(kMpu, 0x6B, 0x01) || !put(kMpu, 0x1A, 0x03) || !put(kMpu, 0x1B, 0x00)) Serial.println("Gyro not responding");
#ifdef ATSS_VACUUM
  hasFeelers = feelersFound();
  Serial.println(hasFeelers ? "Liquid feelers found" : "Liquid feelers not found");
#endif

  // Random WiFi password, made once per robot and shown only on USB serial.
  Preferences prefs;
  prefs.begin("atss", false);
  String pass = prefs.getString("pass", "");
  if (pass.length() < 10) {
    static const char abc[] = "abcdefghjkmnpqrstuvwxyz23456789";
    pass = "";
    WiFi.mode(WIFI_AP);                      // radio on: esp_random() is then a true RNG
    for (int i = 0; i < 12; ++i) pass += abc[esp_random() % (sizeof abc - 1)];
    prefs.putString("pass", pass);
  }
  prefs.end();
  WiFi.softAP("ATSS", pass.c_str());
  Serial.printf("WiFi ATSS, password %s, open http://%s\n", pass.c_str(), WiFi.softAPIP().toString().c_str());

  stopServer.begin();
  xTaskCreatePinnedToCore(safetyTask, "safety", 3072, nullptr, 20, nullptr, 1);
  xTaskCreatePinnedToCore(controlTask, "control", 12288, nullptr, 10, nullptr, 1);
  xTaskCreatePinnedToCore(webTask, "web", 6144, nullptr, 2, nullptr, 0);
  for (uint8_t p : {PIN_EL_A, PIN_EL_B}) attachInterrupt(digitalPinToInterrupt(p), onEncL, CHANGE);
  for (uint8_t p : {PIN_ER_A, PIN_ER_B}) attachInterrupt(digitalPinToInterrupt(p), onEncR, CHANGE);
}
void loop() {
  if (WiFiClient c = stopServer.accept()) {  // any connection means stop, whatever it says
    const Command stop{Command::Stop, 0, 0};
    xQueueReset(commands);
    xQueueSend(commands, &stop, 0);
    for (const uint32_t t = millis(); !c.available() && c.connected() && millis() - t < 200;) delay(1);
    while (c.available()) c.read();          // closing with the request unread resets the connection: the page would say "No reply"
    c.print("HTTP/1.1 200 OK\r\nAccess-Control-Allow-Origin: *\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok");
    c.stop();
  }
  static uint16_t wasWet = 0;                // for testing the sensors one by one on the serial monitor
  static uint8_t wasEdge = 0xFF;
  const uint16_t w = shownWet;
  const uint8_t e = edges;
  if (w != wasWet) Serial.printf("Liquid at feelers: %03x\n", (unsigned)(wasWet = w));
  if (e != wasEdge && shownState == (uint8_t)State::Idle) {
    Serial.print("No table at:");
    static const char* const names[kCliffs] = {"front left", "front middle", "front right", "rear", "side left", "side right"};
    for (int i = 0; i < kCliffs; ++i) if (e >> i & 1) Serial.printf(" [%s]", names[i]);
    Serial.println(e ? "" : " none, all six see it");
    wasEdge = e;
  }
  vTaskDelay(pdMS_TO_TICKS(20));
}
