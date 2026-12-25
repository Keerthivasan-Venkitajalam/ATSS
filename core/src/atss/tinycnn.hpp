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
  static constexpr int kPatch = 160 * 25;       // most channels x largest filter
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
  // Plain sums of products over neighbours in memory: compilers turn these into vector instructions.
  static int32_t dot(const int16_t* a, const int8_t* b, int n) {
    int32_t s = 0;
    for (int i = 0; i < n; ++i) s += a[i] * (int16_t)b[i];
    return s;
  }
  // HWC activations; weights are OIHW as PyTorch stores them.
  static void layer(const model::Layer& L, const int8_t* in, int n, int8_t* out, int o) {
    int16_t patch[kPatch];
    if (L.k == 1 && L.stride == 1 && !L.dw) {  // most of the work: each output is one sum over the channels of its own cell
      for (int q = 0; q < o * o; ++q, in += L.in, out += L.out) {
        for (int i = 0; i < L.in; ++i) patch[i] = in[i];
        for (int c = 0; c < L.out; ++c) out[c] = scale(L.b[c] + dot(patch, L.w + c * L.in, L.in), L.m[c], L.s[c]);
      }
      return;
    }
    const int p = L.k / 2;
    for (int y = 0; y < o; ++y)
      for (int x = 0; x < o; ++x, out += L.out) {
        const int cy = y * L.stride - p, cx = x * L.stride - p, kk = L.k * L.k;
        // Collect what the filters look at, ordered like the weights; outside the picture is 0.
        for (int ky = 0, e = 0; ky < L.k; ++ky)
          for (int kx = 0; kx < L.k; ++kx, ++e) {
            const int iy = cy + ky, ix = cx + kx;
            const int8_t* px = iy < 0 || iy >= n || ix < 0 || ix >= n ? nullptr : in + (iy * n + ix) * L.in;
            for (int i = 0; i < L.in; ++i) patch[i * kk + e] = px ? px[i] : 0;
          }
        for (int c = 0; c < L.out; ++c)
          out[c] = scale(L.b[c] + (L.dw ? dot(patch + c * kk, L.w + c * kk, kk) : dot(patch, L.w + c * L.in * kk, L.in * kk)), L.m[c], L.s[c]);
      }
  }
  int8_t *a_, *b_;
};
}  // namespace atss
