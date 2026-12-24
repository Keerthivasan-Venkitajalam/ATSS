// Host tests for everything the ESP32 runs apart from pin access.
#include <cmath>
#include <cstdio>
#include <cstring>
#include <string>
#include "atss/controller.hpp"
#include "atss/link.hpp"
using namespace atss;
static int fails = 0, checks = 0;
#define CHECK(c) do { ++checks; if (!(c)) { ++fails; printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); } } while (0)
static bool near(float a, float b, float e) { return std::fabs(a - b) <= e; }

int main() {
  { auto w = inverseKinematics(.2f, 1.f, .314f); CHECK(near(w.l, .043f, 1e-4f) && near(w.r, .357f, 1e-4f)); }
  { Odometry o; for (int i = 0; i < 1000; ++i) o.update(.001f, .001f, 0, .01f, .314f, .98f); CHECK(near(o.pose.x, 1, 1e-3f) && near(o.pose.y, 0, 1e-4f)); }
  { Odometry o; const float d = .157f * kPi / 1000; for (int i = 0; i < 1000; ++i) o.update(-d, d, kPi / 10, .01f, .314f, .98f); CHECK(near(std::fabs(o.pose.th), kPi, .01f)); }
  { Pid p(1, 5, 0, 1); float y = 0; for (int i = 0; i < 2000; ++i) y += (p.update(.5f, y, .01f) - y) * .1f; CHECK(near(y, .5f, .01f)); }
  { Pid p(1, 5, 0, 1); for (int i = 0; i < 1000; ++i) p.update(10, 0, .01f); int n = 0; while (p.update(0, 1, .01f) > 0 && n < 100) ++n; CHECK(n < 30); }  // no wind-up
  { Quadrature q; const bool s[4][2] = {{0,0},{0,1},{1,1},{1,0}}; for (int i = 1; i <= 40; ++i) q.update(s[i % 4][0], s[i % 4][1]); CHECK(q.count == 40 && q.errors == 0);
    for (int i = 39; i >= 0; --i) q.update(s[i % 4][0], s[i % 4][1]);
    CHECK(q.count == 0); q.update(1, 1); CHECK(q.errors == 1); }

  { Controller c; CHECK(!c.start(.3f, .3f) && c.fault() == Fault::BadTable); CHECK(!c.start(9, 9)); CHECK(!c.start(NAN, 1)); CHECK(c.step({}, .01f).brake); }
  { Controller c; CHECK(c.step({}, .01f).brake); CHECK(!c.safetyTrip(0xFF)); }  // idle: nothing to stop
  { Controller c; c.squareUp = c.dockEnabled = false; c.start(1.2f, .8f); Outputs o; for (int i = 0; i < 5; ++i) o = c.step({}, .01f); CHECK(!o.brake && o.wheels.l > 0);
    for (int b = 0; b < kCliffs; ++b) { Controller k; k.squareUp = k.dockEnabled = false; k.start(1.2f, .8f); for (int i = 0; i < 5; ++i) k.step({}, .01f); if (kRearMask >> b & 1) continue; CHECK(k.safetyTrip((uint8_t)(1 << b))); CHECK(k.step({}, .01f).brake); }  // any one sensor brakes; the rear one matters only in reverse
    c.stop(); CHECK(c.step({}, .01f).brake); }
  { Controller c; c.start(1.2f, .8f); Inputs in; in.cliff = 0xFF; Outputs o; int moved = 0; for (int i = 0; i < 60000; ++i) { o = c.step(in, .01f); if (o.wheels.l > .001f && o.wheels.r > .001f) ++moved; }
    CHECK(c.state() == State::Fault); CHECK(moved <= 1); }  // lifted off the table: never drives forward, ends in FAULT
  { Controller c; c.start(1.2f, .8f); for (int i = 0; i < 10000; ++i) c.step({}, .01f); CHECK(c.state() == State::Fault && c.fault() == Fault::Stuck); }  // wheels jammed

  // ---- serial link
  { uint8_t m[kMapCells]; for (int i = 0; i < kMapCells; ++i) m[i] = (uint8_t)(i * 5 % 8);
    char l[kLineMax]; const int n = encodeMap(l, m); CHECK(n == (int)strlen(l) && n < kLineMax);
    auto send = [](LinkReader& r, const std::string& t) { LinkReader::Event e = LinkReader::None; for (char c : t) { const auto q = r.feed(c); if (q) e = q; } return e; };
    LinkReader r; CHECK(send(r, l) == LinkReader::Map && !memcmp(r.map, m, sizeof m));
    char s[16]; encodeShot(s, sizeof s); CHECK(send(r, s) == LinkReader::Shot && r.ageMs == 0);
    for (int age : {0, 7, 312, 9999}) { encodeShot(s, sizeof s, age); CHECK(send(r, s) == LinkReader::Shot && r.ageMs == age); }
    encodeShot(s, sizeof s, 312); s[4] ^= 1; CHECK(send(r, s) == LinkReader::None);
    CHECK(send(r, std::string("$M,0120") + l) == LinkReader::Map);  // cut-off line, then a good one
    for (int i = 0; i < n - 1; ++i) { std::string t(l); t[i] ^= 1; LinkReader q; ++checks; if (send(q, t) != LinkReader::None) { ++fails; printf("FAIL corrupt byte %d accepted\n", i); } }
    for (const char* t : {"\n", "$\n", "$C\n", "$C*00\n", "garbage*\n", "$M,*4D\n"}) CHECK(send(r, t) == LinkReader::None);
    CHECK(send(r, std::string(5000, 'x') + "\n") == LinkReader::None); }

  // ---- perception
  auto view = [](std::initializer_list<int> cells, Seen c) { static uint8_t v[144]; memset(v, 0, sizeof v); for (int i : cells) v[i] = (uint8_t)c; return v; };
  const Pose at{0.3f, 0.4f, 0};
  auto none = [](float, float, float) {};
  { ItemList l; const uint8_t* v = view({65, 66, 77, 78}, Seen::Object); l.look(v, at, 1.2f, .8f, none);  // rows 5-6, cols 5-6
    CHECK(l.n == 1 && l.any() && near(l.item[0].x, at.x + ViewGeometry::x(5) - .01f, .02f) && near(l.item[0].y, .4f, .02f) && !l.item[0].tissue());
    int gone = 0; for (int i = 0; i < 10; ++i) l.look(view({}, Seen::Clean), at, 1.2f, .8f, [&](float, float, float) { ++gone; }); CHECK(l.n == 0 && gone == 1); }
  { ItemList l; l.look(view({65}, Seen::Object), at, 1.2f, .8f, none); CHECK(l.n == 1 && !l.any()); }                       // one cell is not enough
  { ItemList l; for (int i = 0; i < 3; ++i) l.look(view({65, 66, 77}, Seen::Object), {1.1f, .4f, 0}, 1.2f, .8f, none); CHECK(l.n == 0); }  // off the table
  { ItemList l; l.look(view({5, 6, 17, 18, 29, 30, 41, 42, 53, 54}, Seen::Object), at, 1.2f, .8f, none); CHECK(l.n == 1 && l.item[0].x > at.x + ViewGeometry::x(4) && l.item[0].x < at.x + ViewGeometry::x(2)); }  // tall cup: its foot is the near end
  { ItemList l; for (int i = 0; i < 3; ++i) l.look(view({65, 66, 77}, Seen::Tissue), at, 1.2f, .8f, none); CHECK(l.any() && l.item[0].tissue()); }
  { CoverageMap m; m.reset(1.2f, .8f); Config c; const float ahead = at.x + ViewGeometry::x(5) - .01f; const int i = (int)(ahead / .025f), j = 16;  // straight ahead of `at`
    m.look(view({65, 66, 77, 78}, Seen::Spill), at); CHECK(!m.dirty(i, j)); m.look(view({65, 66, 77, 78}, Seen::Spill), at); CHECK(m.dirty(i, j) && !m.settled(i, j));
    const Pose over{ahead - c.rollerX, .41f, 0}; m.markRoller(over, c); CHECK(m.settled(i, j) && m.unchecked(i, j));                // wiped, now wants a second look
    m.look(view({}, Seen::Clean), at); CHECK(!m.unchecked(i, j) && m.settled(i, j));                                                // looked clean
    for (int k = 0; k < 9; ++k) { m.look(view({65, 66, 77, 78}, Seen::Spill), at); m.look(view({65, 66, 77, 78}, Seen::Spill), at); m.markRoller(over, c); }
    m.look(view({65, 66, 77, 78}, Seen::Spill), at); m.look(view({65, 66, 77, 78}, Seen::Spill), at); CHECK(m.settled(i, j)); }     // a permanent stain is not scrubbed for ever

  // ---- planner: every step of every route must keep the body clear of the item
  { static Planner p; static CoverageMap m; const Config c; int routes = 0; float closest = 9;
    for (int k = 0; k < 60; ++k) {
      const float cx = .15f + .017f * k, cy = .1f + .6f * (k * 7 % 60) / 60; if (hypotf(cx - .225f, cy - .225f) < .42f) continue;
      ItemList l; l.touch(cx, cy); m.reset(1.2f, .8f); const Pose s{.225f, .225f, 0};
      if (!p.explore(s, l, 1.2f, .8f, c, c.safeMargin - .02f, c.safeMargin - .02f) || !p.stroke(m, c)) continue;
      ++routes; Pose q = s;
      for (int i = 0; i < p.length; ++i) { const Waypoint& w = p.route[i]; const float d = wrapPi(w.th - q.th);
        for (int a = 0; a <= 20; ++a) closest = fminf(closest, Planner::gap(l.item[0], q.x, q.y, cosf(q.th + d * a / 20), sinf(q.th + d * a / 20)));
        const float ex = w.kind == Waypoint::Stroke ? w.x + w.len * cosf(w.th) : w.x, ey = w.kind == Waypoint::Stroke ? w.y + w.len * sinf(w.th) : w.y;
        for (int a = 0; a <= 40; ++a) closest = fminf(closest, Planner::gap(l.item[0], q.x + (ex - q.x) * a / 40, q.y + (ey - q.y) * a / 40, cosf(w.th), sinf(w.th)));
        q = {ex, ey, w.th}; } }
    CHECK(routes > 30); CHECK(closest > 0); }
  { Controller c; CHECK(!c.itemsRemoved()); }

  // ---- a turn begins while the robot still rolls forward: an edge in front must stop it then, but not once it has turned
  { Controller c; c.dockEnabled = c.squareUp = false; c.start(1.2f, .8f); Inputs in; bool drove = false; int turns = 0;
    for (int i = 0; i < 6000 && turns < 4; ++i) {
      const State was = c.state(); const Outputs o = c.step(in, .01f); in.dLeft = o.brake ? 0 : o.wheels.l * .01f; in.dRight = o.brake ? 0 : o.wheels.r * .01f; in.gyroZ = (in.dRight - in.dLeft) / c.cfg.track / .01f;
      if (was == State::Drive && c.state() == State::Rotate) {
        drove = true; ++turns; const float th = c.odo.pose.th; Controller d = c; CHECK(d.safetyTrip(1) && d.state() == State::EdgeStop);
        Controller e = c; Inputs q; q.dLeft = -.002f; q.dRight = .002f; q.gyroZ = .004f / c.cfg.track / .01f;
        while (fabsf(wrapPi(e.odo.pose.th - th)) < .2f) e.step(q, .01f);
        if (e.state() == State::Rotate) CHECK(!e.safetyTrip(1)); } }
    CHECK(drove); }

  // ---- container
  if (Body::kDock) {
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; in.dLeft = in.dRight = .0005f; Outputs o; for (int i = 0; i < 50; ++i) { o = c.step({0, 0, 0, 0, 0, true}, .01f); CHECK(o.brake); }  // waits for hands to let go
      for (int i = 0; i < 400; ++i) c.step(in, .01f);
      CHECK(c.fault() == Fault::NoClip); }                       // never clicked onto the edge
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; for (int i = 0; i < 110; ++i) c.step(in, .01f); CHECK(c.state() == State::Launch); CHECK(c.safetyTrip(1) && c.state() == State::Fault); }
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; in.dLeft = in.dRight = .0005f; for (int i = 0; i < 400; ++i) CHECK(!c.step(in, .01f).push); }  // the blade stays in front while driving
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; in.battery = .1f; for (int i = 0; i < 200; ++i) c.step(in, .01f); CHECK(c.fault() == Fault::LowBattery); }  // will not set off empty
    int n = 0; bool was = false; for (int i = 0; i < 2000; ++i) { const bool b = Controller::beepBeep(i * .01f); n += b && !was; was = b; } CHECK(n == 6); }  // beep beep, three times
  printf("%d checks, %d failed\n", checks, fails); return fails != 0;
}
