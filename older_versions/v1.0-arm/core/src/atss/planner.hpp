// Route planning around items on the table.
//
// The planner searches position x 4 headings, checks the body's real outline for
// every move and turn, and returns the wiping stroke that cleans most per second
// including the time needed to get there. For the box body "is there room"
// depends on heading; the round one can always turn where it can stand.
#pragma once
#include <initializer_list>
#include <math.h>
#include <stdint.h>
#include <string.h>
#include "config.hpp"
#include "coverage.hpp"
#include "motion.hpp"
#include "perception.hpp"
namespace atss {

struct Waypoint {
  enum Kind : uint8_t { Hop, Stroke, Line, Back, Look };
  // Hop: turn to face (x, y) and drive there. Line: drive along th to (x, y).
  // Back: reverse to (x, y) while facing th. Look: face th and wait for the camera.
  // Stroke: wipe along th; len 0 runs to the table edge, otherwise that distance.
  float x = 0, y = 0, th = 0;
  Kind kind = Hop;
  float len = 0;
};

class Planner {
 public:
  static constexpr int kMaxRoute = 40;
  // Liquid: roller, wheels and caster must stay out of it. Standing is judged by
  // the box they fill, turning by the circle that box sweeps.
  static constexpr float kWetFront = Body::kRollerX + 0.030f, kWetRear = 0.010f - Body::kCasterX, kWetHalf = Body::kWheelY + 0.012f, kWetTurn = Body::kRound ? 0.140f : 0.330f;
  static constexpr float kSpare = 0.012f;  // plan a little wider than the check while driving
  Waypoint route[kMaxRoute];
  int length = 0;

  // Clearance between the body at (x, y), heading (c, s), and an item.
  static float gap(const Item& it, float x, float y, float c, float s) {
    const float dx = it.x - x, dy = it.y - y;
    return Body::gap(dx * c + dy * s, -dx * s + dy * c) - it.r;
  }

  // Work out where the robot can get to. False if it is boxed in. squeeze is the
  // last resort: it may brush past an item it is already touching.
  // rearX, rearY: how close to an edge behind it the axle may get while reversing.
  bool explore(const Pose& p, const ItemList& items, float W, float H, const Config& c, float rearX, float rearY, bool squeeze = false, const CoverageMap* wet = nullptr) {
    wet_ = wet && wet->anyWet() ? wet : nullptr;
    rear_[0] = rearX; rear_[1] = rearY;
    W_ = W; H_ = H; m_ = c.safeMargin;
    nx_ = steps(W - 2 * m_, kPx); ny_ = steps(H - 2 * m_, kPy);
    dx_ = nx_ > 1 ? (W - 2 * m_) / (nx_ - 1) : 0; dy_ = ny_ > 1 ? (H - 2 * m_) / (ny_ - 1) : 0;
    si_ = clampi(dx_ > 0 ? (int)((p.x - m_) / dx_ + 0.5f) : 0, nx_);
    sj_ = clampi(dy_ > 0 ? (int)((p.y - m_) / dy_ + 0.5f) : 0, ny_);
    sh_ = ((int)lroundf(p.th / (kPi / 2)) + 4) % 4;
    // If something is already closer than we like, any move that does not bring
    // it closer still is allowed. Otherwise the robot could never leave.
    x0_ = p.x; y0_ = p.y;
    for (int k = 0; k < items.n; ++k) now_[k] = gap(items.item[k], p.x, p.y, cosf(p.th), sinf(p.th)) - (squeeze ? 0.06f : 0.003f);
    int best = 0;
    for (float slack : {0.035f, 0.02f, 0.005f}) {  // prefer a wide berth, accept a narrow one
      mark(items, slack);
      const int n = flood();
      if (n > 1.3f * best) { best = n; slack_ = slack; }
      if (n > 4 * nx_ * ny_ * 0.6f) return true;
    }
    if (!best) return false;
    mark(items, slack_); flood();
    return best > 1;
  }

  // Pick the most useful stroke and write the route to it. False if none is left.
  bool stroke(CoverageMap& map, const Config& c) {
    const float cell = CoverageMap::kCell;
    const int half = (int)(c.rollerWidth * 0.5f / cell);
    float best = 0; int bh = 0, bi = 0, bj = 0, bEnd = 0; bool bEdge = false;
    for (int h = 0; h < 4; ++h) {
      const bool ax = h % 2 == 0, fwd = h < 2;
      const int N = ax ? nx_ : ny_, M = ax ? ny_ : nx_, nA = ax ? map.nx : map.ny, nB = ax ? map.ny : map.nx;
      const float dA = ax ? dx_ : dy_, dB = ax ? dy_ : dx_;
      for (int b = 0; b < M; ++b) {
        const int jc = (int)((m_ + b * dB) / cell + 0.5f);
        float gain = 0; int end = -1, last = nA; bool edge = false;
        for (int k = N - 1; k >= 0; --k) {
          const int a = fwd ? k : N - 1 - k, i = ax ? a : b, j = ax ? b : a;
          if (!hasBit(free_, h, i, j)) { end = -1; gain = 0; continue; }
          int col = (int)((m_ + k * dA + c.rollerX) / cell);
          if (end < 0) { end = k; edge = k == N - 1; last = edge ? nA : col + 1; }
          for (; last > col; --last) {
            const int q = last - 1; if (q >= nA) continue;
            const int qa = fwd ? q : nA - 1 - q;
            for (int w = jc - half; w < jc + half; ++w) {
              if (w < 0 || w >= nB) continue;
              const int x = ax ? qa : w, y = ax ? w : qa;
              if (!map.settled(x, y)) gain += map.dirty(x, y) ? 5 : 1;
            }
          }
          const uint16_t reach = cost_[h][j][i];
          if (reach == kFar || gain < 4 || (!edge && k == end)) continue;
          const float rate = gain / (reach * kTick + 1.5f + (end - k) * dA / 0.2f);
          if (rate > best) { best = rate; bh = h; bi = i; bj = j; bEnd = end - k; bEdge = edge; }
        }
      }
    }
    if (best <= 0) return false;
    const int key = id(bh, bi, bj) * 128 + bEnd;
    repeats_ = key == lastKey_ ? repeats_ + 1 : 0;
    lastKey_ = key;
    if (repeats_ >= 2) {  // driven twice and still not settled: it cannot be reached from here
      const float cs = bh == 0 ? 1 : bh == 2 ? -1 : 0, sn = bh == 1 ? 1 : bh == 3 ? -1 : 0, run = bEnd * (bh % 2 == 0 ? dx_ : dy_);
      map.beginStroke(); map.addTravel(run + 0.1f);
      Pose end{px(bi) + run * cs, py(bj) + run * sn, angle(bh)};
      map.giveUp(end, run + 0.1f, c, 0.03f);
      if (repeats_ >= 6) return false;
      return stroke(map, c);
    }
    trace(bh, bi, bj);
    Waypoint& w = route[length++];
    w = {px(bi), py(bj), angle(bh), Waypoint::Stroke, bEdge ? 0 : bEnd * (bh % 2 == 0 ? dx_ : dy_)};
    return true;
  }

  // Pick the pose from which the camera can check most wiped dirt.
  bool look(const CoverageMap& map) {
    int px_[64], py_[64], n = 0;
    const int total = map.cells(&CoverageMap::unchecked), skip = total / 64 + 1;
    if (total < 4) return false;
    for (int j = 0, k = 0; j < map.ny; ++j)
      for (int i = 0; i < map.nx; ++i)
        if (map.unchecked(i, j) && k++ % skip == 0 && n < 64) { px_[n] = i; py_[n++] = j; }
    float best = 0; int bh = 0, bi = 0, bj = 0;
    for (int h = 0; h < 4; ++h)
      for (int j = 0; j < ny_; ++j)
        for (int i = 0; i < nx_; ++i) {
          if (cost_[h][j][i] == kFar) continue;
          int seen = 0;
          for (int q = 0; q < n; ++q) {
            const float ddx = (px_[q] + 0.5f) * CoverageMap::kCell - px(i), ddy = (py_[q] + 0.5f) * CoverageMap::kCell - py(j);
            const float u = h == 0 ? ddx : h == 1 ? ddy : h == 2 ? -ddx : -ddy, v = h % 2 == 0 ? ddy : ddx;
            seen += u > ViewGeometry::kNear + 0.02f && u < ViewGeometry::kNear + ViewGeometry::kSize - 0.02f && fabsf(v) < ViewGeometry::kSize * 0.5f - 0.02f;
          }
          const float rate = seen / (cost_[h][j][i] * kTick + 3.0f);
          if (rate > best) { best = rate; bh = h; bi = i; bj = j; }
        }
    if (best <= 0) return false;
    trace(bh, bi, bj);
    route[length++] = {px(bi), py(bj), angle(bh), Waypoint::Look, 0};
    return true;
  }

  // Route to a place from which the arm can go for something at (x, y): between
  // near and far from it, with room to drive the rest of the way straight on.
  // The gripper is `side` left of the robot's middle and `ahead` in front of it.
  bool beside(const ItemList& items, int target, float near, float far, float side, float ahead) {
    const float x = items.item[target].x, y = items.item[target].y;
    int best = kFar, bh = 0, bi = 0, bj = 0;
    for (int j = 0; j < ny_; ++j)
      for (int i = 0; i < nx_; ++i) {
        const float ex = x - px(i), ey = y - py(j), d = hypotf(ex, ey);
        if (d < near || d > far) continue;
        const float th = atan2f(ey, ex) - asinf(side / d), go = sqrtf(d * d - side * side) - ahead;
        const float c = cosf(th), s = sinf(th), gx = px(i) + go * c, gy = py(j) + go * s;
        if (gx < m_ || gy < m_ || gx > W_ - m_ || gy > H_ - m_) continue;
        bool clear = true;
        for (int k = 0; k < items.n && clear; ++k)
          if (k != target && items.item[k].confirmed())
            for (int q = 0; q <= 3; ++q) clear &= gap(items.item[k], px(i) + go * c * q / 3, py(j) + go * s * q / 3, c, s) > 0.02f;
        if (!clear) continue;
        for (int h = 0; h < 4; ++h) if (cost_[h][j][i] < best) { best = cost_[h][j][i]; bh = h; bi = i; bj = j; }
      }
    if (best == kFar) return false;
    trace(bh, bi, bj);
    return true;
  }

  // Route to a point, whichever way the robot ends up facing.
  bool to(float x, float y) {
    const int ti = clampi(dx_ > 0 ? (int)((x - m_) / dx_ + 0.5f) : 0, nx_), tj = clampi(dy_ > 0 ? (int)((y - m_) / dy_ + 0.5f) : 0, ny_);
    int best = kFar, bh = 0;
    for (int h = 0; h < 4; ++h) if (cost_[h][tj][ti] < best) { best = cost_[h][tj][ti]; bh = h; }
    if (best == kFar) return false;
    trace(bh, ti, tj);
    return true;
  }

 private:
  static constexpr int kPx = 84, kPy = 44;     // 25 mm steps over 2.5 x 1.5 m less the margins
  static constexpr uint16_t kFar = 65535;
  static constexpr float kTick = 0.025f;       // cost unit, s
  static constexpr int kAhead = 5, kBack = 11, kTurn = 60;
  static int steps(float span, int cap) { const int n = (int)ceilf(span / 0.025f - 1e-3f) + 1; return n < 1 ? 1 : n > cap ? cap : n; }
  static int clampi(int v, int n) { return v < 0 ? 0 : v >= n ? n - 1 : v; }
  static float angle(int h) { return h == 0 ? 0 : h == 1 ? kPi / 2 : h == 2 ? kPi : -kPi / 2; }
  float px(int i) const { return m_ + i * dx_; }
  float py(int j) const { return m_ + j * dy_; }
  static int id(int h, int i, int j) { return (h * kPy + j) * kPx + i; }
  static bool hasBit(const uint8_t* b, int h, int i, int j) { const int k = id(h, i, j); return b[k >> 3] & (1 << (k & 7)); }
  static void drop(uint8_t* b, int h, int i, int j) { const int k = id(h, i, j); b[k >> 3] &= (uint8_t)~(1 << (k & 7)); }
  static void put(uint8_t* b, int h, int i, int j) { const int k = id(h, i, j); b[k >> 3] |= (uint8_t)(1 << (k & 7)); }

  void mark(const ItemList& items, float slack) {
    memset(free_, 0, sizeof free_);
    memset(turn_, 0, sizeof turn_);  // turn_[h]: room to turn left from heading h
    static const float C[10] = {1, .9848f, .9397f, .8660f, .7660f, .6428f, .5f, .3420f, .1736f, 0};
    for (int j = 0; j < ny_; ++j)
      for (int i = 0; i < nx_; ++i)
        for (int h = 0; h < 4; ++h) {
          bool ok = true, spin = true;
          const bool here = i == si_ && j == sj_;
          const float cx = here ? x0_ : px(i), cy = here ? y0_ : py(j);
          for (int k = 0; k < items.n && ok; ++k) {
            const Item& it = items.item[k];
            if (!it.confirmed() || it.kind() == 2 || hypotf(it.x - cx, it.y - cy) > 0.36f + it.r) continue;
            const float need = fminf(slack, now_[k]);
            for (int q = 0; q < 10 && (q == 0 || spin); ++q) {
              const float a = C[q], b = C[9 - q];
              const float c = h == 0 ? a : h == 1 ? -b : h == 2 ? -a : b, s = h == 0 ? b : h == 1 ? a : h == 2 ? -b : -a;
              if (gap(it, cx, cy, c, s) < need) { spin = false; if (q == 0) ok = false; }
            }
          }
          if (ok) put(free_, h, i, j);
          if (ok && spin) put(turn_, h, i, j);
        }
    soak();
  }

  void soak() {
    if (!wet_) return;
    constexpr float cell = CoverageMap::kCell;
    for (int b = 0; b < wet_->ny; ++b)
      for (int a = 0; a < wet_->nx; ++a) {
        if (!wet_->wet(a, b)) continue;
        const float x = (a + 0.5f) * cell, y = (b + 0.5f) * cell;
        const int i0 = clampi(dx_ > 0 ? (int)((x - kWetTurn - 0.01f - m_) / dx_) : 0, nx_), i1 = clampi(dx_ > 0 ? (int)((x + kWetTurn + 0.01f - m_) / dx_) + 1 : 0, nx_);
        const int j0 = clampi(dy_ > 0 ? (int)((y - kWetTurn - 0.01f - m_) / dy_) : 0, ny_), j1 = clampi(dy_ > 0 ? (int)((y + kWetTurn + 0.01f - m_) / dy_) + 1 : 0, ny_);
        for (int j = j0; j <= j1; ++j)
          for (int i = i0; i <= i1; ++i) {
            const float ex = x - px(i), ey = y - py(j);
            const bool turns = hypotf(ex, ey) < kWetTurn;
            for (int h = 0; h < 4; ++h) {
              const float u = h == 0 ? ex : h == 1 ? ey : h == 2 ? -ex : -ey, v = h % 2 == 0 ? ey : ex;
              if (turns) drop(turn_, h, i, j);
              if (u < kWetFront + kSpare && u > -kWetRear && fabsf(v) < kWetHalf + kSpare) { drop(free_, h, i, j); drop(turn_, h, i, j); }
            }
          }
      }
  }

  // Cheapest way from the robot to every pose, by repeated sweeps. Needs no queue.
  int flood() {
    memset(cost_, 0xFF, sizeof cost_);
    cost_[sh_][sj_][si_] = 0;
    bool again = true;
    for (int pass = 0; again && pass < 60; ++pass) {
      again = false;
      for (int q = 0; q < 4 * ny_ * nx_; ++q) {
        const int k = pass & 1 ? 4 * ny_ * nx_ - 1 - q : q;
        const int h = k / (ny_ * nx_), j = k / nx_ % ny_, i = k % nx_;
        if (!hasBit(free_, h, i, j)) continue;
        int bh, bi, bj;
        const int c = reach(h, i, j, bh, bi, bj);
        if (c < cost_[h][j][i]) { cost_[h][j][i] = (uint16_t)c; again = true; }
      }
    }
    int n = 0;
    for (int h = 0; h < 4; ++h) for (int j = 0; j < ny_; ++j) for (int i = 0; i < nx_; ++i) n += cost_[h][j][i] != kFar;
    return n;
  }
  // Cost of (h, i, j) through its best neighbour.
  int reach(int h, int i, int j, int& bh, int& bi, int& bj) const {
    static const int8_t X[4] = {1, 0, -1, 0}, Y[4] = {0, 1, 0, -1};
    int best = kFar;
    auto via = [&](int ph, int pi, int pj, int step) {
      if (pi < 0 || pj < 0 || pi >= nx_ || pj >= ny_ || cost_[ph][pj][pi] == kFar) return;
      const int c = cost_[ph][pj][pi] + step;
      if (c < best) { best = c; bh = ph; bi = pi; bj = pj; }
    };
    via(h, i - X[h], j - Y[h], kAhead);
    const float behind = h == 0 ? px(i) : h == 1 ? py(j) : h == 2 ? W_ - px(i) : H_ - py(j);
    if (behind >= rear_[h % 2]) via(h, i + X[h], j + Y[h], kBack);
    const int l = (h + 1) % 4, r = (h + 3) % 4;
    if (hasBit(turn_, r, i, j)) via(r, i, j, kTurn);  // turned left from r
    if (hasBit(turn_, h, i, j)) via(l, i, j, kTurn);  // turned right from l
    return best;
  }
  void trace(int h, int i, int j) {
    Waypoint rev[kMaxRoute]; int n = 0, last = -1;
    while (!(h == sh_ && i == si_ && j == sj_)) {
      int ph = h, pi = i, pj = j;
      if (reach(h, i, j, ph, pi, pj) >= kFar) break;
      const bool turned = ph != h;
      const int kind = turned ? 2 : (h == 0 ? i > pi : h == 1 ? j > pj : h == 2 ? i < pi : j < pj) ? 0 : 1;
      if (kind != last || turned) {
        if (n == kMaxRoute) { for (int k = 1; k < n; ++k) rev[k - 1] = rev[k]; --n; }  // keep the near end: replanning fixes the rest
        rev[n++] = {px(i), py(j), angle(h), kind == 1 ? Waypoint::Back : Waypoint::Line, 0};
      }
      last = kind; h = ph; i = pi; j = pj;
    }
    length = 0;
    while (n > 0 && length < kMaxRoute - 1) route[length++] = rev[--n];
  }

  const CoverageMap* wet_ = nullptr;
  float rear_[2] = {0, 0}, now_[ItemList::kMax], x0_ = 0, y0_ = 0;
  int lastKey_ = -1, repeats_ = 0;
  float W_ = 0, H_ = 0, m_ = 0, dx_ = 0, dy_ = 0, slack_ = 0.03f;
  int nx_ = 0, ny_ = 0, si_ = 0, sj_ = 0, sh_ = 0;
  uint16_t cost_[4][kPy][kPx];
  uint8_t free_[(4 * kPy * kPx + 7) / 8], turn_[(4 * kPy * kPx + 7) / 8];
};
}  // namespace atss
