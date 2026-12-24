// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// On-board map of the table: what has been wiped, and where the camera has seen
// dirt. 25 mm cells, 14 kB.
#pragma once
#include <math.h>
#include <stdint.h>
#include <string.h>
#include "config.hpp"
#include "motion.hpp"
#include "perception.hpp"
namespace atss {
class CoverageMap {
 public:
  static constexpr float kCell = 0.025f;
  static constexpr int kMaxX = 100, kMaxY = 60;  // 2.5 x 1.5 m
  static constexpr int kDirty = 3, kMaxWipes = 4;
  int nx = 0, ny = 0;

  bool reset(float w, float h) {
    nx = (int)(w / kCell + 0.5f);
    ny = (int)(h / kCell + 0.5f);
    memset(bits_, 0, sizeof bits_);
    memset(tried_, 0, sizeof tried_);
    memset(dirt_, 0, sizeof dirt_);
    memset(wipes_, 0, sizeof wipes_);
    dryAll();
    done_ = 0;
    return nx > 0 && ny > 0 && nx <= kMaxX && ny <= kMaxY;
  }
  bool get(int i, int j) const { return bits_[idx(i, j) >> 3] & (1 << (idx(i, j) & 7)); }
  void set(int i, int j) {
    if (!get(i, j)) { bits_[idx(i, j) >> 3] |= (uint8_t)(1 << (idx(i, j) & 7)); ++done_; }
  }
  void unset(int i, int j) {
    if (get(i, j)) { bits_[idx(i, j) >> 3] &= (uint8_t)~(1 << (idx(i, j) & 7)); --done_; }
    tried_[idx(i, j) >> 3] &= (uint8_t)~(1 << (idx(i, j) & 7));
  }
  bool dirty(int i, int j) const { return dirt_[idx(i, j)] >= kDirty; }
  bool dirtyLeft(int i, int j) const { return dirty(i, j) && !settled(i, j); }
  // The roller has passed, and the camera has not settled whether dirt is left.
  bool unchecked(int i, int j) const {
    const int8_t d = dirt_[idx(i, j)];
    return get(i, j) && d < kDirty && (d == 2 || (d >= 0 && (wipes_[idx(i, j)] & kWatch)));
  }

  // Cleaned, or already tried by a stroke that ran to its end. Retrying a sliver
  // the roller cannot reach would loop forever.
  bool settled(int i, int j) const { return get(i, j) || (tried_[idx(i, j) >> 3] & (1 << (idx(i, j) & 7))); }
  // Settle the strip the roller just travelled, from its position back over len.
  void giveUp(const Pose& p, float len, const Config& c, float extra = 0) {
    const float ct = cosf(p.th), st = sinf(p.th), hw = c.rollerWidth * 0.5f + kCell * 0.5f + extra;
    for (int j = 0; j < ny; ++j)
      for (int i = 0; i < nx; ++i) {
        const float dx = (i + 0.5f) * kCell - p.x, dy = (j + 0.5f) * kCell - p.y;
        const float u = dx * ct + dy * st;
        if (u < c.rollerX + 0.06f + extra && u > c.rollerX - 0.02f - extra - fminf(len, travelled_) && fabsf(-dx * st + dy * ct) <= hw)
          tried_[idx(i, j) >> 3] |= (uint8_t)(1 << (idx(i, j) & 7));
      }
  }
  void beginStroke() { travelled_ = 0; }
  void addTravel(float d) { travelled_ += d; }
  float fraction() const { return nx > 0 && ny > 0 ? (float)done_ / (nx * ny) : 0; }

  void markDisc(float x, float y, float r, bool on = true) {
    for (int j = lo((y - r) / kCell); j < hi((y + r) / kCell, ny); ++j)
      for (int i = lo((x - r) / kCell); i < hi((x + r) / kCell, nx); ++i)
        if (hypotf((i + 0.5f) * kCell - x, (j + 0.5f) * kCell - y) <= r) on ? set(i, j) : unset(i, j);
  }
  void markRoller(const Pose& p, const Config& c) {
    const float ct = cosf(p.th), st = sinf(p.th);
    const float cx = p.x + c.rollerX * ct, cy = p.y + c.rollerX * st;
    const float hw = c.rollerWidth * 0.5f, hd = c.rollerDepth * 0.5f;
    const float r = hw + hd;
    const int i0 = lo((cx - r) / kCell), i1 = hi((cx + r) / kCell, nx);
    const int j0 = lo((cy - r) / kCell), j1 = hi((cy + r) / kCell, ny);
    for (int j = j0; j < j1; ++j)
      for (int i = i0; i < i1; ++i) {
        const float dx = (i + 0.5f) * kCell - cx, dy = (j + 0.5f) * kCell - cy;
        if (fabsf(dx * ct + dy * st) > hd || fabsf(-dx * st + dy * ct) > hw) continue;
        const int k = idx(i, j);
        if (dirt_[k] >= kDirty && (wipes_[k] & 15) < 15) wipes_[k] = (uint8_t)((wipes_[k] + 1) | kWatch);
        dirt_[k] = 0;
        set(i, j);
      }
  }
  // Fuse one camera view taken at pose p. Two views must agree before a cell
  // counts as dirty; a wiped cell that is still dirty goes back on the list.
  void look(const uint8_t* v, const Pose& p) {
    const float ct = cosf(p.th), st = sinf(p.th);
    const float mid = ViewGeometry::kNear + ViewGeometry::kSize * 0.5f, r = ViewGeometry::kSize * 0.71f;
    const float cx = p.x + mid * ct, cy = p.y + mid * st;
    for (int j = lo((cy - r) / kCell); j < hi((cy + r) / kCell, ny); ++j)
      for (int i = lo((cx - r) / kCell); i < hi((cx + r) / kCell, nx); ++i) {
        const float dx = (i + 0.5f) * kCell - p.x, dy = (j + 0.5f) * kCell - p.y;
        const Seen s = ViewGeometry::at(v, dx * ct + dy * st, -dx * st + dy * ct);
        int8_t& d = dirt_[idx(i, j)];
        if (s == Seen::Crumbs || s == Seen::Spill) d = (int8_t)(d < 0 ? 2 : d + 2 > 8 ? 8 : d + 2);
        else if (s == Seen::Clean && d > -4) --d;
        if (d == 0) d = s == Seen::Clean ? -1 : 1;  // 0 is kept for "not looked at"
        if (d >= kDirty && settled(i, j) && (wipes_[idx(i, j)] & 15) < kMaxWipes) unset(i, j);
      }
  }
  // Vacuum version: where the liquid is. 0 = never looked, below = seen dry,
  // from kWet up = keep off. One sighting is enough; it takes three dry looks to
  // take it back.
  static constexpr int kWet = 3;
  bool wet(int i, int j) const { return wet_[idx(i, j)] >= kWet; }
  bool unseen(int i, int j) const { return wet_[idx(i, j)] == 0; }
  bool anyWet() const { return wets_ > 0; }
  void dryAll() { memset(wet_, 0, sizeof wet_); wets_ = 0; }
  void soak(int i, int j, int add) {
    int8_t& w = wet_[idx(i, j)];
    const bool was = w >= kWet;
    if (add > 0) w = (int8_t)(w < 0 ? add : w + add > 9 ? 9 : w + add);
    else w = (int8_t)(w == 1 ? -1 : w > -3 ? w - 1 : w);
    wets_ += (w >= kWet) - was;
  }
  void lookWet(const uint8_t* v, const Pose& p) {
    const float ct = cosf(p.th), st = sinf(p.th);
    const float mid = ViewGeometry::kNear + ViewGeometry::kSize * 0.5f, r = ViewGeometry::kSize * 0.71f;
    const float cx = p.x + mid * ct, cy = p.y + mid * st;
    for (int j = lo((cy - r) / kCell); j < hi((cy + r) / kCell, ny); ++j)
      for (int i = lo((cx - r) / kCell); i < hi((cx + r) / kCell, nx); ++i) {
        const float dx = (i + 0.5f) * kCell - p.x, dy = (j + 0.5f) * kCell - p.y;
        const Seen s = ViewGeometry::at(v, dx * ct + dy * st, -dx * st + dy * ct);
        if (s == Seen::Spill) soak(i, j, 3);
        else if (s != Seen::Unknown && s != Seen::Edge) soak(i, j, -1);
      }
  }
  // A feeler touched liquid here.
  void soakDisc(float x, float y, float r) {
    for (int j = lo((y - r) / kCell); j < hi((y + r) / kCell, ny); ++j)
      for (int i = lo((x - r) / kCell); i < hi((x + r) / kCell, nx); ++i)
        if (hypotf((i + 0.5f) * kCell - x, (j + 0.5f) * kCell - y) <= r) soak(i, j, 9);
  }
  int cells(bool (CoverageMap::*what)(int, int) const) const {
    int n = 0;
    for (int j = 0; j < ny; ++j) for (int i = 0; i < nx; ++i) n += (this->*what)(i, j);
    return n;
  }
  void dismiss(int i, int j) { wipes_[idx(i, j)] &= (uint8_t)~kWatch; dirt_[idx(i, j)] = -1; }

 private:
  static constexpr uint8_t kWatch = 0x80;
  static int idx(int i, int j) { return j * kMaxX + i; }
  static int lo(float v) { return v < 0 ? 0 : (int)v; }
  static int hi(float v, int n) { const int k = (int)ceilf(v); return k < 0 ? 0 : (k > n ? n : k); }
  uint8_t bits_[(kMaxX * kMaxY + 7) / 8], tried_[(kMaxX * kMaxY + 7) / 8], wipes_[kMaxX * kMaxY];
  int8_t dirt_[kMaxX * kMaxY], wet_[kMaxX * kMaxY];
  float travelled_ = 0;
  int done_ = 0, wets_ = 0;
};
}  // namespace atss
