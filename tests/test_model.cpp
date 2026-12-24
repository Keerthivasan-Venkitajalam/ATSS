// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// The C++ engine must reproduce the Python integer reference bit for bit.
#include <chrono>
#include <cstdio>
#include "atss/tinycnn.hpp"
using atss::TinyCnn;
int main(int argc, char** argv) {
  FILE* f = fopen(argc > 1 ? argv[1] : "ml/results/parity.bin", "rb"); if (!f) { puts("no parity.bin"); return 1; }
  constexpr size_t N = TinyCnn::kCells * atss::model::kClasses;
  static uint8_t px[96 * 96 * 3]; static int32_t want[N]; static int8_t a[TinyCnn::kArena], b[TinyCnn::kArena]; static TinyCnn net(a, b); int n = 0, bad = 0; double ms = 0;
  while (fread(px, 1, sizeof px, f) == sizeof px && fread(want, 4, N, f) == N) {
    const auto t0 = std::chrono::steady_clock::now(); net.run(px); ms += std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count();
    ++n; for (size_t k = 0; k < N; ++k) if (net.logits[k] != want[k]) { ++bad; break; } }
  fclose(f); printf("%d views, %d mismatched, %.1f ms each on this PC\n", n, bad, ms / (n ? n : 1)); return n < 48 || bad;
}
