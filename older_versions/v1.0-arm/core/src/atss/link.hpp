// Camera -> controller serial link, 115200 baud.
//   "$C*43\n"                 the shutter just fired: remember where the robot is
//   "$C,<4 digits>*<xor>\n"   it fired that many milliseconds ago
//   "$M,<144 digits>*<xor>\n"  the class map of that picture, row 0 farthest
#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "perception.hpp"
namespace atss {
constexpr int kMapCells = ViewGeometry::kGrid * ViewGeometry::kGrid;
constexpr int kLineMax = kMapCells + 8;  // longest line, with its terminator

inline uint8_t xorSum(const char* s, size_t n) { uint8_t x = 0; while (n--) x ^= (uint8_t)*s++; return x; }
inline int encodeShot(char* out, size_t cap) { return snprintf(out, cap, "$C*%02X\n", (unsigned)'C'); }
inline int encodeShot(char* out, size_t cap, int ageMs) {
  char t[8];
  snprintf(t, sizeof t, "C,%04d", ageMs < 0 ? 0 : ageMs > 9999 ? 9999 : ageMs);
  return snprintf(out, cap, "$%s*%02X\n", t, xorSum(t, 6));
}
inline int encodeMap(char (&out)[kLineMax], const uint8_t* map) {
  memcpy(out, "$M,", 3);
  for (int i = 0; i < kMapCells; ++i) out[3 + i] = (char)('0' + (map[i] & 7));
  return 3 + kMapCells + snprintf(out + 3 + kMapCells, sizeof out - 3 - kMapCells, "*%02X\n", xorSum(out + 1, 2 + kMapCells));
}

class LinkReader {
 public:
  enum Event : uint8_t { None, Shot, Map };
  uint8_t map[kMapCells];
  int ageMs = 0;  // of the last Shot
  Event feed(char c) {
    if (c == '$') n_ = 0;               // always resynchronise on a new line
    if (c == '\n') { const Event e = parse(); n_ = 0; return e; }
    if (n_ < sizeof b_) b_[n_++] = c; else n_ = 0;
    return None;
  }
 private:
  static int hex(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }
  Event parse() {
    if (n_ < 5 || b_[0] != '$' || b_[n_ - 3] != '*') return None;
    const int h = hex(b_[n_ - 2]), l = hex(b_[n_ - 1]);
    if (h < 0 || l < 0 || xorSum(b_ + 1, n_ - 4) != h * 16 + l) return None;
    if (n_ == 5 && b_[1] == 'C') { ageMs = 0; return Shot; }
    if (n_ == 10 && b_[1] == 'C' && b_[2] == ',') {
      int v = 0;
      for (int i = 3; i < 7; ++i) { if (b_[i] < '0' || b_[i] > '9') return None; v = v * 10 + b_[i] - '0'; }
      ageMs = v;
      return Shot;
    }
    if (n_ != 6 + (size_t)kMapCells || b_[1] != 'M' || b_[2] != ',') return None;
    for (int i = 0; i < kMapCells; ++i) if (b_[3 + i] < '0' || b_[3 + i] > '7') return None;
    for (int i = 0; i < kMapCells; ++i) map[i] = (uint8_t)(b_[3 + i] - '0');
    return Map;
  }
  char b_[kMapCells + 6];
  size_t n_ = 0;
};
}  // namespace atss
