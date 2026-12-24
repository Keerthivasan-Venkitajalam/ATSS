// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// Runs the real firmware, from setup() on, in virtual time. Its four tasks take turns as on the
// ESP32, and everything around them is simulated: table, container, motors with friction, encoders,
// gyro, edge sensors with flashing LEDs, the camera's serial line, and a phone on the WiFi.
//
//   g++ -std=c++17 -O2 -Itests/mock -Icore/src tests/test_firmware.cpp -o tests/test_firmware
//   tests/test_firmware                          every trouble below on a few tables; returns 1 if one fails
//   tests/test_firmware 1 60 bright=4 miss=.05   tables 1 to 60 with these troubles, one line each
#include <math.h>
#include <string.h>
#include <deque>
#include <functional>
#include <map>
#include <random>
#include <string>
#include <vector>

// The route search is the only slow work in the control loop, and clears its cost table once per
// pass. Catch that call, so that virtual time passes in the middle of the search.
static void searching(size_t n);
static void* clearing(void* p, int c, size_t n) { searching(n); return memset(p, c, n); }
#include "atss/config.hpp"
#define memset clearing
#include "../firmware/atss_robot/atss_robot.ino"
#undef memset

struct Trouble {
  double friction = .06;    // duty that a wheel needs before it turns
  double miss = 0;          // share of gyro readings that fail
  double search = 10;       // ms per pass of the route search
  double glitch = 0;        // false readings of 0.1 ms at the edge sensors, per second
  double bright = 0;        // edges with a sunny floor behind them. Bits: 1 far end, 2 far side, 4 near side, 8 container's end
  double beside = 0;        // edges with another table standing against them: no sensor can see those
  double dirty = 0;         // edge sensors that see dirt on their own face, one bit each
  double stuck = 0;         // the switch of their LEDs is broken: 1 always on, -1 always off
  double place = .14;       // container's distance from the near side, m
  double cups = 1, camera = 1;
  double longer = 0, wider = 0;  // error in the size typed into the phone, m
  double hang = 0, stop = 0;     // seconds after which the control task hangs with the wheels turning, or someone presses Stop
};
static const std::map<std::string, double Trouble::*> kNames = {{"friction", &Trouble::friction}, {"miss", &Trouble::miss}, {"search", &Trouble::search}, {"glitch", &Trouble::glitch},
  {"bright", &Trouble::bright}, {"beside", &Trouble::beside}, {"dirty", &Trouble::dirty}, {"stuck", &Trouble::stuck}, {"place", &Trouble::place}, {"cups", &Trouble::cups}, {"camera", &Trouble::camera},
  {"longer", &Trouble::longer}, {"wider", &Trouble::wider}, {"hang", &Trouble::hang}, {"stop", &Trouble::stop}};
static Trouble bad;

static std::mt19937 dice;
static double U(double a, double b) { return std::uniform_real_distribution<double>(a, b)(dice); }
static double N() { return std::normal_distribution<double>()(dice); }

// ---- tasks: one fibre each. A task runs until it waits; time only passes while all of them wait.
#ifdef _WIN32
extern "C" { __declspec(dllimport) void* __stdcall ConvertThreadToFiber(void*); __declspec(dllimport) void* __stdcall CreateFiber(size_t, void(__stdcall*)(void*), void*); __declspec(dllimport) void __stdcall SwitchToFiber(void*); __declspec(dllimport) void __stdcall DeleteFiber(void*); }
struct Fibre { void* f = nullptr; };
static Fibre home;
static void enter(Fibre&, Fibre& to) { SwitchToFiber(to.f); }
static void make(Fibre& f, void (*run)()) { if (!home.f) home.f = ConvertThreadToFiber(nullptr); if (f.f) DeleteFiber(f.f); f.f = CreateFiber(1 << 18, [](void* p) { ((void (*)())p)(); }, (void*)run); }
#else
#include <ucontext.h>
struct Fibre { ucontext_t c; std::vector<char> stack; };
static Fibre home;
static void enter(Fibre& from, Fibre& to) { swapcontext(&from.c, &to.c); }
static void make(Fibre& f, void (*run)()) { f.stack.resize(1 << 18); getcontext(&f.c); f.c.uc_stack.ss_sp = f.stack.data(); f.c.uc_stack.ss_size = f.stack.size(); f.c.uc_link = nullptr; makecontext(&f.c, run, 0); }
#endif
struct Task { void (*run)(void*); int priority, core; double wake; bool working; Fibre fibre; };
static std::deque<Task> tasks;  // a deque: elements stay where they are
static Task* now_running = nullptr;
static double now = 0;          // microseconds since power-on
static void await(double until, bool working) { if (!now_running) return; Task& t = *now_running; t.wake = until; t.working = working; enter(t.fibre, home); }
static void work(double us) { await(now + us, true); }
static void startTask(void (*run)(void*), int priority, int core) {
  tasks.push_back({run, priority, core, now, false, {}});
  make(tasks.back().fibre, [] { now_running->run(nullptr); for (;;) await(1e18, false); });
}
// The next task to run, and when. A task has to wait while a more important one works on its core.
static Task* nextTask(double& at) {
  Task* best = nullptr; at = 1e18;
  for (Task& t : tasks) {
    double w = t.wake;
    for (Task& o : tasks) if (o.working && o.core == t.core && o.priority > t.priority) w = fmax(w, o.wake);
    if (w < at || (w == at && best && t.priority > best->priority)) { best = &t; at = w; }
  }
  return best;
}

// ---- the world
struct Robot { double x, y, th, vl, vr, wayL, wayR, turning, margin; bool latched, fell; int bumper; };
static Robot r;
static double W, H, podY, sensorX[kCliffs], sensorY[kCliffs], cup[8][2], wheelL, wheelR, slipL, slipR, gyroBias, gyroScale, click;
static int cups, ticks[2], glitchAt; static double glitchFrom, glitchTo, ledSince, slipAt, shotAt; static bool led, ledWas, table[kCliffs], light[kCliffs];
static uint32_t pwm[40]; static void (*isr[40])();
static std::deque<std::pair<double, char>> line;  // camera's bytes and when they arrive
static uint8_t seen[kMapCells];

static bool side(double mask, double x, double y) { const int m = (int)mask; return ((m & 1) && x > W) || ((m & 2) && y > H) || ((m & 4) && y < 0) || ((m & 8) && x < 0); }
static bool offTable(double x, double y) { return x < 0 || y < 0 || x > W || y > H; }
static bool lit() { return bad.stuck ? bad.stuck > 0 : now - ledSince > 300 ? led : ledWas; }  // LED and phototransistor need 0.3 ms to settle
static double speed(uint8_t a, uint8_t b) { const double u = ((double)pwm[a] - pwm[b]) / kPwmMax, f = bad.friction; return fabs(u) <= f ? 0 : copysign(kNoLoadSpeed * (fabs(u) - f) / (1 - f), u); }

static void step(double us) {
  const double h = us * 1e-6;
  if (now >= slipAt) { slipL = 1 - fabs(.015 * N()); slipR = 1 - fabs(.015 * N()); slipAt = now + 2e5; }
  if (bad.glitch > 0 && U(0, 1) < bad.glitch * h) { glitchAt = PIN_CLIFF[dice() % kCliffs]; glitchFrom = now + U(0, us); glitchTo = glitchFrom + 100; }
  auto drive = [&](double& v, uint8_t a, uint8_t b) { const bool brake = pwm[a] >= kPwmMax && pwm[b] >= kPwmMax; v += ((brake ? 0 : speed(a, b)) - v) * (1 - exp(-h / (brake ? .015 : .06))); };
  drive(r.vl, PIN_ML1, PIN_ML2); drive(r.vr, PIN_MR1, PIN_MR2);
  r.wayL += r.vl * h * wheelL; r.wayR += r.vr * h * wheelR;
  static const double tick = 2 * kPi * Config().wheelRadius / Config().ticksPerRev;
  for (int i = 0; i < 2; ++i) for (const int want = (int)floor((i ? r.wayR : r.wayL) / tick); ticks[i] != want;) { ticks[i] += ticks[i] < want ? 1 : -1; if (isr[i ? PIN_ER_A : PIN_EL_A]) isr[i ? PIN_ER_A : PIN_EL_A](); }
  const double gl = r.vl * slipL, gr = r.vr * slipR, v = (gl + gr) / 2; r.turning = (gr - gl) / Config().track;
  r.x += v * cos(r.th) * h; r.y += v * sin(r.th) * h; r.th += r.turning * h;
  // Container: lets go when the robot drives off, catches it within 12 mm and 6 degrees when it backs in.
  const double c = cos(r.th), s = sin(r.th), back = r.x - Body::kDockX * c, off = fabs(r.y - Body::kDockX * s - podY);
  if (r.latched && back > click) r.latched = false;
  else if (!r.latched && back <= 0 && off < .07) { r.latched = off < .012 && fabs(remainder(r.th, 2 * kPi)) < .105; r.x -= back; }
  for (int i = 0; i < kCliffs; ++i) {
    const double x = r.x + sensorX[i] * c - sensorY[i] * s, y = r.y + sensorX[i] * s + sensorY[i] * c;
    const bool clamp = x > -.03 && x < .017 && fabs(y - podY) < .055;  // the container's clamp looks like table
    table[i] = clamp || !offTable(x, y) || side(bad.beside, x, y) || ((int)bad.dirty >> i & 1);
    light[i] = !clamp && offTable(x, y) && side(bad.bright, x, y);
  }
  r.bumper = 0;
  for (int i = 0; i < cups; ++i) { const double dx = cup[i][0] - r.x, dy = cup[i][1] - r.y, u = dx * c + dy * s, w = -dx * s + dy * c; if (u > 0 && hypot(u, w) < Body::kRadius + .036) r.bumper |= w > .03 ? 1 : w < -.03 ? 2 : 3; }
  for (const auto& p : {SensorPos{0, Body::kWheelY}, SensorPos{0, -Body::kWheelY}, SensorPos{Body::kCasterX, 0}}) {
    const double x = r.x + p.x * c - p.y * s, y = r.y + p.x * s + p.y * c; r.margin = fmin(r.margin, fmin(fmin(x, W - x), fmin(y, H - y))); }
  r.fell |= r.margin < 0;
  // Camera without mistakes: a picture, its map 0.3 s later at 115200 baud, then the next picture.
  if (bad.camera > 0 && now - shotAt >= 3e5) {
    if (shotAt >= 0) { char a[16], b[kLineMax]; std::string t(a, encodeShot(a, sizeof a, (int)((now - shotAt) / 1000))); t.append(b, encodeMap(b, seen)); double at = now; for (char q : t) line.push_back({at += 87, q}); }
    shotAt = now;
    for (int k = 0; k < kMapCells; ++k) {
      const double u = ViewGeometry::x(k / 12), w = ViewGeometry::y(k % 12), x = r.x + u * c - w * s, y = r.y + u * s + w * c; Seen what = offTable(x, y) ? Seen::Edge : Seen::Clean;
      for (int i = 0; i < cups; ++i) if (hypot(x - cup[i][0], y - cup[i][1]) < .048) what = Seen::Object;
      seen[k] = (uint8_t)what; }
  }
}

// ---- the phone. A browser may open a connection and say nothing: the page's server then waits 5 s for it.
struct Call { double at; bool silent; std::string path; std::map<std::string, std::string> args; };
static std::deque<Call> calls; static std::map<std::string, std::function<void()>> pages; static std::string answer; static double silentUntil, knockAt;
static void phone(const char* path, std::map<std::string, std::string> args = {}) { answer.clear(); calls.push_back({now, false, path, args}); }

// ---- what the firmware calls
HardwareSerial Serial, Serial2; WiFiClass WiFi; TwoWire Wire;
static void searching(size_t n) { if (n == 2u * 4 * 44 * 84) work(bad.search * 1000); }  // Planner::cost_
void vTaskDelay(TickType_t t) { await((floor(now / 1000) + t) * 1000, false); }          // counts from the last tick, like FreeRTOS
TickType_t xTaskGetTickCount() { return (TickType_t)(now / 1000); }
void vTaskDelayUntil(TickType_t* t, TickType_t d) {
  if (bad.hang > 0 && now > bad.hang * 1e6 && fabs(r.vl) > .01) await(1e18, false);
  *t += d; if (*t * 1e3 > now) await(*t * 1e3, false); else work(30);  // a moment already past: returns at once
}
void delay(uint32_t ms) { await(now + ms * 1e3, false); }
void delayMicroseconds(uint32_t us) { work(us); }
unsigned long millis() { return (unsigned long)(now / 1000); }
uint32_t esp_random() { return dice(); }
SemaphoreHandle_t xSemaphoreCreateMutex() { return nullptr; } int xSemaphoreTake(SemaphoreHandle_t, TickType_t) { return pdTRUE; } int xSemaphoreGive(SemaphoreHandle_t) { return pdTRUE; }  // nobody waits while holding it
static std::deque<Command> queue;
QueueHandle_t xQueueCreate(int, int) { return nullptr; } int xQueueReset(QueueHandle_t) { queue.clear(); return pdTRUE; }
int xQueueSend(QueueHandle_t, const void* c, TickType_t) { if (queue.size() >= 4) return 0; queue.push_back(*(const Command*)c); return pdTRUE; }
int xQueueReceive(QueueHandle_t, void* c, TickType_t) { if (queue.empty()) return 0; *(Command*)c = queue.front(); queue.pop_front(); return pdTRUE; }
int xTaskCreatePinnedToCore(void (*f)(void*), const char*, uint32_t, void*, int priority, TaskHandle_t*, int core) { startTask(f, priority, core); return pdTRUE; }
bool ledcAttach(uint8_t, uint32_t, uint8_t) { return true; } bool ledcWrite(uint8_t pin, uint32_t d) { pwm[pin] = d; return true; }
void pinMode(uint8_t, uint8_t) {} void attachInterrupt(uint8_t pin, void (*f)(), int) { isr[pin] = f; }
void digitalWrite(uint8_t pin, uint8_t v) { if (pin == PIN_IR_LED && led != (v == LOW)) { ledWas = lit(); led = v == LOW; ledSince = now; } }
int digitalRead(uint8_t pin) {
  for (int i = 0; i < kCliffs; ++i) if (PIN_CLIFF[i] == pin) return !(light[i] || (table[i] && lit())) != (pin == glitchAt && now >= glitchFrom && now < glitchTo);  // light on the phototransistor: LOW
  const int phase = ticks[pin == PIN_ER_A || pin == PIN_ER_B] & 3;  // A leads or follows B by a quarter
  return pin == PIN_EL_A || pin == PIN_ER_A ? phase >= 2 : phase == 1 || phase == 2;
}
uint32_t analogReadMilliVolts(uint8_t) { work(80); static const int mv[4] = {0, 1055, 1650, 1964}; return r.latched ? 2269 : mv[r.bumper]; }
static uint8_t chip, reg; static int sent, got; static uint8_t reply[2];
bool TwoWire::begin(int, int, uint32_t) { return true; } void TwoWire::beginTransmission(uint8_t d) { chip = d; sent = 0; } size_t TwoWire::write(uint8_t v) { if (!sent++) reg = v; return 1; } uint8_t TwoWire::endTransmission(bool) { return 0; }
size_t TwoWire::requestFrom(int, int) {
  work(250); got = 0; int v = 0;                                         // feelers: dry
  if (chip == kMpu) { if (U(0, 1) < bad.miss) return 0; v = (int)lround((r.turning * gyroScale + gyroBias + .004 * N()) * 180 / kPi * 131); }
  if (chip == 0x40) v = reg == 2 ? (int)(15.2 / 1.25e-3) : 0;            // battery: 15.2 V, no current
  reply[0] = (uint8_t)(v >> 8); reply[1] = (uint8_t)v; return 2;
}
int TwoWire::read() { return reply[got++ & 1]; }
void HardwareSerial::begin(unsigned long, uint32_t, int8_t, int8_t) {} size_t HardwareSerial::setRxBufferSize(size_t n) { return n; }
int HardwareSerial::available() { while (line.size() > 512 && line[512].first <= now) line.pop_front(); return !line.empty() && line.front().first <= now; }
int HardwareSerial::read() { const char c = line.front().second; line.pop_front(); return c; }
size_t HardwareSerial::print(const char* s) { return strlen(s); } size_t HardwareSerial::println(const char* s) { return strlen(s); } int HardwareSerial::printf(const char*, ...) { return 0; }
bool Preferences::begin(const char*, bool) { return true; } String Preferences::getString(const char*, const char* d) { return d; } size_t Preferences::putString(const char*, const String& s) { return s.size(); } void Preferences::end() {}
String IPAddress::toString() const { return "192.168.4.1"; } bool WiFiClass::mode(int) { return true; } bool WiFiClass::softAP(const char*, const char* pass) { return strlen(pass) >= 8 && strlen(pass) < 64; } IPAddress WiFiClass::softAPIP() { return {}; }
WiFiServer::WiFiServer(int) {} void WiFiServer::begin() {} WiFiClient WiFiServer::accept() { WiFiClient c; c.open = now >= knockAt; if (c.open) knockAt = 1e18; return c; }
size_t WiFiClient::print(const char* s) { return strlen(s); } int WiFiClient::available() { return 0; } int WiFiClient::read() { return -1; } uint8_t WiFiClient::connected() { return open; } void WiFiClient::stop() { open = false; }
WebServer::WebServer(int) {} void WebServer::begin() {} void WebServer::on(const char* p, std::function<void()> f) { pages[p] = f; } void WebServer::on(const char* p, HTTPMethod, std::function<void()> f) { pages[p] = f; }
void WebServer::send(int, const char*, const char* t) { answer = t; } String WebServer::arg(const char* k) { return calls.front().args[k]; }
void WebServer::handleClient() {  // one connection at a time, as in the core's WebServer.cpp
  if (now < silentUntil || calls.empty()) return;
  if (calls.front().silent) silentUntil = now + 5e6; else if (pages.count(calls.front().path)) pages[calls.front().path]();
  calls.pop_front();
}

// ---- one run
struct Result { bool fell, home; State state; Fault fault; double seconds, margin, cover, reaction; std::string status; };
static void until(double t) {
  while (now < t && !r.fell) {
    double at; Task* n = nextTask(at);
    for (const double end = fmin(at, t); now < end && !r.fell;) { const double h = fmin(end - now, 1000); step(h); now += h; }
    if (at > t || r.fell) return;
    now_running = n; n->working = false; enter(home, n->fibre); now_running = nullptr;
  }
}
static bool resting() { const State s = ctl.state(); return s == State::Idle || s == State::Done || s == State::Fault; }
static Result run(unsigned table_, const Trouble& t) {
  bad = t; dice.seed(table_); now = 0;
  W = U(.9, 1.6); H = U(.7, 1); podY = fmax(t.place + U(-.02, .02), Body::kWheelY + .02);  // nobody lets go of it with a wheel over the edge
  click = fmax(.0005, .002 + .001 * N());
  r = {}; r.x = Body::kDockX; r.y = podY; r.margin = 9; r.latched = true;
  for (int i = 0; i < kCliffs; ++i) { sensorX[i] = kCliffPos[i].x + .0015 * N(); sensorY[i] = kCliffPos[i].y + .0015 * N(); }
  wheelL = 1 + .01 * N(); wheelR = 1 + .01 * N(); gyroBias = .003 * N(); gyroScale = 1 + .012 * N();
  cups = 0; for (int tries = 0; cups < fmin(t.cups, 8) && tries < 500; ++tries) { const double x = U(.1, W - .1), y = U(.1, H - .1); if (hypot(x - .225, y - .225) > .45) { cup[cups][0] = x; cup[cups++][1] = y; } }
  ticks[0] = ticks[1] = 0; glitchFrom = glitchTo = ledSince = slipAt = silentUntil = 0; shotAt = -3e5; knockAt = 1e18; led = ledWas = false;
  memset(pwm, 0, sizeof pwm); memset(isr, 0, sizeof isr); line.clear(); calls.clear(); pages.clear(); queue.clear(); tasks.clear();
  // the firmware's own memory, as after power-on
  ctl = Controller(); encL = encR = Quadrature(); eye = LinkReader(); edges = watchMask = tripped = shownState = shownFault = shownCover = 0; shownBattery = 255; imuOk = gyroLost = shownPower = false; alive = 0;
  startTask([](void*) { setup(); for (;;) loop(); }, 1, 1);
  Result o{}; until(3e6);
  phone("/start", {{"w", std::to_string(100 * (W + t.longer + U(-.01, .01)))}, {"h", std::to_string(100 * (H + t.wider + U(-.01, .01)))}});
  until(now + 1e5); if (answer != "ok") { o.status = "start refused: " + answer; return o; }
  double pressed = 0;
  while (now < 600e6 && !r.fell && !resting()) {
    if (t.stop > 0 && !pressed && now > t.stop * 1e6 && r.vl > .05 && r.vr > .05) { calls.push_back({now, true, "", {}}); until(now + 1e5); phone("/status"); pressed = knockAt = now; }
    until(now + 1e4);
    if (t.hang > 0 && now > t.hang * 1e6 && now / 1e3 - alive > 1000) break;  // hung for a second: does it stand?
  }
  o.fell = r.fell; o.home = r.latched; o.state = ctl.state(); o.fault = ctl.fault(); o.seconds = now / 1e6; o.margin = r.margin; o.cover = ctl.map.fraction(); o.reaction = pressed ? (now - pressed) / 1e3 : hypot(r.vl, r.vr);
  if (!r.fell) { silentUntil = 0; phone("/status"); until(now + 1e5); o.status = answer; }
  return o;
}

int main(int argc, char** argv) {
  if (argc > 2) {
    Trouble t; const int first = atoi(argv[1]), n = atoi(argv[2]);
    for (int i = 3; i < argc; ++i) { const std::string a = argv[i]; const size_t e = a.find('='); if (e == a.npos || !kNames.count(a.substr(0, e))) { printf("unknown: %s\n", argv[i]); return 2; } t.*kNames.at(a.substr(0, e)) = atof(a.c_str() + e + 1); }
    for (int k = first; k < first + n; ++k) { const Result o = run(k, t); printf("%d state=%d fault=%d fell=%d home=%d t=%.0f margin_mm=%.1f cover=%.2f reaction=%.3f\n", k, (int)o.state, (int)o.fault, o.fell, o.home, o.seconds, 1000 * o.margin, o.cover, o.reaction); fflush(stdout); }
    return 0;
  }
  int failed = 0;
  auto check = [&](const char* name, int first, int n, std::function<void(Trouble&)> set, std::function<bool(const Result&)> good) {
    Trouble t; set(t); int ok = 0; std::string wrong;
    for (int k = first; k < first + n; ++k) { const Result o = run(k, t); if (!o.fell && good(o)) ++ok; else wrong += "\n    table " + std::to_string(k) + (o.fell ? ": fell" : ": ") + o.status; }
    printf("%-4s %-58s %d of %d%s\n", ok == n ? "ok" : "FAIL", name, ok, n, wrong.c_str()); fflush(stdout); failed += ok != n;
  };
  auto finished = [](const Result& o) { return o.state == State::Done && o.home; };
  auto fault = [](Fault f) { return [f](const Result& o) { return o.state == State::Fault && o.fault == f; }; };
  check("cleans the table and goes home", 1, 3, [](Trouble&) {}, finished);
  check("sunny floor behind the far end", 4, 1, [](Trouble& t) { t.bright = 1; }, finished);
  check("sunny floor behind the far side", 5, 1, [](Trouble& t) { t.bright = 2; }, finished);
  check("sunny floor behind the near side", 6, 1, [](Trouble& t) { t.bright = 4; }, finished);
  check("sunny floor behind the container's end", 7, 1, [](Trouble& t) { t.bright = 8; }, finished);
  check("5% of the gyro readings fail", 8, 2, [](Trouble& t) { t.miss = .05; }, finished);
  check("20% fail: stops and says so", 10, 2, [](Trouble& t) { t.miss = .2; }, [](const Result& o) { return o.state == State::Idle && o.status.find("Gyro") != std::string::npos; });
  check("motors that start at 8% duty", 10, 1, [](Trouble& t) { t.friction = .08; }, finished);
  check("motors that start at 12% duty", 11, 1, [](Trouble& t) { t.friction = .12; }, finished);
  check("4 cups, and a route search of 0.1 s per pass", 12, 2, [](Trouble& t) { t.cups = 4; t.search = 100; }, finished);
  check("5 false edge readings per second: cleans all the same", 14, 2, [](Trouble& t) { t.glitch = 5; }, [](const Result& o) { return o.cover > .8; });  // it may miss the container
  check("container 40 cm from the corner: says so and stops", 16, 3, [](Trouble& t) { t.place = .40; }, fault(Fault::LostEdge));
  check("another table against the far side", 33, 2, [](Trouble& t) { t.beside = 2; }, finished);
  check("another table against the far end", 35, 2, [](Trouble& t) { t.beside = 1; }, finished);
  check("other tables against the far side and the far end", 37, 2, [](Trouble& t) { t.beside = 3; }, finished);
  check("another table against the near side: says so and stops", 18, 2, [](Trouble& t) { t.beside = 4; t.place = .12; }, fault(Fault::LostEdge));
  check("dirt on a side sensor: found before the first row", 19, 2, [](Trouble& t) { t.dirty = 1 << 4; }, fault(Fault::DeadSensor));
  check("dirt on the rear sensor: found before the first row", 21, 2, [](Trouble& t) { t.dirty = kRearMask; }, fault(Fault::DeadSensor));
  check("LEDs of the edge sensors always on: does not drive", 23, 1, [](Trouble& t) { t.stuck = 1; }, fault(Fault::LostEdge));
  check("LEDs of the edge sensors always off: does not drive", 24, 1, [](Trouble& t) { t.stuck = -1; }, fault(Fault::LostEdge));
  check("the control task hangs with the wheels turning: they stop", 25, 4, [](Trouble& t) { t.hang = 25; }, [](const Result& o) { return o.reaction < .001; });
  check("Stop within 50 ms while a silent browser blocks the page", 29, 4, [](Trouble& t) { t.stop = 25; }, [](const Result& o) { return o.state == State::Idle && o.reaction < 50; });
  if (std::string(kPage).find(":81/") == std::string::npos) { puts("FAIL the page does not use the stop server"); ++failed; }
  return failed != 0;
}
