// Optional arm: two links and a gripper in one vertical plane beside the camera
// mast. It lifts a tissue in front of the robot, folds back while driving, and
// drops it into the container behind the robot, over its own shoulder.
// Angles in degrees, seen from the robot's right: 0 forward, 90 up, 180 back.
#pragma once
#include <math.h>
#include "motion.hpp"
namespace atss {

struct ArmPose { float shoulder = 180, elbow = -145, wrist = -50, grip = 0; };  // elbow and wrist relative to the link before; grip 0 shut, 1 open

struct ArmGeometry {  // metres; hardware/robot/arm.py uses the same numbers, check_fit.py compares them
  static constexpr float kY = 0.050f;                     // plane of the gripper, left of the middle
  static constexpr float kShoulderX = 0.008f, kShoulderZ = 0.112f;
  static constexpr float kLink = 0.090f;                  // both links
  static constexpr float kTool = 0.083f;                  // wrist to finger tips
  static constexpr float kPickX = 0.182f, kPickZ = 0.004f;  // finger tips on the table
  static constexpr float kDropX = -0.165f, kDropZ = 0.070f; // above the open container and its lid

  // Gripper pointing straight down with its tips at (x, z). False if out of reach.
  static bool reach(float x, float z, float grip, ArmPose& out) {
    const float dx = x - kShoulderX, dz = z + kTool - kShoulderZ, d = hypotf(dx, dz);
    if (d > 2 * kLink * 0.995f || d < 0.05f) return false;
    const float deg = 180 / kPi, dir = atan2f(dz, dx) * deg, bend = acosf(d / (2 * kLink)) * deg;
    const float side = dx > 0 ? 1.f : -1.f;               // elbow up on both sides
    const float d360 = dir < -90 ? dir + 360 : dir;
    out.shoulder = d360 + side * bend;
    out.elbow = -2 * side * bend;
    out.wrist = (dx > 0 ? -90.f : 270.f) - (out.shoulder + out.elbow);
    out.grip = grip;
    return true;
  }
};

class Arm {
 public:
  enum class Job : uint8_t { Rest, Pick, Drop, Fold };
  ArmPose now;  // where the servos are told to be
  Job job() const { return job_; }
  bool busy() const { return job_ != Job::Rest; }
  bool closed() const { return closed_; }  // the fingers have shut since the last start
  void fold() {  // from wherever a stop left it
    const ArmPose f;
    const bool out = fabsf(now.shoulder - f.shoulder) + fabsf(now.elbow - f.elbow) + fabsf(now.wrist - f.wrist) + fabsf(now.grip - f.grip) > 0.01f;
    start(out ? Job::Fold : Job::Rest);
  }
  void pick() { start(Job::Pick); }
  void drop() { start(Job::Drop); }

  // Returns true once when the job is finished; the arm is folded again then.
  bool step(float dt) {
    if (job_ == Job::Rest) return false;
    ArmPose to; float hold = 0;
    if (!key(step_, to, hold)) { job_ = Job::Rest; return true; }
    const float s = kSpeed * dt;
    float left = 0;
    left = fmaxf(left, move(now.shoulder, to.shoulder, s));
    left = fmaxf(left, move(now.elbow, to.elbow, s));
    left = fmaxf(left, move(now.wrist, to.wrist, 1.5f * s));
    left = fmaxf(left, move(now.grip, to.grip, 2.0f * dt));
    if (left > 0) { wait_ = 0; return false; }
    if ((wait_ += dt) < hold) return false;
    wait_ = 0; closed_ |= job_ == Job::Pick && step_ == 4;
    ++step_;
    return false;
  }

  // The poses of each job, in order. tools/arm_path.cpp writes them out for check_fit.py.
  static bool pose(Job j, int k, ArmPose& p, float& hold) {
    using G = ArmGeometry;
    hold = 0.05f;
    if (j == Job::Pick) switch (k) {
      case 0: p = ArmPose(); p.shoulder = 120; p.elbow = -120; return true;  // up and forward, over the lid
      case 1: return G::reach(0.150f, 0.075f, 0, p);  // the fingers open only once they are past the lid
      case 2: return G::reach(G::kPickX, 0.045f, 1, p);
      case 3: hold = 0.25f; return G::reach(G::kPickX, G::kPickZ, 1, p);
      case 4: hold = 0.35f; return G::reach(G::kPickX, G::kPickZ, 0, p);
      case 5: return G::reach(G::kPickX, 0.045f, 0, p);
      case 6: return G::reach(0.150f, 0.075f, 0, p);
      case 7: p = ArmPose(); p.shoulder = 120; p.elbow = -120; return true;
      case 8: p = ArmPose(); return true;
      default: return false;
    }
    if (j == Job::Fold) return k < 2 && pose(Job::Pick, k + 7, p, hold);
    switch (k) {
      case 0: p = ArmPose(); p.shoulder = 120; p.elbow = -60; p.wrist = 0; return true;
      case 1: p = ArmPose(); p.shoulder = 110; p.elbow = 20; p.wrist = 60; return true;
      case 2: hold = 0.3f; return G::reach(G::kDropX, G::kDropZ, 0, p);
      case 3: hold = 0.6f; return G::reach(G::kDropX, G::kDropZ, 0.6f, p);
      case 4: p = ArmPose(); p.shoulder = 110; p.elbow = 20; p.wrist = 60; return true;
      case 5: p = ArmPose(); p.shoulder = 120; p.elbow = -60; p.wrist = 0; return true;
      case 6: p = ArmPose(); return true;
      default: return false;
    }
  }

 private:
  static constexpr float kSpeed = 90;  // degrees per second
  bool key(int k, ArmPose& p, float& hold) const { return pose(job_, k, p, hold); }
  void start(Job j) { job_ = j; step_ = 0; wait_ = 0; closed_ = false; }
  static float move(float& v, float to, float s) { const float d = to - v; v = fabsf(d) <= s ? to : v + (d > 0 ? s : -s); return fabsf(to - v); }
  Job job_ = Job::Rest;
  int step_ = 0;
  float wait_ = 0;
  bool closed_ = false;
};
}  // namespace atss
