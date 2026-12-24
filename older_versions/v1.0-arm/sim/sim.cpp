// Monte Carlo table simulator. Links the same Controller and the same int8
// network that the firmware runs.
//
//   sim <runs> <mode> [scene]
//     mode   full     ATSS without a camera
//            camera   ATSS with the network looking at rendered pictures (needs ml/data/worlds)
//            labels   ATSS with a perfect camera: the best any network could do
//            rows | noside | noreloc    parts switched off
//            bounce   bump-and-turn baseline
//            vacuum | vacuum-full | vacuum-labels    the vacuum version: takes crumbs, avoids spills
//     scene  clear | cup | mess (random items and dirt) | worlds (painted tables)
//   sim trace <seed> <mode> <scene>     one run as text, for sim/replay.py
//   sim views <seed> <mode> <scene>     every camera picture and map, to stdout
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include "atss/controller.hpp"
#include "atss/tinycnn.hpp"
using namespace atss;
using std::max; using std::min;

struct Thing { int kind; double x, y, r, z; float side[3], top[3]; };  // kind: 0 cup, 1 bowl, 2 tissue, 3 plate of food
struct World {
  double W = 0, H = 0, ppm = 0, camH = .17; int w = 0, h = 0;
  std::vector<Thing> things;
  std::vector<uint8_t> clean, dirty, floor;   // pictures; empty for procedural scenes
  std::vector<uint8_t> mask;                  // 0 clean, 1 crumbs, 2 spill, per 5 mm cell
  std::vector<uint8_t> dried;                 // 1 where the spill has dried on
  std::vector<uint8_t> lifted;                // 1 where a tissue has been taken away
  int nx = 0, ny = 0;
};
struct Result { double cover = 0, t = 0, margin = 9, t95 = 1e9, dirt = 0, dirt1 = -1, t1 = 0; bool fell = false; State st = State::Idle; Fault f = Fault::None;
  int touches = 0, tissue = 0, items = 0, found = 0, wrong = 0, wipes = 0, looks = 0, docked = 0, landings = 0, charges = 0, home = 0, binned = 0, reached = 0; double miss = 0, wet = 0; };

static bool load(World& o, unsigned k) {
  const char* dir = getenv("ATSS_WORLDS");
  FILE* f = fopen((std::string(dir ? dir : "ml/data/worlds") + "/" + std::to_string(k) + ".bin").c_str(), "rb");
  if (!f) return false;
  int32_t n[3]; float q[4]; bool ok = fread(n, 4, 3, f) == 3 && fread(q, 4, 4, f) == 4;
  if (ok) { o.w = n[0]; o.h = n[1]; o.W = q[0]; o.H = q[1]; o.ppm = q[2]; o.camH = q[3]; }
  for (int i = 0; ok && i < n[2]; ++i) { float a[11]; ok = fread(a, 4, 11, f) == 11; Thing t{(int)a[0], a[1], a[2], a[3], a[4], {a[5], a[6], a[7]}, {a[8], a[9], a[10]}}; o.things.push_back(t); }
  std::vector<uint8_t> m;
  if (ok) { const size_t s = (size_t)o.w * o.h; o.clean.resize(3 * s); o.dirty.resize(3 * s); m.resize(s); o.floor.resize(128 * 128 * 3);
    ok = fread(o.clean.data(), 1, 3 * s, f) == 3 * s && fread(o.dirty.data(), 1, 3 * s, f) == 3 * s && fread(m.data(), 1, s, f) == s && fread(o.floor.data(), 1, o.floor.size(), f) == o.floor.size(); }
  fclose(f);
  if (!ok) return false;
  o.nx = int(o.W / .005); o.ny = int(o.H / .005); o.mask.assign(o.nx * o.ny, 0); o.dried = o.mask;
  for (int y = 0; y < o.h; ++y) for (int x = 0; x < o.w; ++x) if (uint8_t c = m[y * o.w + x]) { const int i = int(x / o.ppm / .005), j = int(y / o.ppm / .005); if (i < o.nx && j < o.ny) { o.mask[j * o.nx + i] = c == 4 ? 2 : c; o.dried[j * o.nx + i] = c == 4; } }
  return true;
}

// Camera: the flattened 0.40 m view, drawn from the robot's true position.
struct Camera {
  const World& w; const std::vector<uint8_t>& left; std::mt19937& g;
  static constexpr double far = ViewGeometry::kNear + ViewGeometry::kSize;
  std::vector<int8_t> a, b; TinyCnn net; uint8_t rgb[96 * 96 * 3]; uint8_t map[144];
  Camera(const World& w_, const std::vector<uint8_t>& l, std::mt19937& g_) : w(w_), left(l), g(g_), a(TinyCnn::kArena), b(TinyCnn::kArena), net(a.data(), b.data()) {}

  // Item hit by the ray to table point (px, py), or -1. part: 0 side, 1 top.
  int hit(double cx, double cy, double px, double py, int& part, double& across) const {
    int best = -1; double nearest = 1e9;
    for (size_t i = 0; i < w.things.size(); ++i) {
      const Thing& t = w.things[i]; if (t.kind == 2) continue;
      const double dx = t.x - cx, dy = t.y - cy, d = hypot(dx, dy), k = min(w.camH / max(w.camH - t.z, .001), 7.0);
      if (d > nearest) continue;
      const double ex = px - cx, ey = py - cy, tx = ex - dx * k, ty = ey - dy * k; const double R = t.r * 1.15 * k;
      bool in = false, top = hypot(tx, ty) < R;
      const double at = (ex * dx + ey * dy) / (d * d);
      for (double m : {1., 1.03, 1.08}) { const double q = max(1., min(k, at * m)); in |= hypot(ex - dx * q, ey - dy * q) < t.r * q * (1 + .15 * (q - 1) / max(.01, k - 1)); }
      if (in || top) { best = (int)i; nearest = d; part = top; across = (ex * -dy + ey * dx) / d / max(.01, t.r * hypot(ex, ey) / d); }
    }
    return best;
  }
  // What lies on a plate, u and v from its middle, 1 at the rim: rice, gravies, bread.
  static const float* food(const Thing& t, double u, double v) {
    static const float C[8][3] = {{238, 234, 220}, {176, 104, 36}, {222, 172, 54}, {66, 88, 34}, {196, 152, 98}, {168, 72, 22}, {232, 228, 206}, {180, 38, 22}};
    const double q = hypot(u, v); if (q > .86) return t.top;
    const unsigned h = unsigned(t.x * 1e4) + unsigned(t.y * 1e4); const int part = int((atan2(v, u) + kPi) / (2 * kPi) * 4) & 3;
    const double a = (part + .5) * kPi / 2 - kPi, d = hypot(u - .45 * cos(a), v - .45 * sin(a));
    return (h >> part & 7) != 7 && d < .34 ? C[(h / 7 + part * 3) & 7] : t.side;
  }
  void shoot(double x, double y, double th, bool labels) {
    const double c = cos(th), s = sin(th), cx = x + ViewGeometry::kCameraX * c, cy = y + ViewGeometry::kCameraX * s;
    if (labels) { truth(x, y, c, s, cx, cy); return; }
    std::normal_distribution<float> N(0, 4);
    const double q = .40 / 96;
    for (int r = 0; r < 96; ++r) { const double blur = 1 + .8 * (95 - r) / 95;
      for (int k = 0; k < 96; ++k) { float sum[3] = {};
        for (int m = 0; m < 4; ++m) {
          const double u = far - (r + .5 + ((m >> 1) - .5) * .5 * blur) * q, v = .20 - (k + .5 + ((m & 1) - .5) * .5 * blur) * q;
          const double px = x + u * c - v * s, py = y + u * s + v * c; float o[3]; int part = 0; double across = 0;
          const int i = hit(cx, cy, px, py, part, across);
          if (i >= 0) { const Thing& t = w.things[i]; const float* top = t.top;
            if (part && t.kind == 3) { const double z = min(w.camH / max(w.camH - t.z, .001), 7.0); top = food(t, (px - cx - (t.x - cx) * z) / (t.r * 1.15 * z), (py - cy - (t.y - cy) * z) / (t.r * 1.15 * z)); }
            for (int j = 0; j < 3; ++j) o[j] = part ? top[j] : t.side[j] * float(1 + .2 * max(-1., min(1., across))); }
          else if (px < 0 || py < 0 || px >= w.W || py >= w.H) { const int a_ = int(floor(px * 320)) & 127, b_ = int(floor(py * 320)) & 127; for (int j = 0; j < 3; ++j) o[j] = w.floor[3 * (b_ * 128 + a_) + j]; }
          else { const int a_ = min(int(px * w.ppm), w.w - 1), b_ = min(int(py * w.ppm), w.h - 1), i5 = min(int(px / .005), w.nx - 1), j5 = min(int(py / .005), w.ny - 1);
            if (!w.lifted.empty() && w.lifted[j5 * w.nx + i5] && !w.mask[j5 * w.nx + i5]) { const int c2 = (a_ + int(.14 * w.ppm)) % w.w; const uint8_t* p2 = w.clean.data() + 3 * (b_ * w.w + c2); for (int j = 0; j < 3; ++j) sum[j] += p2[j] * .25f; continue; }  // bare table: borrowed from 14 cm further on
            const uint8_t* p = ((!w.mask[j5 * w.nx + i5] || left[j5 * w.nx + i5]) ? w.dirty : w.clean).data() + 3 * (b_ * w.w + a_); for (int j = 0; j < 3; ++j) o[j] = p[j]; }
          for (int j = 0; j < 3; ++j) sum[j] += o[j] * .25f; }
        for (int j = 0; j < 3; ++j) rgb[3 * (r * 96 + k) + j] = (uint8_t)max(0.f, min(255.f, sum[j] + N(g))); } }
    if (*bad) spoil();
    net.run(rgb); memcpy(map, net.map, 144);
  }
  // A camera that stays bad for the whole run: ATSS_BAD=dim, blur, motion, greasy, flicker, glare, shadow, tint or all.
  const char* bad = getenv("ATSS_BAD") ? getenv("ATSS_BAD") : ""; std::mt19937 h{7};
  void spoil() {
    const std::string b = bad; const bool all = b == "all"; auto U = [&](double a, double z) { return std::uniform_real_distribution<double>(a, z)(h); };
    std::vector<float> f(rgb, rgb + 96 * 96 * 3); auto at = [&](int r, int k, int j) -> float& { return f[3 * (min(95, max(0, r)) * 96 + min(95, max(0, k))) + j]; };
    auto smear = [&](int dr, int dk, int n) { std::vector<float> o(f.size()); for (int r = 0; r < 96; ++r) for (int k = 0; k < 96; ++k) for (int j = 0; j < 3; ++j) { float a = 0; for (int m = -n; m <= n; ++m) a += at(r + m * dr, k + m * dk, j); o[3 * (r * 96 + k) + j] = a / (2 * n + 1); } f = o; };
    if (b == "blur") { smear(0, 1, 2); smear(1, 0, 2); }
    if (b == "motion" || all) { if (U(0, 1) < .5) smear(0, 1, 3); else smear(1, 0, 3); }
    const double phase = U(0, 6.28), gr = U(20, 75), gk = U(20, 75); std::normal_distribution<float> N(0, b == "dim" || all ? 9.f : 0.01f);
    for (int r = 0; r < 96; ++r) for (int k = 0; k < 96; ++k) for (int j = 0; j < 3; ++j) { float& v = f[3 * (r * 96 + k) + j];
      if (b == "greasy" || all) v = v * .62f + 60;                                                                                    // a film on the lens
      if (b == "flicker" || all) v *= float(1 + (all ? .2 : .35) * sin(r * .5 + phase));                                              // LED lamps and a rolling shutter
      if (b == "shadow") { if (hypot(r - gr, k - gk) < 28) v *= .4f; }                                                                // someone leans over the table
      if (b == "glare") v += float(230 * exp(-((r - gr) * (r - gr) + (k - gk) * (k - gk)) / 160));                                    // a lamp mirrored in the table
      if (b == "tint") v *= j == 0 ? 1.25f : j == 2 ? .7f : 1.f;                                                                      // warm evening light
      if (b == "dim" || all) v = v * (all ? .5f : .3f) + N(h);
      rgb[3 * (r * 96 + k) + j] = (uint8_t)max(0.f, min(255.f, v)); }
  }
  void truth(double x, double y, double c, double s, double cx, double cy) {
    for (int r = 0; r < 12; ++r) for (int k = 0; k < 12; ++k) { int n[6] = {};
      for (int a_ = 0; a_ < 8; ++a_) for (int b_ = 0; b_ < 8; ++b_) {
        const double u = far - (r + (a_ + .5) / 8) / 30, v = .20 - (k + (b_ + .5) / 8) / 30, px = x + u * c - v * s, py = y + u * s + v * c; int part; double ac;
        if (hit(cx, cy, px, py, part, ac) >= 0) { ++n[4]; continue; }
        if (px < 0 || py < 0 || px >= w.W || py >= w.H) { ++n[5]; continue; }
        bool tis = false; for (auto& t : w.things) tis |= t.kind == 2 && hypot(px - t.x, py - t.y) < t.r;
        if (tis) { ++n[3]; continue; }
        const int i = min(int(px / .005), w.nx - 1), j = min(int(py / .005), w.ny - 1); if (left[j * w.nx + i]) ++n[w.mask[j * w.nx + i]]; }
      map[r * 12 + k] = n[5] > 32 ? 5 : n[4] > 16 ? 4 : n[3] > 16 ? 3 : n[2] > 16 ? 2 : n[1] > 1 ? 1 : 0; }
  }
};

static double envd(const char* k, double d) { const char* v = getenv(k); return v ? atof(v) : d; }

static Result run(unsigned seed, const std::string& mode_, const std::string& scene, int trace) {
  const bool vac = mode_.rfind("vacuum", 0) == 0; const std::string mode = mode_ == "arm" ? "camera" : !vac ? mode_ : mode_.size() > 7 ? mode_.substr(7) : "camera";
  std::mt19937 g(seed);
  auto U = [&](double a, double b) { return std::uniform_real_distribution<double>(a, b)(g); };
  std::normal_distribution<double> N(0, 1);
  const bool bounce = mode == "bounce", cam = mode == "camera" || mode == "labels";
  static Controller c; c = Controller(); c.cfg.tool = vac ? Tool::Vacuum : Tool::Wiper;
  c.touchupEnabled = mode != "rows"; c.useSideCliffs = mode != "noside"; c.relocaliseEnabled = mode != "noreloc"; c.selfTest = Body::kRound && envd("ATSS_SELFTEST", 1) > 0; c.dockEnabled = Body::kDock && mode != "nodock";
  const bool dock = c.dockEnabled && !bounce; c.armFitted = dock && (mode_ == "arm" || envd("ATSS_ARM", 0) > 0); bool shut = false;
  World wd; Result res;
  if (scene == "worlds") { if (!load(wd, seed % 100000)) { fprintf(stderr, "no painted table %u: run python ml/worlds.py\n", seed % 100000); exit(2); } }
  else {
    wd.W = U(0.9, 1.6); wd.H = U(0.7, 1.0); wd.nx = int(wd.W / .005); wd.ny = int(wd.H / .005); wd.mask.assign(wd.nx * wd.ny, 0); wd.dried = wd.mask;
    const int n = scene == "cup" ? 1 : scene == "mess" ? 1 + int(U(0, 3)) : 0;
    for (int i = 0; i < n; ++i) for (int q = 0; q < 100; ++q) {
      const int kind = scene == "cup" ? 0 : (U(0, 1) < .55 ? 0 : U(0, 1) < .33 ? 1 : 2); const double r = kind == 1 ? U(.055, .075) : scene == "cup" ? .04 : U(.028, .045);
      const double x = U(.1, wd.W - .1), y = U(.1, wd.H - .1); bool ok = hypot(x - .225, y - .225) > .38 + r; for (auto& t : wd.things) ok &= hypot(x - t.x, y - t.y) > r + t.r + .08;
      if (ok) { wd.things.push_back({kind, x, y, r, kind == 2 ? 0 : kind == 1 ? .05 : U(.07, .15), {}, {}}); break; } }
    if (scene == "mess") for (int i = 0; i < 4; ++i) { const double x = U(0, wd.W), y = U(0, wd.H), r = U(.02, .07); const int k = 1 + int(U(0, 2));
      for (int b = 0; b < wd.ny; ++b) for (int a = 0; a < wd.nx; ++a) if (hypot((a + .5) * .005 - x, (b + .5) * .005 - y) < r && (k == 2 || U(0, 1) < .3)) wd.mask[b * wd.nx + a] = (uint8_t)k; }
  }
  const double W = wd.W, H = wd.H;
  // What the operator types and how they place the robot are both imperfect.
  c.start((float)(W + U(-.01, .01)), (float)(H + U(-.01, .01)));
  const double sl = envd("ATSS_SLOPPY", 1);
  const double m0 = c.cfg.safeMargin, track = c.cfg.track;
  double x = m0 + sl * U(-.02, .02), y = m0 + sl * U(-.02, .02), th = sl * U(-.05, .05);
  x = max(x, Body::kWheelY + .02); y = max(y, Body::kWheelY + .02);  // nobody lets go of it with a wheel over the edge
  if (dock) { x = Body::kDockX; U(0, 1); }  // in the cradle of its container, which someone has pushed onto the edge
  double ex[kCliffs], ey[kCliffs]; for (int i = 0; i < kCliffs; ++i) { ex[i] = kCliffPos[i].x + .0015 * N(g); ey[i] = kCliffPos[i].y + .0015 * N(g); }  // sensors are not exactly where they should be
  // Container: clamped at (0, podY), behind the robot.
  // Assumed: its guides take the robot in within 12 mm sideways and 6 degrees.
  bool latched = dock, clamped = false; double podY = 0, prank = envd("ATSS_PRANK", 0);  // 1: someone takes the container after a minute. Otherwise: moved by this many metres
  const double click = max(.0005, .002 + .001 * N(g));
  const double scL = 1 + .01 * N(g), scR = 1 + .01 * N(g);  // wheel diameter error
  const double bias = .003 * envd("ATSS_GYRO", 1) * N(g), gscale = 1 + .012 * envd("ATSS_GYRO", 1) * N(g), slip = .015 * envd("ATSS_SLIP", 1), eyeDies = envd("ATSS_EYE_DIES", 1e9), encDies = envd("ATSS_ENCODER_DIES", 1e9), gyroDies = envd("ATSS_GYRO_DIES", 1e9); const int dead = (int)envd("ATSS_DEAD", -1);
  // Sunlight on the table that blinds the edge sensors: they report an edge there. A guest puts a cup down after a minute.
  std::mt19937 g2(seed ^ 77); auto U2 = [&](double a, double b) { return std::uniform_real_distribution<double>(a, b)(g2); };
  const double sun = envd("ATSS_SUN", 0), sunX = U2(.35, W - .15), sunY = U2(.35, H - .1); bool guest = envd("ATSS_GUEST", 0) > 0;                          // gyro bias left after calibration, rad/s
  const double dt = .001, tau = .06, brakeTau = .015, tick = 2 * kPi * .03 / Config{}.ticksPerRev, period = envd("ATSS_FRAME", .3);  // assumed: picture to map on the Raspberry Pi. ESP32-CAM: ATSS_FRAME=.8
 
  double wound = 0, vl = 0, vr = 0, encL = 0, encR = 0, repL = 0, repR = 0, slipL = 1, slipR = 1, t = 0;
  const int nx = wd.nx, ny = wd.ny;
  std::vector<uint8_t> grid(nx * ny, 0), left(nx * ny); std::vector<float> last(nx * ny, -9); std::vector<uint8_t> pass(nx * ny, 0);
  for (int i = 0; i < nx * ny; ++i) left[i] = wd.mask[i] != 0;
  Camera eye(wd, left, g); uint8_t shown[144]; double readyAt = -1; const unsigned salt = g();
  uint16_t feels = 0, felt = 0; const bool feel = envd("ATSS_FEELERS", 1) > 0;  // read every 20 ms
  uint8_t hist = 0, deb = 0, bump = 0; bool brake = true, on[8] = {};
  const int half = int(c.cfg.rollerWidth / 2 / .005 + .5); long nCov = 0; Outputs out; double beepFrom = -1;
  // Battery: 32 Wh. Assumed draw 6 W standing, 16 W driving, 10 W more for the fan; 32 W into the battery on the container if it has power.
  double wh = 32 * envd("ATSS_BATTERY", .9); const bool plug = dock && envd("ATSS_CHARGER", 1) > 0; State was = State::Idle; double bTimer = 0, bTurn = 0; int bMode = 0;
  if (trace == 1) { printf("# W=%.4f H=%.4f\n", W, H); for (auto& q : wd.things) printf("# item %d %.4f %.4f %.4f\n", q.kind, q.x, q.y, q.r); }
  auto takes = [&](int i) { return vac ? wd.mask[i] == 1 : wd.mask[i] != 0; };  // dirt this version is meant for
  std::vector<uint8_t> wet(nx * ny, 0); long wetAll = 0; for (int i = 0; i < nx * ny; ++i) wetAll += wd.mask[i] == 2 && !wd.dried[i];  // a dried stain does a vacuum no harm
  auto tally = [&] {  // state of the table when the robot first reports it is finished
    long all = 0, rest = 0; for (int i = 0; i < nx * ny; ++i) { all += takes(i); rest += takes(i) && left[i]; }
    res.dirt1 = all ? 1 - double(rest) / all : 1; res.wipes = c.touchups(); res.looks = c.looks(); res.items = (int)wd.things.size();
    std::vector<char> used(wd.things.size(), 0);
    for (int i = 0; i < c.items.n; ++i) { const Item& q = c.items.item[i]; if (!q.confirmed()) continue; bool ok = false;
      for (size_t j = 0; j < wd.things.size() && !ok; ++j) if (!used[j] && hypot(q.x - wd.things[j].x, q.y - wd.things[j].y) < .08 + wd.things[j].r) used[j] = ok = true;
      if (ok || q.kind() != 2) ++(ok ? res.found : res.wrong); }
  };
  auto lift = [&](const Thing& q) { wd.lifted.resize(nx * ny, 0); for (int j = 0; j < ny; ++j) for (int i = 0; i < nx; ++i) if (hypot((i + .5) * .005 - q.x, (j + .5) * .005 - q.y) < 1.5 * q.r + .01) wd.lifted[j * nx + i] = 1; };
  for (long k = 0; t < (res.t1 > 0 ? 840 : 420) + 1500 * res.charges && !res.fell; ++k, t += dt) {
    const double ct = cos(th), st = sin(th);
    uint8_t raw = 0;
    for (int i = 0; i < kCliffs; ++i) {  // the robot's edge sensors
      const double px = x + ex[i] * ct - ey[i] * st, py = y + ex[i] * st + ey[i] * ct;
      if (clamped && px > -.03 && px < .017 && fabs(py - podY) < .055) continue;  // the clamp plate looks like table
      if (px < 0 || py < 0 || px > W || py > H) raw |= 1 << i;
      if (sun > 0 && hypot(px - sunX, py - sunY) < sun) raw |= 1 << i;
    }
    if (dead >= 0) raw &= ~(1 << dead);  // a sensor that always sees table
    if (U(0, 1) < 2e-5) raw ^= 1 << (g() % kCliffs);  // single-sample glitch
    deb = raw & hist; hist = raw;                     // two consecutive 1 ms samples
    if (!bounce && c.safetyTrip(deb)) brake = true;
    if (guest && t > 60) for (int tries = 0; tries < 50 && guest; ++tries) { const double a = U2(.05, W - .05), b = U2(.05, H - .05); bool ok = hypot(a - x, b - y) > .22 && hypot(a, b - podY) > .35 && wd.things.size() < 8;
      for (auto& q : wd.things) ok &= hypot(a - q.x, b - q.y) > .16; if (ok) { wd.things.push_back({0, a, b, .036, .1, {200, 60, 50}, {60, 35, 20}}); guest = false; } }
    if (vac && feel) { feels = 0;  // steel strips that touch the table: fresh liquid only, dried stains do not conduct
      for (int i = 0; i < kFeelers; ++i) { const double px = x + kFeelerPos[i].x * ct - kFeelerPos[i].y * st, py = y + kFeelerPos[i].x * st + kFeelerPos[i].y * ct; const int a = int(floor(px / .005)), b = int(floor(py / .005));
        if (a >= 0 && b >= 0 && a < nx && b < ny && wd.mask[b * nx + a] == 2 && left[b * nx + a] && !wd.dried[b * nx + a]) feels |= 1 << i; } }
    bump = 0;
    for (size_t i = 0; i < wd.things.size(); ++i) { const Thing& q = wd.things[i];
      const double fx = (q.x - x) * ct + (q.y - y) * st, fy = -(q.x - x) * st + (q.y - y) * ct;
      if (q.kind != 2 && fx > 0 && Body::gap(float(fx), float(fy)) < q.r) bump |= fy > .03 ? 1 : fy < -.03 ? 2 : 3;
      const bool now = Body::gap(float(fx), float(fy)) < q.r;
      if (now && !on[i]) ++(q.kind == 2 ? res.tissue : res.touches);
      on[i] = now; }
    if (k % 10 == 0) {
      if (k % 200 == 0) { slipL = 1 - fabs(slip * N(g)); slipR = 1 - fabs(slip * N(g)); }
      const double ql = floor(encL / tick) * tick, qr = floor(encR / tick) * tick;
      Inputs in; in.dLeft = float(ql - repL); in.dRight = float(qr - repR); repL = ql; repR = qr; if (t >= encDies) (seed & 1 ? in.dLeft : in.dRight) = 0;
      in.gyroZ = float((vr * slipR - vl * slipL) / track * gscale + bias + .004 * N(g)); if (t >= gyroDies) in.gyroZ = 0; in.cliff = deb; in.bumper = bump; if (k % 20 == 0) felt = feels; in.wet = felt; in.docked = latched; in.battery = float(wh / 32); in.power = latched && clamped && plug;
      wh = min(32., max(0., wh - (out.fan ? 10 * .01 / 3600 : 0) + (in.power ? 32. : fabs(vl) + fabs(vr) > .01 ? -16. : -6.) * .01 / 3600));
      if (c.state() == State::Charge && was != State::Charge) ++res.charges;
      was = c.state(); if (trace == 1 && k % 1000 == 0) printf("B,%.1f,%.4f,%d\n", t, wh / 32, in.power);
      if (cam) {  // a picture now, its map one network run later, then the next picture
        if (readyAt >= 0 && t >= readyAt && t < eyeDies) { memcpy(shown, eye.map, 144); in.view = shown; in.shot = true; in.shotAge = float(period); readyAt = -1;
          if (trace == 2) { fwrite(eye.rgb, 1, sizeof eye.rgb, stdout); fwrite(eye.map, 1, 144, stdout); } }
        if (readyAt < 0) { eye.shoot(x, y, th, mode == "labels"); readyAt = t + period; if (trace == 1) printf("V,%.2f,%.4f,%.4f,%.4f\n", t, x, y, th); }
      }
      if (bounce) {  // straight, back up, random turn
        out.brake = false; double v = 0, w = 0; bTimer -= .01;
        if (bMode == 0) { v = .25; if (deb || bump) { bMode = 1; bTimer = .5; } }
        else if (bMode == 1) { v = -.1; if (bTimer <= 0) { bMode = 2; bTurn = U(1.6, 3.6) * (g() & 1 ? 1 : -1); bTimer = fabs(bTurn) / 1.6; } }
        else { w = bTurn > 0 ? 1.6 : -1.6; if (bTimer <= 0) bMode = 0; }
        out.wheels = inverseKinematics((float)v, (float)w, c.cfg.track);
        if (t >= 180) break;
      } else { out = c.step(in, .01f); if (c.state() == State::Fault) break;
        if (c.state() == State::Done && trace && beepFrom < 0) beepFrom = t;  // let the replay show it calling for a few seconds
        if (c.state() == State::Done && !(trace && t < beepFrom + 5)) { beepFrom = -1; if (res.t1 > 0) break; tally(); res.t1 = t; if (dock) { res.docked = latched; res.landings = c.landings(); } if (!c.itemsRemoved()) break; for (auto& q : wd.things) if (q.kind == 2) lift(q); wd.things.clear(); if (vac) felt = 0; if (vac) for (int i = 0; i < nx * ny; ++i) if (wd.mask[i] == 2 && left[i]) { left[i] = 0; if (trace == 1) printf("W,%d,%d,%.1f\n", i % nx, i / nx, t); }
          if (trace == 1) printf("H,%.1f\n", t); } }  // a person lifts the listed items, and for the vacuum version wipes the spills, once
      brake = out.brake;
      if (c.state() == State::Arm) {  // the fingers close: do they stand on a tissue, 2 cm or more from its rim? Assumed: they then get hold of it 85 times in 100
        if (c.arm.closed() && !shut && c.arm.job() == Arm::Job::Pick) { ++res.reached;
          for (size_t i = 0; i < wd.things.size(); ++i) { const Thing q = wd.things[i]; const double fx = (q.x - x) * ct + (q.y - y) * st, fy = -(q.x - x) * st + (q.y - y) * ct;
            if (q.kind == 2 && hypot(fx - ArmGeometry::kPickX, fy - ArmGeometry::kY) < max(.02, q.r - .02) && U2(0, 1) < .85) { lift(q); wd.things.erase(wd.things.begin() + i); for (size_t m = i; m < 7; ++m) on[m] = on[m + 1]; ++res.binned; if (trace == 1) printf("G,%.2f,%.3f,%.3f,%.3f\n", t, q.x, q.y, q.r); break; } } }
        shut = c.arm.closed(); if (trace == 1 && k % 100 == 0) printf("R,%.2f,%.0f,%.0f,%.0f,%.2f\n", t, c.arm.now.shoulder, c.arm.now.elbow, c.arm.now.wrist, c.arm.now.grip);
      } else shut = false;
      if (trace == 1 && k % 100 == 0) { int d = 0; for (auto q : left) d += q; printf("T,%.2f,%.4f,%.4f,%.4f,%d,%d,", t, x, y, th, (int)c.state(), d);
        for (int i = 0; i < c.items.n; ++i) if (c.items.item[i].confirmed()) printf("%.3f %.3f %.3f %d;", c.items.item[i].x, c.items.item[i].y, c.items.item[i].r, c.items.item[i].kind()); puts(""); }
      for (int a = -3; a <= 3; ++a) for (int b = -half; b <= half; ++b) {
        const double lx = c.cfg.rollerX + a * .005, ly = b * .005, px = x + lx * ct - ly * st, py = y + lx * st + ly * ct;
        const int i = int(floor(px / .005)), j = int(floor(py / .005)); if (i < 0 || j < 0 || i >= nx || j >= ny) continue;
        const int q = j * nx + i; if (!grid[q]) { grid[q] = 1; ++nCov; }
        if (vac && wd.mask[q] == 2 && !wd.dried[q] && left[q] && !wet[q]) { wet[q] = 1; res.wet += 1. / wetAll; }  // sucking up liquid
        if (left[q] && t - last[q] > 1.5 && takes(q)) {  // assumed: one pass lifts 90% of crumbs (vacuum: 97%), 60% of a fresh spill and 30% of a dried one, in 15 mm patches
          const unsigned h = (salt ^ (unsigned)(i / 3 * 73856093) ^ (unsigned)(j / 3 * 19349663) ^ (unsigned)(++pass[q] * 83492791)) * 2654435761u;
          if (h / 4294967296.0 < (wd.mask[q] == 2 ? (wd.dried[q] ? .3 : .6) : vac ? .97 : .9)) { left[q] = 0; if (trace == 1) printf("W,%d,%d,%.1f\n", i, j, t); } }
        last[q] = (float)t; }
      if (res.t95 > 1e8 && double(nCov) / (nx * ny) >= .95) res.t95 = t;
    }
    double tl = brake ? 0 : out.wheels.l, tr = brake ? 0 : out.wheels.r; const double tc = brake ? brakeTau : tau;
    if (t >= encDies) { double& q = seed & 1 ? tl : tr; wound = brake ? 0 : wound + q * dt; q = max(-.41, min(.41, q + .41 * (1.5 * q + 6 * wound))); }  // the firmware's speed control sees no movement and gives this wheel more and more
    vl += (tl - vl) * dt / tc; vr += (tr - vr) * dt / tc;
    encL += vl * dt * scL; encR += vr * dt * scR;
    const double gl = vl * slipL, gr = vr * slipR, v = (gl + gr) / 2;
    x += v * ct * dt; y += v * st * dt; th += (gr - gl) / track * dt;
    if (dock) { const double bx = x - Body::kDockX * cos(th), by = y - Body::kDockX * sin(th);  // where the robot's latch is
      if (!clamped && bx >= 0) { clamped = true; podY = by; if (trace == 1) printf("P,%.2f,%.4f\n", t, podY); }
      if (prank && clamped && !latched && t > 60) { podY = prank == 1 ? 99 : podY + prank; prank = 0; }
      if (clamped && latched && bx > click) latched = false;
      else if (clamped && !latched && bx <= 0 && fabs(by - podY) < .07) {
        if (c.state() == State::Home) res.miss = max(res.miss, fabs(by - podY));
        if (fabs(by - podY) <= .012 && fabs(remainder(th, 2 * kPi)) <= .105) latched = true;
        x -= bx; } }  // it cannot be pushed further back
    const double pts[3][2] = {{0, Body::kWheelY}, {0, -Body::kWheelY}, {Body::kCasterX, 0}};
    for (auto& p : pts) {
      const double px = x + p[0] * ct - p[1] * st, py = y + p[0] * st + p[1] * ct;
      const double m = min(min(px, W - px), min(py, H - py)); res.margin = min(res.margin, m); if (m < 0) res.fell = true; }
  }
  long all = 0, rest = 0; for (int i = 0; i < nx * ny; ++i) { all += takes(i); rest += takes(i) && left[i]; }
  res.dirt = all ? 1 - double(rest) / all : 1; res.cover = double(nCov) / (nx * ny); res.t = t; res.st = c.state(); res.f = c.fault(); res.home = dock && latched && c.state() == State::Done;
  if (res.dirt1 < 0) { tally(); res.t1 = t; }
  return res;
}

int main(int argc, char** argv) {
  const std::string a1 = argc > 1 ? argv[1] : "100", a2 = argc > 2 ? argv[2] : "full", a3 = argc > 3 ? argv[3] : "clear";
  if (a1 == "trace" || a1 == "views") {
#ifdef _WIN32
    if (a1 == "views") _setmode(_fileno(stdout), _O_BINARY);
#endif
    run((unsigned)atoi(a2.c_str()), a3, argc > 4 ? argv[4] : "clear", a1 == "trace" ? 1 : 2); return 0;
  }
  const unsigned base = (unsigned)envd("ATSS_SEED", 1000);
  puts("cover,dirt,fell,done,fault,t,t95,margin,touches,tissue,items,found,wrong,wipes,looks,dirt1,t1,docked,landings,miss_mm,charges,wet,home,binned,reached");
  for (int s = 0; s < atoi(a1.c_str()); ++s) { const Result r = run(base + s, a2, a3, 0);
    printf("%.4f,%.4f,%d,%d,%d,%.1f,%.1f,%.4f,%d,%d,%d,%d,%d,%d,%d,%.4f,%.1f,%d,%d,%.1f,%d,%.4f,%d,%d,%d\n", r.cover, r.dirt, r.fell, r.st == State::Done, r.st == State::Fault ? (int)r.f : 0, r.t, r.t95, r.margin, r.touches, r.tissue, r.items, r.found, r.wrong, r.wipes, r.looks, r.dirt1, r.t1, r.docked, r.landings, r.miss * 1000, r.charges, r.wet, r.home, r.binned, r.reached); }
}
