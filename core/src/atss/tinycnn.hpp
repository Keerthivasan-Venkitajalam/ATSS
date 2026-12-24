// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// Integer-only inference for the network exported by ml/train.py.
// 96x96 RGB in, a 12x12 map of classes out. No heap, no libraries.
#pragma once
#include <math.h>
#include <stdint.h>
#include "model_data.hpp"
namespace atss {
class TinyCnn {
 public:
  static constexpr int kArena = 48 * 48 * 24;  // largest activation, per buffer
  static constexpr int kCells = model::kGrid * model::kGrid;
  static constexpr uint8_t kUnsure = 7;
  int32_t logits[kCells * model::kClasses];
  uint8_t map[kCells];  // class per cell; row 0 is farthest, column 0 is left

  TinyCnn(int8_t* a, int8_t* b) : a_(a), b_(b) {}  // two buffers of kArena bytes

  // rgb: 96*96*3 bytes, row major. Cells below minConfidence become kUnsure.
  void run(const uint8_t* rgb, float minConfidence = 0.6f) {
    const int n0 = model::kInput;
    int8_t* in = a_;
    int8_t* out = b_;
    for (int i = 0; i < n0 * n0 * 3; ++i) in[i] = (int8_t)(rgb[i] - 128);
    int size = n0;
    for (int l = 0; l < model::kNumLayers; ++l) {
      const model::Layer& L = model::kLayers[l];
      const int o = (size + L.stride - 1) / L.stride;
      layer(L, in, size, out, o);
      size = o;
      int8_t* t = in; in = out; out = t;
    }
    for (int i = 0; i < kCells; ++i) {
      int32_t* q = logits + i * model::kClasses;
      int best = 0;
      for (int k = 0; k < model::kClasses; ++k) {
        int32_t s = model::hb[k];
        for (int f = 0; f < model::kFeatures; ++f) s += in[i * model::kFeatures + f] * model::hw[k * model::kFeatures + f];
        q[k] = s;
        if (s > q[best]) best = k;
      }
      float z = 0;
      for (int k = 0; k < model::kClasses; ++k) z += expf((q[k] - q[best]) * model::kLogitScale);
      map[i] = 1.0f / z >= minConfidence ? (uint8_t)best : kUnsure;
    }
  }

 private:
  static int8_t scale(int32_t acc, int32_t m, uint8_t s) {
    const int64_t v = ((int64_t)acc * m + ((int64_t)1 << (s - 1))) >> s;
    return (int8_t)(v < 0 ? 0 : v > 127 ? 127 : v);
  }
  // HWC activations; weights are OIHW as PyTorch stores them.
  static void layer(const model::Layer& L, const int8_t* in, int n, int8_t* out, int o) {
    const int p = L.k / 2;
    for (int y = 0; y < o; ++y)
      for (int x = 0; x < o; ++x) {
        const int cy = y * L.stride - p, cx = x * L.stride - p;
        for (int c = 0; c < L.out; ++c) {
          int32_t acc = L.b[c];
          const int8_t* w = L.w + c * (L.dw ? 1 : L.in) * L.k * L.k;
          for (int ky = 0; ky < L.k; ++ky) {
            const int iy = cy + ky;
            if (iy < 0 || iy >= n) continue;
            for (int kx = 0; kx < L.k; ++kx) {
              const int ix = cx + kx;
              if (ix < 0 || ix >= n) continue;
              const int8_t* px = in + (iy * n + ix) * L.in;
              const int8_t* wk = w + ky * L.k + kx;
              if (L.dw) acc += px[c] * wk[0];
              else for (int i = 0; i < L.in; ++i) acc += px[i] * wk[i * L.k * L.k];
            }
          }
          out[(y * o + x) * L.out + c] = scale(acc, L.m[c], L.s[c]);
        }
      }
  }
  int8_t *a_, *b_;
};
}  // namespace atss
