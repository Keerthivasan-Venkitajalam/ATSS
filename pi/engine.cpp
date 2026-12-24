// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// Picture in, class map out, for the Raspberry Pi. Loaded by eye.py.
//   g++ -std=c++17 -O3 -shared -fPIC -Icore/src pi/engine.cpp -o pi/engine.so
#include <math.h>
#include <string.h>
#include <vector>
#include "atss/link.hpp"
#include "atss/tinycnn.hpp"
using namespace atss;
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

constexpr int kOut = 96, kSub = 4;  // each output pixel averages 4 x 4 points
static std::vector<int32_t> from;   // byte offset of every point, or -1
static int8_t bufA[TinyCnn::kArena], bufB[TinyCnn::kArena];
static TinyCnn net(bufA, bufB);

// Straight-line (rectilinear) lens. focal is in pixels, height in metres, tilt in
// radians below horizontal. Returns how many of the 144 cells the lens can see.
API int atss_aim(int w, int h, int stride, float focal, float height, float tilt) {
  from.assign(kOut * kOut * kSub * kSub, -1);
  const float ct = cosf(tilt), st = sinf(tilt), step = ViewGeometry::kSize / (kOut * kSub);
  for (int r = 0; r < kOut * kSub; ++r)
    for (int c = 0; c < kOut * kSub; ++c) {
      const float ahead = ViewGeometry::kNear + ViewGeometry::kSize - (r + 0.5f) * step - ViewGeometry::kCameraX;
      const float left = ViewGeometry::kSize * 0.5f - (c + 0.5f) * step;
      const float z = ahead * ct + height * st, y = height * ct - ahead * st;  // camera frame: z out, y down
      const int u = (int)floorf(w * 0.5f - focal * left / z), v = (int)floorf(h * 0.5f + focal * y / z);
      if (z > 0 && u >= 0 && v >= 0 && u < w && v < h)
        from[((r / kSub) * kOut + c / kSub) * kSub * kSub + (r % kSub) * kSub + c % kSub] = v * stride + 3 * u;
    }
  int seen = 0;
  for (int i = 0; i < kMapCells; ++i) seen += from[((i / 12 * 8 + 4) * kOut + i % 12 * 8 + 4) * kSub * kSub] >= 0;
  return seen;
}

// rgb: the picture. flat: 96 x 96 x 3, the flattened table. line: kLineMax bytes, ready to send.
API int atss_see(const uint8_t* rgb, uint8_t* flat, char* line) {
  if (from.empty()) return 0;
  for (int i = 0; i < kOut * kOut; ++i) {
    int sum[3] = {}, n = 0;
    for (int k = 0; k < kSub * kSub; ++k) {
      const int32_t o = from[i * kSub * kSub + k];
      if (o < 0) continue;
      ++n;
      for (int j = 0; j < 3; ++j) sum[j] += rgb[o + j];
    }
    for (int j = 0; j < 3; ++j) flat[3 * i + j] = (uint8_t)(n ? (sum[j] + n / 2) / n : 0);
  }
  net.run(flat);
  for (int i = 0; i < kMapCells; ++i)  // the lens does not reach this cell: say so
    if (from[((i / 12 * 8 + 4) * kOut + i % 12 * 8 + 4) * kSub * kSub] < 0) net.map[i] = TinyCnn::kUnsure;
  char out[kLineMax];
  const int n = encodeMap(out, net.map);
  memcpy(line, out, kLineMax);
  return n;
}
API int atss_shot(char* line, int cap, int ageMs) { return encodeShot(line, (size_t)cap, ageMs); }
API int atss_line_max() { return kLineMax; }
