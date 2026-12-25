// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// Turns the camera's 12 x 12 class map into things on the table.
// Dirt goes into the CoverageMap; cups, plates and tissues become Items.
#pragma once
#include <math.h>
#include <stdint.h>
#include "config.hpp"
#include "motion.hpp"
namespace atss {

enum class Seen : uint8_t { Clean, Crumbs, Spill, Tissue, Object, Edge, Unknown = 7 };

// The view is a flattened square of table ahead of the robot. Row 0 is farthest,
// column 0 is the robot's left. ml/tabletop.py and the simulator use the same numbers.
struct ViewGeometry {
  static constexpr int kGrid = 12;
  static constexpr float kCameraX = Body::kLensX;  // lens, ahead of the axle
  static constexpr float kNear = kCameraX + 0.10f, kSize = 0.40f, kCell = kSize / kGrid;
  static float x(int row) { return kNear + kSize - (row + 0.5f) * kCell; }
  static float y(int col) { return kSize * 0.5f - (col + 0.5f) * kCell; }
  // Class at a body-frame point, or Unknown outside the view.
  static Seen at(const uint8_t* v, float bx, float by) {
    const float r = (kNear + kSize - bx) / kCell, c = (kSize * 0.5f - by) / kCell;
    if (r < 0 || c < 0 || r >= kGrid || c >= kGrid) return Seen::Unknown;
    return (Seen)v[(int)r * kGrid + (int)c];
  }
};

struct Item {
  float x = 0, y = 0, r = 0.04f;  // table frame, m
  int8_t score = 0;               // evidence; confirmed from 2 up
  uint8_t asObject = 0, asTissue = 0, asWet = 0;
  uint8_t views = 0, hits = 0;    // pictures with its middle in plain view, and how many of them showed something there
  bool touched = false, known = false;  // known: has been confirmed at least once
  // A cup is there in nearly every picture of the spot. A pattern, a table edge or a stain that is taken for one is not.
  bool doubtful() const { return !touched && views >= 6 && hits < 0.4f * views; }
  bool confirmed() const { return score >= 2 && !doubtful(); }
  int kind() const { return asWet > asObject && asWet > asTissue ? 2 : asTissue > asObject ? 1 : 0; }  // 0 cup or plate, 1 tissue, 2 spill (vacuum version)
};

class ItemList {
 public:
  static constexpr int kMax = 16;
  static constexpr float kMaxR = 0.155f;  // a 30 cm thali
  Item item[kMax];
  int n = 0;
  bool avoidWet = false;  // vacuum version: a spill is something to keep away from
  void clear() { n = 0; }
  bool any() const { for (int i = 0; i < n; ++i) if (item[i].confirmed()) return true; return false; }

  // Bumper contact at a table position.
  void touch(float x, float y) {
    int k = nearest(x, y, 0.13f);
    if (k >= 0) item[k].r = fminf(item[k].r + 0.02f, 0.13f);  // met again: allow more room
    else if (n < kMax) { k = n++; item[k] = Item(); item[k].r = 0.045f; }
    else return;
    item[k].x = x; item[k].y = y; item[k].score = 6; item[k].touched = item[k].known = true;
  }

  // gone(x, y, r) is called when a confirmed item is no longer there.
  // Returns true if the set of confirmed items changed.
  template <class Gone>
  bool look(const uint8_t* v, const Pose& p, float W, float H, Gone gone) {
    constexpr int G = ViewGeometry::kGrid;
    const float ct = cosf(p.th), st = sinf(p.th);
    bool changed = false, hit[kMax] = {}, done[G * G] = {};
    uint8_t stack[G * G];
    for (int s = 0; s < G * G; ++s) {
      const uint8_t cls = v[s];
      const bool wet = avoidWet && cls == (uint8_t)Seen::Spill;
      if (done[s] || (cls != (uint8_t)Seen::Object && cls != (uint8_t)Seen::Tissue && !wet)) continue;
      const float foot = wet ? 9.0f : 0.07f;  // a spill is flat: all of it touches the table
      int top = 0, count = 0;
      uint8_t cells[G * G];
      bool partial = false;
      float dMin = 9;
      stack[top++] = (uint8_t)s; done[s] = true;
      while (top) {
        const int k = stack[--top], r = k / G, c = k % G;
        cells[count++] = (uint8_t)k;
        if (r == G - 1 || c == 0 || c == G - 1) partial = true;  // its base may lie outside the view
        dMin = fminf(dMin, range(r, c));
        for (int dr = -1; dr <= 1; ++dr)
          for (int dc = -1; dc <= 1; ++dc) {
            const int a = r + dr, b = c + dc, q = a * G + b;
            if (a < 0 || b < 0 || a >= G || b >= G || done[q] || v[q] != cls) continue;
            done[q] = true; stack[top++] = (uint8_t)q;
          }
      }
      // A tall cup smears away from the lens. Only its nearest part touches the table.
      float sx = 0, sy = 0; int m = 0;
      for (int i = 0; i < count; ++i) {
        const int r = cells[i] / G, c = cells[i] % G;
        if (range(r, c) < dMin + foot) { sx += ViewGeometry::x(r); sy += ViewGeometry::y(c); ++m; }
      }
      sx /= m; sy /= m;
      const float d = hypotf(sx - ViewGeometry::kCameraX, sy), nx = -sy / d, ny = (sx - ViewGeometry::kCameraX) / d;
      float lo = 9, hi = -9;
      for (int i = 0; i < count; ++i) {
        const int r = cells[i] / G, c = cells[i] % G;
        if (range(r, c) >= dMin + foot) continue;
        const float t = (ViewGeometry::x(r) - sx) * nx + (ViewGeometry::y(c) - sy) * ny;
        lo = fminf(lo, t); hi = fmaxf(hi, t);
      }
      if (wet)
        for (int i = 0; i < count; ++i) {
          const float q = hypotf(ViewGeometry::x(cells[i] / G) - sx, ViewGeometry::y(cells[i] % G) - sy);
          lo = fminf(lo, -q); hi = fmaxf(hi, q);
        }
      float rad = (hi - lo + ViewGeometry::kCell) * 0.5f - 0.005f;
      if (!wet) {
        // A tall thing leaves a long smear behind it. One that is as wide as it is
        // long is flat, a plate: then all of it counts, not only the near rim.
        bool flat = false;
        if (!partial && cells[0] >= G && count >= 9) {
          float l2 = 9, h2 = -9, f2 = 9, b2 = -9;
          for (int i = 0; i < count; ++i) {
            const float t = (ViewGeometry::x(cells[i] / G) - sx) * nx + (ViewGeometry::y(cells[i] % G) - sy) * ny, u = along(cells[i], nx, ny);
            l2 = fminf(l2, t); h2 = fmaxf(h2, t); f2 = fminf(f2, u); b2 = fmaxf(b2, u);
          }
          flat = b2 - f2 < 1.35f * (h2 - l2);
          if (flat) { lo = l2; hi = h2; rad = (hi - lo + ViewGeometry::kCell) * 0.5f - 0.005f; }
        }
        // We see the near rim of something round. Take the smallest circle that
        // touches the nearest point and holds all of the rim. Its middle is one
        // radius behind that point.
        const float mid = (lo + hi) * 0.5f;
        float front = 9;
        for (int i = 0; i < count; ++i)
          if (range(cells[i] / G, cells[i] % G) < dMin + foot) front = fminf(front, along(cells[i], nx, ny) - ViewGeometry::kCell * 0.5f);
        for (int i = 0; i < count && !flat; ++i) {
          const int r = cells[i] / G, c = cells[i] % G;
          if (range(r, c) >= dMin + foot) continue;
          const float t = fabsf((ViewGeometry::x(r) - sx) * nx + (ViewGeometry::y(c) - sy) * ny - mid) + ViewGeometry::kCell * 0.5f - 0.005f, deep = along(cells[i], nx, ny) - front;
          rad = fmaxf(rad, deep < t ? (t * t + deep * deep) / (2 * deep) : t);
        }
        rad = fminf(rad, kMaxR);
        const float side = sx * nx + sy * ny - ViewGeometry::kCameraX * nx + mid, to = front + rad;
        sx = ViewGeometry::kCameraX + ny * to + nx * side; sy = -nx * to + ny * side;
      }
      rad = clampf(rad, 0.03f, wet ? 0.12f : kMaxR);
      const float x = p.x + sx * ct - sy * st, y = p.y + sx * st + sy * ct;
      if (x < -0.02f || y < -0.02f || x > W + 0.02f || y > H + 0.02f) continue;
      int k = nearest(x, y, 0.09f + rad);
      const int8_t weight = count >= 3 ? 2 : 1;
      if (k < 0) {
        if (n >= kMax) continue;
        k = n++;
        item[k] = Item();
        item[k].x = x; item[k].y = y; item[k].r = rad; item[k].score = 0;
      } else if (!partial) {
        item[k].x += 0.4f * (x - item[k].x); item[k].y += 0.4f * (y - item[k].y);
        item[k].r += 0.4f * (rad - item[k].r);
      } else if (!wet) {  // only a part of it is in view: it is at least so big that this part belongs to it
        for (int i = 0; i < count; ++i) {
          const int r = cells[i] / G, c = cells[i] % G;
          if (range(r, c) >= dMin + foot) continue;
          const float ex = p.x + ViewGeometry::x(r) * ct - ViewGeometry::y(c) * st - item[k].x, ey = p.y + ViewGeometry::x(r) * st + ViewGeometry::y(c) * ct - item[k].y;
          const float e = hypotf(ex, ey), more = 0.5f * fminf((e - item[k].r) * 0.5f, kMaxR - item[k].r);
          if (more <= 0.002f) continue;
          item[k].r += more; item[k].x += more * ex / e; item[k].y += more * ey / e;
        }
      }
      const bool before = item[k].confirmed();
      item[k].score = (int8_t)(item[k].score + weight > 8 ? 8 : item[k].score + weight);
      uint8_t& votes = wet ? item[k].asWet : cls == (uint8_t)Seen::Tissue ? item[k].asTissue : item[k].asObject;
      if (votes < 255) ++votes;
      hit[k] = true;
      item[k].known |= item[k].confirmed();
      changed |= item[k].confirmed() != before;
    }
    // How often is something there when its middle is in view?
    for (int i = 0; i < n; ++i) {
      const float dx = item[i].x - p.x, dy = item[i].y - p.y, bx = dx * ct + dy * st, by = -dx * st + dy * ct;
      if (bx < ViewGeometry::kNear + 0.03f || bx > ViewGeometry::kNear + ViewGeometry::kSize - 0.03f || fabsf(by) > ViewGeometry::kSize * 0.5f - 0.03f) continue;
      const Seen q = ViewGeometry::at(v, bx, by);
      const bool before = item[i].confirmed();
      if (item[i].views == 200) { item[i].views /= 2; item[i].hits /= 2; }
      ++item[i].views; item[i].hits += q == Seen::Object || q == Seen::Tissue || (avoidWet && q == Seen::Spill);
      if (item[i].confirmed() == before) continue;
      changed = true;
      if (before) gone(item[i].x, item[i].y, item[i].r);
    }
    // Something that should be in plain view and is not: count against it.
    for (int i = n - 1; i >= 0; --i) {
      if (hit[i]) continue;
      const float dx = item[i].x - p.x, dy = item[i].y - p.y;
      const float bx = dx * ct + dy * st, by = -dx * st + dy * ct;
      if (bx < ViewGeometry::kNear + 0.05f || bx > ViewGeometry::kNear + ViewGeometry::kSize - 0.05f || fabsf(by) > ViewGeometry::kSize * 0.5f - 0.05f) continue;
      bool clear = true;
      for (int a = -1; a <= 1; ++a)
        for (int b = -1; b <= 1; ++b) {
          const Seen q = ViewGeometry::at(v, bx + a * ViewGeometry::kCell, by + b * ViewGeometry::kCell);
          if (q != Seen::Clean && q != Seen::Crumbs && (avoidWet || q != Seen::Spill)) clear = false;
        }
      if (!clear) continue;
      const bool before = item[i].confirmed();
      if (--item[i].score > 0) { changed |= item[i].confirmed() != before; continue; }
      if (item[i].known) gone(item[i].x, item[i].y, item[i].r);
      item[i] = item[--n];
      hit[i] = hit[n];
    }
    return changed;
  }

 private:
  // How far a cell lies from the lens in the direction (ny, -nx).
  static float along(int k, float nx, float ny) { return (ViewGeometry::x(k / ViewGeometry::kGrid) - ViewGeometry::kCameraX) * ny - ViewGeometry::y(k % ViewGeometry::kGrid) * nx; }
  static float range(int r, int c) { return hypotf(ViewGeometry::x(r) - ViewGeometry::kCameraX, ViewGeometry::y(c)); }
  int nearest(float x, float y, float within) const {
    int k = -1;
    for (int i = 0; i < n; ++i) {
      const float d = hypotf(item[i].x - x, item[i].y - y);
      if (d < within) { within = d; k = i; }
    }
    return k;
  }
};
}  // namespace atss
