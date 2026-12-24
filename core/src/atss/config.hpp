// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// Geometry and limits. All lengths are metres. Body frame: origin at the
// midpoint of the drive axle, +x forward (towards the roller), +y left.
#pragma once
#include <math.h>
#include <stdint.h>
namespace atss {

struct SensorPos { float x, y; };
constexpr int kCliffs = 6;

struct Body {
  static constexpr float kRadius = 0.132f;                        // shell with its bumper ring
  static constexpr float kFront = kRadius, kHalf = kRadius;
  static constexpr float kWheelY = 0.095f, kCasterX = -0.095f;
  static constexpr float kRollerX = 0.082f, kRollerWidth = 0.160f;
  static constexpr float kMargin = 0.140f, kLensX = 0.100f;
  // The crumb container clamps to the table edge behind the robot. Latched to it,
  // the axle is kDockX from that edge: the caster is still 23 mm inside, and the
  // tray at the back of the shell hangs over the container.
  static constexpr float kDockX = 0.118f;
  // Signed distance from the outline to a body-frame point; negative inside.
  static float gap(float x, float y) { return hypotf(x, y) - kRadius; }
  // How far the body can drive before it meets a disc of radius r at (x, y).
  static float room(float x, float y, float r) { const float q = kRadius + r, h = q * q - y * y; return x - sqrtf(h > 0 ? h : 0); }
  static SensorPos bump(uint8_t side) { return side == 1 ? SensorPos{0.132f, 0.111f} : side == 2 ? SensorPos{0.132f, -0.111f} : SensorPos{0.172f, 0}; }
};
// 0..2 front, just ahead of the roller: the outer two see every edge first, the middle one is their
// witness if one goes blind. 3 behind the caster. 4, 5 outside the wheels.
constexpr int kRear = 3;
constexpr uint8_t kFrontMask = 0x07, kRearMask = 1 << kRear, kSideMask = 0x30;
constexpr SensorPos kCliffPos[kCliffs] = {
    {0.102f, 0.070f}, {0.102f, 0.0f}, {0.102f, -0.070f}, {-0.115f, 0.0f}, {0.035f, 0.115f}, {0.035f, -0.115f}};

// Vacuum version: thin steel strips under the front that touch the table. Each
// one is an input of a touch sensor chip and feels a puddle on contact.
constexpr int kFeelers = 10;
constexpr SensorPos kFeelerPos[kFeelers] = {
    {0.097f, 0.060f}, {0.105f, 0.047f}, {0.112f, 0.024f}, {0.114f, 0.012f}, {0.103f, 0.052f},
    {0.103f, -0.052f}, {0.114f, -0.012f}, {0.112f, -0.024f}, {0.105f, -0.047f}, {0.097f, -0.060f}};

// Two versions of the robot share everything but the tool under the front.
// Wiper: water spray and a soft roller; takes crumbs and spills.
// Vacuum: brush, slot and fan; takes crumbs only and must stay out of the wet.
enum class Tool : uint8_t { Wiper, Vacuum };
#ifdef ATSS_VACUUM
constexpr Tool kTool = Tool::Vacuum;
#else
constexpr Tool kTool = Tool::Wiper;
#endif

struct Config {
  Tool tool = kTool;
  float wheelRadius = 0.030f;
  float track = 2 * Body::kWheelY;  // wheel centre to wheel centre
  int32_t ticksPerRev = 2024;    // 11 pulses x 46:1 x 4 (quadrature); turn a wheel once by hand to check
  float rollerWidth = Body::kRollerWidth;
  float rollerX = Body::kRollerX;  // roller axis ahead of the axle
  float rollerDepth = 0.030f;    // contact patch along x
  float overlap = 0.15f;
  float safeMargin = Body::kMargin;  // axle stays this far inside; must exceed the front sensor reach
  float vMax = 0.25f;
  float vEdge = 0.12f;           // approach speed near an expected edge
  float accel = 0.60f;
  float wMax = 1.6f;
  float backoff = 0.040f;
  float gyroAlpha = 0.98f;
  float coverageTarget = 0.985f;
  int maxTouchups = 60;
#ifndef ATSS_PATIENCE
#define ATSS_PATIENCE 10
#endif
  int patience = ATSS_PATIENCE;     // strokes in a row that settle no more ground than before
  int maxLooks = 8;
  float sprayEvery = 0.4f;       // m of the first pass per squirt of water; the pump would empty the tank in seconds
  float sprayFor = 0.1f;         // s per squirt: measure what comes out (docs/TEST_PLAN.md) and tune this
  float keepOff = 0.05f;         // m: this much further away from a side where no edge has been seen
  float recheck = 60;            // seconds after which the edge sensors are tested again, at the next good place
  int maxStrikes = 10;           // unexplained edges before FAULT
  int maxBumps = 12;
  float batteryLow = 0.20f;      // go back to the container below this
  float batteryResume = 0.50f;   // and carry on cleaning from this
  int maxLandings = 5;           // attempts to back onto the container
};
}  // namespace atss
