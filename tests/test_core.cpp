// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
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
    char s[16];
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
    CHECK(l.n == 1 && l.any() && near(l.item[0].x, at.x + ViewGeometry::x(5) - .01f, .02f) && near(l.item[0].y, .4f, .02f) && l.item[0].kind() != 1);
    int gone = 0; for (int i = 0; i < 10; ++i) l.look(view({}, Seen::Clean), at, 1.2f, .8f, [&](float, float, float) { ++gone; }); CHECK(l.n == 0 && gone == 1); }
  { ItemList l; l.look(view({65}, Seen::Object), at, 1.2f, .8f, none); CHECK(l.n == 1 && !l.any()); }                       // one cell is not enough
  { ItemList l; for (int i = 0; i < 3; ++i) l.look(view({65, 66, 77}, Seen::Object), {1.1f, .4f, 0}, 1.2f, .8f, none); CHECK(l.n == 0); }  // off the table
  { ItemList l; l.look(view({5, 6, 17, 18, 29, 30, 41, 42, 53, 54}, Seen::Object), at, 1.2f, .8f, none); CHECK(l.n == 1 && l.item[0].x > at.x + ViewGeometry::x(4) && l.item[0].x < at.x + ViewGeometry::x(2)); }  // tall cup: its foot is the near end
  { ItemList l; for (int i = 0; i < 3; ++i) l.look(view({65, 66, 77}, Seen::Tissue), at, 1.2f, .8f, none); CHECK(l.any() && l.item[0].kind() == 1); }
  // What shows up in few of its pictures is not a cup: the robot stops driving around it. A cup that is always there stays, and so does what the bumper felt.
  for (int kind = 0; kind < 3; ++kind) { ItemList l; int gone = 0; if (kind == 2) l.touch(at.x + ViewGeometry::x(5) - .01f, .4f);
    for (int i = 0; i < 3; ++i) l.look(view({65, 66, 77, 78}, Seen::Object), at, 1.2f, .8f, none);
    CHECK(l.any());
    for (int i = 0; i < 12; ++i) l.look(kind == 1 || i % 6 == 5 ? view({65, 66, 77, 78}, Seen::Object) : view({52, 53, 54, 64, 76, 88, 67, 79, 89, 90, 91}, Seen::Unknown), at, 1.2f, .8f, [&](float, float, float) { ++gone; });  // unsure cells around it, so its score stays up
    CHECK(l.any() == (kind > 0)); CHECK((gone > 0) == (kind == 0)); }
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
      in.cliff = 0;
      for (int k = 0; k < kCliffs; ++k) {
        const Pose& p = c.odo.pose; const float x = p.x + kCliffPos[k].x * cosf(p.th) - kCliffPos[k].y * sinf(p.th), y = p.y + kCliffPos[k].x * sinf(p.th) + kCliffPos[k].y * cosf(p.th);
        if (x < 0 || y < 0 || x > 1.2f || y > .8f) in.cliff |= (uint8_t)(1 << k); }
      const State was = c.state(); const Outputs o = c.step(in, .01f); in.dLeft = o.brake ? 0 : o.wheels.l * .01f; in.dRight = o.brake ? 0 : o.wheels.r * .01f; in.gyroZ = (in.dRight - in.dLeft) / c.cfg.track / .01f;
      if (was == State::Drive && c.state() == State::Rotate) {
        drove = true; ++turns; const float th = c.odo.pose.th; Controller d = c; CHECK(d.safetyTrip(1) && d.state() == State::EdgeStop);
        Controller e = c; Inputs q; q.dLeft = -.002f; q.dRight = .002f; q.gyroZ = .004f / c.cfg.track / .01f;
        while (fabsf(wrapPi(e.odo.pose.th - th)) < .2f) e.step(q, .01f);
        if (e.state() == State::Rotate) CHECK(!e.safetyTrip(1)); } }
    CHECK(drove); }

  // ---- another table against a far side (bits: 1 far end, 2 far side): no sensor sees that edge. The wheels turn the robot 1% more than
  // they tell, and no wheel may leave the table. The next run, on a free table, must not remember it.
  for (int hidden = 1; hidden < 4; ++hidden) {
    static Controller c; float wiped[2] = {0, 0};
    for (int run = 0; run < 2; ++run) {
      c = run ? c : Controller(); c.dockEnabled = c.squareUp = false; c.start(1.2f, .8f); Inputs in; Pose p = c.odo.pose; float room = 9;
      for (int i = 0; i < 60000 && c.state() != State::Done && c.state() != State::Fault; ++i) {
        in.cliff = 0;
        for (int k = 0; k < kCliffs; ++k) {
          const float x = p.x + kCliffPos[k].x * cosf(p.th) - kCliffPos[k].y * sinf(p.th), y = p.y + kCliffPos[k].x * sinf(p.th) + kCliffPos[k].y * cosf(p.th);
          if (x < 0 || y < 0 || (x > 1.2f && (run || !(hidden & 1))) || (y > .8f && (run || !(hidden & 2)))) in.cliff |= (uint8_t)(1 << k); }
        const Outputs o = c.step(in, .01f); in.dLeft = o.brake ? 0 : o.wheels.l * .01f; in.dRight = o.brake ? 0 : o.wheels.r * .01f; in.gyroZ = (in.dRight - in.dLeft) / c.cfg.track / .01f;
        const float go = .5f * (in.dLeft + in.dRight); p.x += go * cosf(p.th); p.y += go * sinf(p.th); p.th += 1.01f * in.gyroZ * .01f;
        for (int side = -1; side < 2; side += 2) { const float x = p.x - side * Body::kWheelY * sinf(p.th), y = p.y + side * Body::kWheelY * cosf(p.th); room = fminf(room, fminf(fminf(x, 1.2f - x), fminf(y, .8f - y))); } }
      CHECK(c.state() == State::Done); CHECK(room > 0); wiped[run] = c.map.fraction(); }
    CHECK(wiped[0] > .85f); CHECK(wiped[1] > .95f); }

  // ---- liquid: the vacuum version plans around it and stops before it
  { CoverageMap m; m.reset(1.2f, .8f); const float ahead = at.x + ViewGeometry::x(5) - .01f; const int i = (int)(ahead / .025f), j = 16; CHECK(m.unseen(i, j) && !m.anyWet());
    m.lookWet(view({}, Seen::Clean), at); CHECK(!m.unseen(i, j) && !m.wet(i, j));
    m.lookWet(view({65, 66, 77, 78}, Seen::Spill), at); CHECK(m.wet(i, j) && m.anyWet());                                          // one look is enough to keep off
    m.lookWet(view({}, Seen::Clean), at); CHECK(!m.wet(i, j)); CHECK(!m.anyWet());
    m.soakDisc(.6f, .4f, .025f); CHECK(m.wet(24, 16)); for (int k = 0; k < 5; ++k) m.lookWet(view({}, Seen::Clean), {.15f, .4f, 0}); CHECK(m.wet(24, 16)); m.dryAll(); CHECK(!m.anyWet()); }  // what a feeler touched is not forgotten after a few looks
  { static Planner p; static CoverageMap m; const Config c; ItemList none_; int routes = 0; float closest = 9;
    for (int k = 0; k < 40; ++k) {
      const float cx = .15f + .025f * k, cy = .1f + .6f * (k * 7 % 40) / 40; if (hypotf(cx - .225f, cy - .225f) < .3f || cx > 1.15f) continue;
      m.reset(1.2f, .8f); m.soakDisc(cx, cy, .03f); const Pose s{.225f, .225f, 0};
      if (!p.explore(s, none_, 1.2f, .8f, c, c.safeMargin - .02f, c.safeMargin - .02f, false, &m) || !p.stroke(m, c)) continue;
      ++routes; Pose q = s;
      auto gap = [&](float x, float y, float th) { const float u = (cx - x) * cosf(th) + (cy - y) * sinf(th), v = -(cx - x) * sinf(th) + (cy - y) * cosf(th);
        return hypotf(fmaxf(0, fmaxf(u - c.rollerX - .015f, -.095f - u)), fmaxf(0, fabsf(v) - Body::kWheelY)); };                  // from the middle of the puddle to roller, wheels and caster
      for (int i = 0; i < p.length; ++i) { const Waypoint& w = p.route[i]; const float d = wrapPi(w.th - q.th);
        for (int a = 0; a <= 20; ++a) closest = fminf(closest, gap(q.x, q.y, q.th + d * a / 20));
        const float ex = w.kind == Waypoint::Stroke ? w.x + w.len * cosf(w.th) : w.x, ey = w.kind == Waypoint::Stroke ? w.y + w.len * sinf(w.th) : w.y;
        for (int a = 0; a <= 40; ++a) closest = fminf(closest, gap(q.x + (ex - q.x) * a / 40, q.y + (ey - q.y) * a / 40, w.th));
        q = {ex, ey, w.th}; } }
    CHECK(routes > 20); CHECK(closest > 0.004f); }
  { Controller c; c.cfg.tool = Tool::Vacuum; c.dockEnabled = c.squareUp = false; c.start(1.2f, .8f); Inputs in; for (int i = 0; i < 300; ++i) { const Outputs o = c.step(in, .01f); in.dLeft = o.brake ? 0 : o.wheels.l * .01f; in.dRight = o.brake ? 0 : o.wheels.r * .01f; in.gyroZ = (in.dRight - in.dLeft) / c.cfg.track / .01f; }
    CHECK(c.state() == State::Drive); Controller w = c; in.wet = 1; const Outputs o = c.step(in, .01f); CHECK(c.state() == State::Backoff && o.wheels.l < 0 && c.map.anyWet());
    w.cfg.tool = Tool::Wiper; w.items.avoidWet = false; w.step(in, .01f); CHECK(w.state() == State::Drive); }                    // the wiper wants it

  // A wheel whose encoder has come off: noticed within about a centimetre of driving. None failing: no alarm.
  for (int dead = -1; dead < 2; ++dead) { Controller c; c.dockEnabled = c.squareUp = false; c.start(1.2f, .8f); Inputs in; float gone = 0;
    for (int i = 0; i < 500 && c.state() != State::Fault; ++i) { const Outputs o = c.step(in, .01f); const float l = o.brake ? 0 : o.wheels.l * .01f, r = o.brake ? 0 : o.wheels.r * .01f;
      in.dLeft = dead == 0 && i > 150 ? 0 : l; in.dRight = dead == 1 && i > 150 ? 0 : r; in.gyroZ = (r - l) / c.cfg.track / .01f; if (i > 150) gone += fabsf(dead == 0 ? l : r);
      in.cliff = c.odo.pose.x > 1.09f ? kFrontMask : 0; }
    if (dead < 0) CHECK(c.fault() == Fault::None && gone > .1f); else CHECK(c.fault() == Fault::Stuck && gone < .025f); }
  { Controller c; c.dockEnabled = false; c.start(1.2f, .8f); Inputs in; for (int i = 0; i < 300 && c.state() != State::Fault; ++i) { const Outputs o = c.step(in, .01f); in.dLeft = o.brake ? 0 : o.wheels.l * .01f; in.dRight = o.brake ? 0 : o.wheels.r * .01f; }
    CHECK(c.fault() == Fault::NoTurn); }  // turning to the edge, and the gyro says nothing

  // A plate 20 cm across: seen whole, its middle and size must be right; seen in parts, it must grow to its real size.
  for (int part = 0; part < 2; ++part) { ItemList L; const float R = .10f; float e = 9, r = 0;
    for (int k = 0; k < 14; ++k) { const Pose p{.2f + (part ? .01f * k : 0), part ? .30f + .04f * k : .55f, 0}; uint8_t v[144]; const float X = .68f, Y = .55f;
      for (int a = 0; a < 12; ++a) for (int b = 0; b < 12; ++b) v[a * 12 + b] = hypotf(p.x + ViewGeometry::x(a) - X, p.y + ViewGeometry::y(b) - Y) < R ? (uint8_t)Seen::Object : (uint8_t)Seen::Clean;
      L.look(v, p, 1.4f, 1.0f, [](float, float, float) {}); if (L.n) { e = hypotf(L.item[0].x - X, L.item[0].y - Y); r = L.item[0].r; } }
    CHECK(L.n == 1); CHECK(e < .03f); CHECK(near(r, R, .025f)); }
  // A picture taken before the person pressed "done" still shows the cup: it must not come back.
  { Controller c; c.dockEnabled = c.squareUp = c.touchupEnabled = false; c.start(.5f, .5f); Inputs in; bool put = false;
    for (int i = 0; i < 30000 && c.state() != State::Done && c.state() != State::Fault; ++i) { const Outputs o = c.step(in, .01f); in = Inputs(); in.dLeft = o.brake ? 0 : o.wheels.l * .01f; in.dRight = o.brake ? 0 : o.wheels.r * .01f; in.gyroZ = (in.dRight - in.dLeft) / c.cfg.track / .01f;
      for (int k = 0; k < kCliffs; ++k) { const float q = c.odo.pose.th, x = c.odo.pose.x + kCliffPos[k].x * cosf(q) - kCliffPos[k].y * sinf(q), y = c.odo.pose.y + kCliffPos[k].x * sinf(q) + kCliffPos[k].y * cosf(q); if (x < 0 || y < 0 || x > .5f || y > .5f) in.cliff |= 1 << k; }
      if (c.state() == State::Think && !put) { c.items.touch(.4f, .4f); put = true; } }
    CHECK(c.state() == State::Done && c.items.n == 1); CHECK(c.itemsRemoved() && c.items.n == 0);
    uint8_t v[144]; for (int i = 0; i < 144; ++i) v[i] = i / 12 > 3 && i / 12 < 8 && i % 12 > 3 && i % 12 < 8 ? (uint8_t)Seen::Object : (uint8_t)Seen::Clean;
    in = Inputs(); in.shot = true; in.shotAge = .3f; in.view = v; for (int i = 0; i < 3; ++i) c.step(in, .01f); CHECK(c.items.n == 0); }

  // ---- container
  {
    // The self-test before the first row: every sensor that never reports an edge is found, and the gyro's scale is learnt.
    for (int dead = -1; dead < kCliffs; ++dead) { Controller c; c.start(1.2f, .8f); Inputs in; double x = Body::kDockX, y = .147, th = .03; const double scale = 1.02; int i = 0; float g = 0;
      for (; i < 6000 && c.state() != State::Fault && c.state() != State::Drive; ++i) {
        in.docked = x < Body::kDockX + .001; in.cliff = 0;
        for (int k = 0; k < kCliffs; ++k) { const double px = x + kCliffPos[k].x * cos(th) - kCliffPos[k].y * sin(th), py = y + kCliffPos[k].x * sin(th) + kCliffPos[k].y * cos(th); if (k != dead && (px < 0 || py < 0)) in.cliff |= 1 << k; }
        const Outputs o = c.step(in, .01f); const double l = o.brake ? 0 : o.wheels.l * .01, r = o.brake ? 0 : o.wheels.r * .01;
        x += (l + r) / 2 * cos(th); y += (l + r) / 2 * sin(th); th += (r - l) / c.cfg.track; in.dLeft = (float)l; in.dRight = (float)r; in.gyroZ = (float)((r - l) / c.cfg.track / .01 * scale); g = c.gyroGain(); }
      if (dead < 0) { CHECK(c.state() == State::Drive); CHECK(near(g, 1 / 1.02f, .003f)); } else { CHECK(c.fault() == Fault::DeadSensor); } }
    // A sensor that goes blind in the middle of a run is found at the next test, about a minute later, and nothing falls. A healthy
    // robot passes every repeated test, comes home, squirts water instead of pouring it, and learns the drift of its gyro.
    for (int dead : {-1, 0, 1, (int)kRear, 4, 5}) { Controller c; c.start(1.2f, .8f); Inputs in; double x = Body::kDockX, y = .147, th = .03, least = 1; const double drift = .01; int i = 0, tests = 0, squirts = 0, wet = 0; bool was = false, pump = false;
      for (; i < 42000 && c.state() != State::Fault && c.state() != State::Done; ++i) {
        const double nose = x + Body::kDockX * cos(th + 3.14159265358979); in.docked = nose < .001 && fabs(sin(th)) < .2 && cos(th) > 0; in.cliff = 0;
        for (int k = 0; k < kCliffs; ++k) { const double px = x + kCliffPos[k].x * cos(th) - kCliffPos[k].y * sin(th), py = y + kCliffPos[k].x * sin(th) + kCliffPos[k].y * cos(th); if (!(k == dead && i > 5000) && (px < 0 || py < 0 || px > 1.2 || py > .8)) in.cliff |= 1 << k; }
        const Outputs o = c.step(in, .01f); double l = o.brake ? 0 : o.wheels.l * .01, r = o.brake ? 0 : o.wheels.r * .01;
        if (nose < 0 && l + r < 0 && in.docked) l = r = 0;  // the container stops it
        if (c.state() == State::Square && !was) ++tests;
        was = c.state() == State::Square; if (o.pump && !pump) ++squirts;
        pump = o.pump; wet += o.pump; for (double m : {y, .8 - y, 1.2 - x}) if (m < least) least = m;
        x += (l + r) / 2 * cos(th); y += (l + r) / 2 * sin(th); th += (r - l) / c.cfg.track; in.dLeft = (float)l; in.dRight = (float)r; in.gyroZ = (float)((r - l) / c.cfg.track / .01 + drift); }
      CHECK(least > 0);
      if (dead < 0) { CHECK(c.state() == State::Done); CHECK(tests >= 3); CHECK(near(c.gyroBias(), .01f, .002f));
        if (kTool == Tool::Wiper) { CHECK(squirts > 10 && squirts < 60); CHECK(wet * .01 < 6); } else CHECK(wet == 0); }
      else { CHECK(c.state() == State::Fault && c.fault() == Fault::DeadSensor); CHECK(i < 5000 + (dead == 1 ? 14000 : 9000)); }  // the middle one is not needed for the turn on the spot and waits for the landing
      if (getenv("SHOW")) printf("blind %d: state %d fault %d at %.0f s, tests %d, squirts %d (%.1f s), drift %.4f, closest %.0f mm\n", dead, (int)c.state(), (int)c.fault(), i * .01, tests, squirts, wet * .01, c.gyroBias(), least * 1000); }
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; in.dLeft = in.dRight = .0005f; Outputs o; for (int i = 0; i < 50; ++i) { Inputs held; held.docked = true; o = c.step(held, .01f); CHECK(o.brake); }  // waits for hands to let go
      for (int i = 0; i < 400; ++i) c.step(in, .01f);
      CHECK(c.fault() == Fault::NoClip); }                       // never clicked onto the edge
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; for (int i = 0; i < 110; ++i) c.step(in, .01f); CHECK(c.state() == State::Launch); CHECK(c.safetyTrip(1) && c.state() == State::Fault); }
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; in.dLeft = in.dRight = .0005f; for (int i = 0; i < 400; ++i) CHECK(!c.step(in, .01f).push); }  // the blade stays in front while driving
    { Controller c; c.start(1.2f, .8f); Inputs in; in.docked = true; in.battery = .1f; for (int i = 0; i < 200; ++i) c.step(in, .01f); CHECK(c.fault() == Fault::LowBattery); }  // will not set off empty
    int n = 0; bool was = false; for (int i = 0; i < 2000; ++i) { const bool b = Controller::beepBeep(i * .01f); n += b && !was; was = b; } CHECK(n == 6); }  // beep beep, three times
  // Into a corner a little crooked: front and side sensors meet their edges at nearly the same time. It backs up along its own track before it turns, so no wheel swings close to an edge.
  { double least = 1; for (double th0 = -.0275; th0 < -.0250; th0 += .00002) { Controller c; c.dockEnabled = c.squareUp = false; c.start(1.2f, .8f); Inputs in; double x = c.cfg.safeMargin, y = c.cfg.safeMargin, th = th0; bool corner = false; int after = 0;
      for (int i = 0; i < 4000 && after < 400 && c.state() != State::Fault; ++i) { in.cliff = 0; after += corner;
        for (int k = 0; k < kCliffs; ++k) { const double px = x + kCliffPos[k].x * cos(th) - kCliffPos[k].y * sin(th), py = y + kCliffPos[k].x * sin(th) + kCliffPos[k].y * cos(th); if (px < 0 || py < 0 || px > 1.2 || py > .8) in.cliff |= 1 << k; }
        corner |= (in.cliff & kFrontMask) != 0; const Outputs o = c.step(in, .01f); const double l = o.brake ? 0 : o.wheels.l * .01, r = o.brake ? 0 : o.wheels.r * .01;
        for (int side : {-1, 1}) { const double wx = x - side * Body::kWheelY * sin(th), wy = y + side * Body::kWheelY * cos(th); for (double m : {wx, wy, 1.2 - wx, .8 - wy}) if (m < least) least = m; }
        x += (l + r) / 2 * cos(th); y += (l + r) / 2 * sin(th); th += (r - l) / c.cfg.track; in.dLeft = (float)l; in.dRight = (float)r; in.gyroZ = (float)((r - l) / c.cfg.track / .01); }
      CHECK(corner && c.state() != State::Fault); }
    if (getenv("SHOW")) printf("corner: closest wheel %.1f mm\n", least * 1000);
    CHECK(least > .012); }
  // A feeler gets wet while the edge sensors are being tested in the middle of a run: it gives up the test, not its place on the table, and never drives over an edge.
  if (kTool == Tool::Vacuum) for (int late : {5, 60, 150, 250, 350, 450}) { Controller c; c.start(1.2f, .8f); Inputs in; double x = Body::kDockX, y = .147, th = .03, least = 1; int in_test = 0, calls = 0; bool ran = false, met = false;
    for (int i = 0; i < 60000 && c.state() != State::Fault; ++i) {
      const double nose = x + Body::kDockX * cos(th + 3.14159265358979); in.docked = nose < .001 && fabs(sin(th)) < .2 && cos(th) > 0; in.cliff = 0;
      for (int k = 0; k < kCliffs; ++k) { const double px = x + kCliffPos[k].x * cos(th) - kCliffPos[k].y * sin(th), py = y + kCliffPos[k].x * sin(th) + kCliffPos[k].y * cos(th); if (px < 0 || py < 0 || px > 1.2 || py > .8) in.cliff |= 1 << k; }
      ran |= i > 6000 && c.state() == State::Drive; in_test = ran && !met && c.state() == State::Square ? in_test + 1 : 0; in.wet = in_test == late ? 1 << 3 : 0;
      const bool now = in.wet; met |= now; const Outputs o = c.step(in, .01f); double l = o.brake ? 0 : o.wheels.l * .01, r = o.brake ? 0 : o.wheels.r * .01;
      if (now) CHECK(c.state() != State::Done && c.state() != State::Square);
      if (c.state() == State::Done) { ++calls; if (!c.itemsRemoved()) break; }
      if (nose < 0 && l + r < 0 && in.docked) l = r = 0;
      for (int side : {-1, 1}) { const double wx = x - side * Body::kWheelY * sin(th), wy = y + side * Body::kWheelY * cos(th); for (double m : {wx, wy, 1.2 - wx, .8 - wy}) if (m < least) least = m; }
      x += (l + r) / 2 * cos(th); y += (l + r) / 2 * sin(th); th += (r - l) / c.cfg.track; in.dLeft = (float)l; in.dRight = (float)r; in.gyroZ = (float)((r - l) / c.cfg.track / .01); }
    CHECK(met && calls > 0); CHECK(least > 0); }
  if (kTool == Tool::Vacuum) for (bool docked : {true, false}) {  // put down in a puddle: calls at once, and after wiping carries on where it was
    Controller c; c.dockEnabled = docked; c.start(1.2f, .8f); const State was = c.state(); Inputs in; in.docked = docked; c.step(in, .01f); in.wet = 1 << 3; c.step(in, .01f);
    CHECK(c.state() == State::Done && c.items.n == 1); CHECK(c.itemsRemoved() && c.state() == was && c.items.n == 0); }
  printf("%d checks, %d failed\n", checks, fails); return fails != 0;
}
