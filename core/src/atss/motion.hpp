// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// Differential-drive kinematics, odometry, heading fusion, PID, quadrature.
#pragma once
#include <math.h>
#include <stdint.h>
namespace atss {
constexpr float kPi = 3.14159265358979f;
inline float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline float wrapPi(float a) {
  while (a > kPi) a -= 2 * kPi;
  while (a < -kPi) a += 2 * kPi;
  return a;
}
struct Pose { float x = 0, y = 0, th = 0; };
struct Wheels { float l = 0, r = 0; };  // rim speed, m/s

inline Wheels inverseKinematics(float v, float w, float track) {
  return {v - w * track * 0.5f, v + w * track * 0.5f};
}

class Odometry {
 public:
  Pose pose;
  // dl, dr: wheel travel (m). gyroZ: rad/s, bias removed.
  void update(float dl, float dr, float gyroZ, float dt, float track, float alpha) {
    const float dEnc = (dr - dl) / track;
    const float d = alpha * gyroZ * dt + (1.0f - alpha) * dEnc;
    const float mid = pose.th + 0.5f * d;
    const float s = 0.5f * (dl + dr);
    pose.x += s * cosf(mid);
    pose.y += s * sinf(mid);
    pose.th = wrapPi(pose.th + d);
  }
};

class Pid {
 public:
  Pid(float kp, float ki, float kd, float limit) : kp_(kp), ki_(ki), kd_(kd), lim_(limit) {}
  float update(float target, float measured, float dt, float feedForward = 0) {
    const float e = target - measured;
    const float d = first_ ? 0 : -(measured - last_) / dt;  // on measurement: no setpoint kick
    first_ = false;
    last_ = measured;
    const float raw = feedForward + kp_ * e + i_ + ki_ * e * dt + kd_ * d;
    const float out = clampf(raw, -lim_, lim_);
    if (raw == out || (raw > out) != (e > 0)) i_ += ki_ * e * dt;  // anti-windup
    return out;
  }
  void reset() { i_ = 0; first_ = true; }
 private:
  float kp_, ki_, kd_, lim_, i_ = 0, last_ = 0;
  bool first_ = true;
};

class Quadrature {
 public:
  int32_t count = 0;
  int32_t errors = 0;  // skipped states: noise, or interrupts arriving too late
  void update(bool a, bool b) {
    const uint8_t s = (uint8_t)((a << 1) | b);
    const uint8_t idx = (uint8_t)((prev_ << 2) | s);
    switch (idx) {
      case 0b0001: case 0b0111: case 0b1110: case 0b1000: ++count; break;
      case 0b0010: case 0b1011: case 0b1101: case 0b0100: --count; break;
      case 0b0011: case 0b1100: case 0b0110: case 0b1001: ++errors; break;
      default: break;
    }
    prev_ = s;
  }
 private:
  uint8_t prev_ = 0;
};
}  // namespace atss
