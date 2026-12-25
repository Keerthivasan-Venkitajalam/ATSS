// Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
// ATSS mission controller: sweep, edge safety, re-localisation, touch-up,
// routes around items, a second look at every mess it wiped, and the trip out
// from and back onto the crumb container.
// No heap, no Arduino dependency. The simulator and the ESP32 run this file.
#pragma once
#include "config.hpp"
#include "coverage.hpp"
#include "motion.hpp"
#include "perception.hpp"
#include "planner.hpp"
namespace atss {

enum class State : uint8_t { Idle, Rotate, Drive, EdgeStop, Backoff, Think, Look, Square, Launch, Home, Stow, Charge, Done, Fault };
enum class Fault : uint8_t { None, BadTable, LostEdge, StillOverEdge, TooManyBumps, Stuck, NoClip, NoDock, LowBattery, DeadSensor, NoTurn };

struct Inputs {
  float dLeft = 0, dRight = 0;  // wheel travel since last step, m
  float gyroZ = 0;              // rad/s, bias removed
  uint8_t cliff = 0;            // bit i set = sensor i sees no table
  uint8_t bumper = 0;           // bit 0 left, bit 1 right
  uint16_t wet = 0;             // vacuum version: bit i set = feeler i touches liquid
  bool docked = false;          // latched to the container
  float battery = -1;           // 0..1, negative if unknown
  bool power = false;           // charging current is flowing through the latch
  bool shot = false;            // the camera took a picture, shotAge seconds ago
  float shotAge = 0;
  const uint8_t* view = nullptr;  // class map of the last picture, when it is ready
};
struct Outputs {
  Wheels wheels;
  bool brake = true, roller = false, pump = false, fan = false, buzzer = false;
  bool push = false;            // servo: true pushes the crumbs out of the tray, false brings the blade back to the front
};
class Controller {
 public:
  explicit Controller(const Config& c = Config()) : cfg(c) {}
  Config cfg;
  Odometry odo;
  CoverageMap map;
  ItemList items;
  bool touchupEnabled = true, relocaliseEnabled = true, useSideCliffs = true, squareUp = true;
  bool dockEnabled = true;
  bool selfTest = true;  // after the first squaring up: make every edge sensor see the edge, and measure the gyro's scale

  State state() const { return st_; }
  Fault fault() const { return fault_; }
  int touchups() const { return touch_; }
  int looks() const { return looks_; }
  float gyroGain() const { return gain_; }      // learnt by the self-test
  float gyroBias() const { return bias_; }  // learnt whenever it stands still
  int landings() const { return landings_; }  // attempts used for the last landing

  // Robot is placed with its axle safeMargin from both edges of the origin
  // corner, facing along the table's width W. With a container, that is snapped
  // onto the edge first and the robot is set down in its cradle.
  bool start(float W, float H) {
    W_ = W; H_ = H;
    const float need = 2 * cfg.safeMargin + 0.05f;
    if (!(W >= need && H >= need) || !map.reset(W, H)) return fail(Fault::BadTable), false;
    odo.pose = {cfg.safeMargin, cfg.safeMargin, 0};
    bumps_ = touch_ = strikes_ = looks_ = stale_ = best_ = 0;
    fixed_[0] = fixed_[1] = false;
    items.clear(); items.avoidWet = cfg.tool == Tool::Vacuum;
    open_ = seen_ = 0; stray_[0] = stray_[1] = 0;
    past_n_ = 0; qn_ = qi_ = 0; shotOk_ = eyes_ = false; views_ = boxed_ = 0;
    bias_ = zSum_ = 0; zN_ = 0; resume_ = false; gain_ = 1; tested_ = inRun_ = false; closer_ = 0; face_ = -kPi / 2;
    fault_ = Fault::None; reacted_ = 0; wheelTurn_ = gyroTurn_ = 0; cmd_ = {0, 0}; rolls_ = overran_ = false;
    doubt_[0] = doubt_[1] = 0.065f; seenAt_[0] = seenAt_[1] = path_ = edgePath_ = 0;
    v_ = 0; t_ = since_ = 0; doneT_ = 0; row_ = 0; phase_ = 0;
    const float span = H - 2 * cfg.safeMargin;
    rows_ = (int)ceilf(span / (cfg.rollerWidth * (1 - cfg.overlap)) - 1e-4f) + 1;
    pitch_ = rows_ > 1 ? span / (rows_ - 1) : 0;
    paused_ = State::Idle; homing_ = stowed_ = low_ = false; landings_ = detours_ = 0;
    if (dockEnabled) { odo.pose.x = Body::kDockX; pod_ = {0, cfg.safeMargin, 0}; return launch(true), true; }
    if (!squareUp) return next(), true;
    st_ = State::Square; sq_ = 0; segT_ = 0;
    return true;
  }
  void stop() { st_ = State::Idle; v_ = 0; }

  // Someone has lifted the listed items off the table and left the robot where
  // it stands (on its container, if it has one). Wipe where they were.
  bool itemsRemoved() {
    if (st_ != State::Done || !items.n) return false;
    for (int i = 0; i < items.n; ++i) map.markDisc(items.item[i].x, items.item[i].y, items.item[i].r + 0.03f, false);
    items.clear(); map.dryAll();
    since_ = t_;  // a picture taken before this moment still shows them
    shotOk_ = false; touch_ = looks_ = boxed_ = stale_ = best_ = 0;
    homing_ = false;
    if (paused_ != State::Idle) { st_ = paused_; paused_ = State::Idle; sq_ = 0; dwell_ = segT_ = 0; v_ = 0; return true; }  // it had not even begun
    phase_ = 1;
    if (stowed_) return launch(false), true;
    return think(), true;
  }

  // Call as soon as a cliff line changes. True means brake now.
  // Rotating in place moves no wheel outwards, so front sensors may overhang then.
  // But a turn starts while the robot still rolls the last centimetre forward:
  // until it has turned a little, an edge in front counts.
  uint8_t watchMask() const {
    if (st_ == State::Square) return sq_ == 1 ? kFrontMask : 0;
    if (st_ == State::Launch) return kFrontMask;  // five straight centimetres; the sides may start over the rim
    // Landing: after squaring up, y is good to a few mm. If the container is so near
    // the corner that a sensor must overhang the side edge, that one is ignored.
    if (st_ == State::Home) return (home_ == 2 ? kRearMask : home_ == 0 ? (berth() > 0.112f ? kRearMask | kFrontMask : kRearMask) : home_ == 3 ? kFrontMask : 0) | (useSideCliffs && berth() > 0.128f ? kSideMask : 0);
    if (st_ == State::Drive) return useSideCliffs ? (kFrontMask | kSideMask) : kFrontMask;
    if (st_ == State::Rotate) return (useSideCliffs && rotTrips_ == 0 ? kSideMask : 0) | (rolling() ? kFrontMask : 0);
    if (st_ == State::Backoff && !rearHit_) return (useSideCliffs && !retrace_ ? kSideMask : 0) | kRearMask;
    return 0;
  }
  bool safetyTrip(uint8_t cliff) {
    const uint8_t watch = watchMask();
    if (!(cliff & watch)) return false;
    trip_ = cliff & watch;
    if (st_ == State::Square) { sq_ = 2; dwell_ = 0; return true; }
    if (st_ == State::Launch) return fail(Fault::LostEdge), true;
    if (st_ == State::Home) return missed(), true;
    overran_ = st_ == State::Rotate && rolling() && (trip_ & kFrontMask);
    st_ = State::EdgeStop; dwell_ = 0; v_ = 0;
    return true;
  }

  Outputs step(const Inputs& in, float dt) {
    if (in.battery >= 0 && in.battery < cfg.batteryLow) low_ = true;
    // Standing still: what the gyro says now is its drift. Old readings fade, because it changes with temperature.
    still_ = active() && cmd_.l == 0 && cmd_.r == 0 && in.dLeft == 0 && in.dRight == 0 ? still_ + dt : 0;
    if (still_ > 0.06f && fabsf(in.gyroZ - bias_) < 0.05f) {
      if (zN_ >= 3000) { zSum_ *= 0.5f; zN_ /= 2; }
      zSum_ += in.gyroZ; bias_ = zSum_ / ++zN_;
    }
    const float gyro = (in.gyroZ - bias_) * gain_;
    if (active() || in.dLeft != 0 || in.dRight != 0) odo.update(in.dLeft, in.dRight, gyro, dt, cfg.track, cfg.gyroAlpha);
    t_ += dt;
    const float went = fabsf(0.5f * (in.dLeft + in.dRight));
    path_ += went;
    // 2% along the way. Across it 6%: the heading can be off by 4 degrees.
    for (int a = 0; a < 2; ++a) stray_[a] += went * (0.02f + 0.04f * fabsf(a ? cosf(odo.pose.th) : sinf(odo.pose.th)));
    Outputs out;
    if (active()) map.markRoller(odo.pose, cfg);
    if (st_ == State::Drive) map.addTravel(0.5f * (in.dLeft + in.dRight));
    if (active()) reacted_ |= in.cliff;
    safetyTrip(in.cliff);
    if (active() && (segT_ += dt) > 40.0f) fail(Fault::Stuck);
    if (wheelSilent(in, dt) && active()) st_ == State::Home && home_ == 2 ? missed() : fail(Fault::Stuck);
    if (gyroSilent(in, dt) && active()) fail(Fault::NoTurn);
    past_n_ += past_n_ < kPast;
    past_i_ = (past_i_ + 1) % kPast;
    been_[past_i_] = {odo.pose, fabsf(gyro) < 0.4f};  // turning blurs the picture
    if (in.shot) {  // where was the robot when the shutter fired?
      const int k = (int)(in.shotAge / dt + 0.5f);
      shotOk_ = k >= 0 && k < past_n_ && t_ - in.shotAge >= since_ && been_[(past_i_ + kPast - k) % kPast].steady;
      if (shotOk_) { shot_ = been_[(past_i_ + kPast - k) % kPast].pose; shotAt_ = t_ - in.shotAge; }
      eyes_ = true;
    }
    if (in.view && shotOk_ && active()) perceive(in.view);
    if (in.view) shotOk_ = false;  // if the next picture's shutter line gets lost, its map must not use this place
    if (st_ == State::Drive && in.bumper) onBump(in.bumper);
    if (in.wet && items.avoidWet && active()) onWet(in.wet);
    if (st_ == State::Drive && (blockedAhead() || wetAhead() || (!homing_ && strayed()))) think();

    float v = 0, w = 0;
    switch (st_) {
      case State::Rotate: {
        const float e = wrapPi(lineTh_ - odo.pose.th);
        if (fabsf(e) < 0.012f) {
          v_ = 0; map.beginStroke(); aheadSeen_ = false; facedAt_ = t_;
          if (wp_.kind == Waypoint::Look) { st_ = State::Look; lookAt_ = t_; views_ = 0; break; }
          if (wp_.kind == Waypoint::Back) {
            const float d = (odo.pose.x - goalX_) * cosf(lineTh_) + (odo.pose.y - goalY_) * sinf(lineTh_);
            beginBackoff(d > 0 ? d : 0, true); break;
          }
          st_ = State::Drive;
        }
        else w = clampf(4.0f * e, -cfg.wMax, cfg.wMax);
        if (w != 0 && fabsf(w) < 0.12f) w = w > 0 ? 0.12f : -0.12f;
        break;
      }
      case State::Drive: {
        const float ct = cosf(lineTh_), s = sinf(lineTh_);
        const float ex = goalX_ - odo.pose.x, ey = goalY_ - odo.pose.y;
        const float along = ex * ct + ey * s, cross = -ex * s + ey * ct;
        if (along <= 0.004f) {
          if (stroking()) map.giveUp(odo.pose, wp_.len > 0 ? wp_.len + 0.05f : W_ + H_, cfg);
          // No edge where one was expected, perhaps because another table stands against this one: turning here could put a wheel over it.
          // From now on it does not search beyond the edge on that side. With both ends or both long sides hidden, nothing is left to steer by.
          if (stroking() && wp_.len <= 0) open_ |= ahead4(), open_ & (open_ >> 2) ? fail(Fault::LostEdge) : beginBackoff(cfg.safeMargin + cfg.keepOff - kCliffPos[0].x + past_, true); else next();
          break;
        }
        float cap = sqrtf(2 * cfg.accel * along);
        if (stroking() && along < 0.11f + past_ && cap > cfg.vEdge) cap = cfg.vEdge;
        if (cap > cfg.vEdge && eyes_ && (!aheadSeen_ || maybeAhead())) cap = cfg.vEdge;  // let the camera look first
        if (cap > cfg.vMax) cap = cfg.vMax;
        if (blind()) { v_ = 0; break; }  // vacuum: wait for a picture before driving onto a part never seen
        v_ = clampf(v_ + cfg.accel * dt, 0.02f, cap);
        v = v_;
        w = clampf(3.0f * wrapPi(lineTh_ + clampf(2.5f * cross, -0.35f, 0.35f) - odo.pose.th),
                   -0.8f, 0.8f);
        break;
      }
      case State::EdgeStop:
        // Standing still: whatever the gyro reads now is bias. The blend above
        // cannot remove bias by itself, so every stop re-zeroes it.
        out.brake = true;
        dwell_ += dt;
        if (dwell_ >= 0.20f) onEdge();
        break;
      case State::Backoff: {
        const float dx = odo.pose.x - backFrom_.x, dy = odo.pose.y - backFrom_.y;
        const float gone = sqrtf(dx * dx + dy * dy);
        if (gone >= backDist_ && retrace_) { enter(); rotTrips_ = 1; }
        else if (gone >= backDist_) {
          if (in.cliff & (useSideCliffs ? kSideMask : 0)) {
            if (backDist_ < 0.08f && rearRoom() > 0.02f) backDist_ += 0.02f;
            else if (++strikes_ > cfg.maxStrikes) fail(Fault::StillOverEdge);
            else { moveInward(); rotTrips_ = 1; }
          } else if (advance_) next(); else enter();
        } else { v = -0.10f; w = clampf(2.0f * wrapPi(backFrom_.th - odo.pose.th), -0.3f, 0.3f); }
        break;
      }
      case State::Square: square(in, dt, v, w); break;
      case State::Launch: launching(in, dt, v, w); break;
      case State::Home: landing(in, dt, v, w); break;
      case State::Stow:
        stowed_ = true;
        if ((dwell_ += dt) > 3.2f) { st_ = low_ ? State::Charge : State::Done; doneT_ = dwell_ = 0; }
        break;
      case State::Charge:  // the table is not finished: charge, then carry on
        dwell_ = in.power ? 0 : dwell_ + dt;
        if (in.battery >= cfg.batteryResume) { low_ = false; launch(false); }
        else if (dwell_ > 5.0f) { st_ = State::Done; doneT_ = 0; }  // no power here: call someone
        break;
      case State::Think:  // the search takes a moment, so stand still first
        if ((dwell_ += dt) > 0.10f) decide();
        break;
      case State::Look:  // wait for two pictures taken from here
        if (views_ >= 2 || t_ - lookAt_ > 6.0f) {
          for (int j = 0; j < map.ny; ++j)  // could not be judged from here: do not come back for it
            for (int i = 0; i < map.nx; ++i)
              if (map.unchecked(i, j) && inView(i, j)) map.dismiss(i, j);
          next();
        }
        break;
      case State::Done:
        doneT_ += dt;
        out.buzzer = beepBeep(doneT_);
        break;
      case State::Fault: out.buzzer = fmodf(t_, 1.0f) < 0.1f; break;
      default: break;
    }
    out.brake = !active() || st_ == State::EdgeStop || st_ == State::Think || st_ == State::Look || (st_ == State::Square && sq_ == 2) ||
                ((st_ == State::Home || st_ == State::Launch) && v == 0 && w == 0);
    out.push = st_ == State::Stow && dwell_ < 1.6f;
    out.wheels = inverseKinematics(v, w, cfg.track);
    cmd_ = out.brake ? Wheels{0, 0} : out.wheels;
    out.roller = active() && st_ != State::Look && st_ != State::Think && st_ != State::Launch && st_ != State::Home;
    if (cfg.tool == Tool::Wiper && st_ == State::Drive && phase_ == 0) {  // squirts on the first pass, dry after
      if (path_ - sprayedAt_ >= cfg.sprayEvery) { sprayedAt_ = path_; spray_ = cfg.sprayFor; }
      out.pump = spray_ > 0;
      spray_ -= dt;
    } else spray_ = 0;
    out.fan = cfg.tool == Tool::Vacuum && (out.roller || st_ == State::Look || st_ == State::Think);  // do not stop and start it all the time
    return out;
  }

  // Two short beeps, three times over: "come and take me".
  static bool beepBeep(float t) { const float p = fmodf(t, 3.0f); return t < 9.0f && (p < 0.15f || (p > 0.30f && p < 0.45f)); }

 private:
  bool active() const {
    return st_ == State::Rotate || st_ == State::Drive || st_ == State::EdgeStop || st_ == State::Backoff ||
           st_ == State::Think || st_ == State::Look || st_ == State::Square ||
           st_ == State::Launch || st_ == State::Home;
  }
  // A wheel that was told to turn 3 cm (1 cm once it has been seen turning) and
  // counted less than a quarter of that is blocked, or its encoder has come off. Then the speed control turns it faster
  // and faster while the robot believes it stands still: stop.
  bool wheelSilent(const Inputs& in, float dt) {
    const float cmd[2] = {cmd_.l, cmd_.r}, got[2] = {in.dLeft, in.dRight};
    bool silent = false;
    for (int i = 0; i < 2; ++i) {
      if (cmd[i] == 0 || (cmd[i] > 0) != (told_[i] > 0)) { told_[i] = cmd[i] > 0 ? 1e-6f : 0; did_[i] = 0; turning_[i] = false; }
      if (cmd[i] == 0) continue;
      told_[i] += cmd[i] * dt;
      did_[i] += got[i];
      if (fabsf(told_[i]) < (turning_[i] ? 0.01f : 0.03f)) continue;
      turning_[i] = did_[i] / told_[i] >= 0.25f;
      silent |= !turning_[i];
      told_[i] = cmd[i] > 0 ? 1e-6f : 0; did_[i] = 0;
    }
    return silent;
  }
  // The wheels have turned the robot by 0.3 rad, to and fro, and the gyro has seen less than
  // 40% of it: the gyro has frozen, or something holds the robot.
  bool gyroSilent(const Inputs& in, float dt) {
    const float w = (in.dRight - in.dLeft) / cfg.track;
    if (fabsf(w) < 0.2f * dt) return false;  // on a straight line the wheels' own errors would add up
    wheelTurn_ += fabsf(w); gyroTurn_ += (w > 0 ? 1 : -1) * (in.gyroZ - bias_) * dt;
    if (wheelTurn_ < 0.3f) return false;
    const bool silent = gyroTurn_ < 0.4f * wheelTurn_;
    wheelTurn_ = gyroTurn_ = 0;
    return silent;
  }
  void fail(Fault f) { fault_ = f; st_ = State::Fault; v_ = 0; }
  bool stroking() const { return wp_.kind == Waypoint::Stroke; }
  float bearing() const { return atan2f(wp_.y - odo.pose.y, wp_.x - odo.pose.x); }
  bool atGoal() const { return hypotf(wp_.x - odo.pose.x, wp_.y - odo.pose.y) < 0.015f; }

  // Position uncertainty (m): placement and typing error at first, then growing
  // with travel until an edge is seen again. 12% allows for a robot put down
  // about 7 degrees off square.
  float doubt(int axis) const { return fminf(doubt_[axis] + 0.12f * (path_ - seenAt_[axis]), 0.16f); }

  uint8_t ahead4() const { return (uint8_t)(1 << (lroundf(lineTh_ / (kPi / 2)) & 3)); }  // which of the four sides the line leads to
  bool rolling() const { return rolls_ && fabsf(wrapPi(odo.pose.th - rollTh_)) < 0.15f; }
  // ---- a far side where no edge has been seen: another table may stand there, and nothing would stop the robot.
  bool hidden(int axis) const { return relocaliseEnabled && (!(seen_ & (1 << axis)) || (open_ & (1 << axis))); }
  // The table as far as it is safe to turn or to drive along the side.
  float usable(int axis) const { return (axis ? H_ : W_) - (hidden(axis) ? cfg.keepOff : 0); }
  bool nearHidden(int axis, const Waypoint& w) const {
    const float d = w.kind != Waypoint::Stroke ? 0 : w.len > 0 ? w.len : 9, from = axis ? w.y : w.x, to = from + d * (axis ? sinf(w.th) : cosf(w.th));
    return hidden(axis) && fmaxf(from, to) > (axis ? H_ : W_) - 0.32f;
  }
  // Before it goes near such a side: touch the opposite edge if the count of the way has grown stale. Then
  // look for the edge once, straight on, because a wrong heading hardly matters that way. Returns the heading to go, or 9.
  float probe(int axis) const {
    const float out = axis ? kPi / 2 : 0;
    const bool known = open_ & (1 << axis);  // it keeps away from that side already, so there is more room for error
    if (stray_[axis] > (known ? 0.055f : 0.03f) && !(open_ & (4 << axis))) return wrapPi(out + kPi);
    return known ? 9 : out;
  }
  // Driving along it: stop while there is still room to turn.
  bool strayed() const {
    for (int a = 0; a < 2; ++a)
      if (hidden(a) && fabsf(a ? cosf(odo.pose.th) : sinf(odo.pose.th)) > 0.7f && (a ? H_ - odo.pose.y : W_ - odo.pose.x) - kSpin < stray_[a]) return true;
    return false;
  }
  // Turning on the spot swings a wheel towards what is ahead. Past the place where an edge should have been, or
  // still at an edge because a side sensor met another one in the corner, back up first, along its own track.
  void backUpToTurn(float turn) {
    const float c = cosf(odo.pose.th), s = sinf(odo.pose.th);
    const int a = fabsf(s) > fabsf(c);
    const float to = a ? s : c, at = a ? odo.pose.y : odo.pose.x, left = to > 0 ? (a ? H_ : W_) - at : at;
    if (fabsf(turn) < 0.15f || fabsf(to) < 0.95f || left > kSpin + 0.015f || rearRoom() < 0.02f) return;
    beginBackoff(cfg.safeMargin + cfg.keepOff - left, false); retrace_ = true;
  }

  void enter() {
    rolls_ = st_ == State::Drive || st_ == State::Think || st_ == State::Look; rollTh_ = odo.pose.th;
    st_ = State::Rotate; rotTrips_ = 0; segT_ = 0;
    if (wp_.kind == Waypoint::Line || wp_.kind == Waypoint::Back || wp_.kind == Waypoint::Look) {
      lineTh_ = wp_.th; goalX_ = wp_.x; goalY_ = wp_.y;
    } else if (stroking() && wp_.len > 0) {
      lineTh_ = wp_.th;
      goalX_ = wp_.x + wp_.len * cosf(wp_.th);
      goalY_ = wp_.y + wp_.len * sinf(wp_.th);
    } else if (stroking()) {
      lineTh_ = wp_.th;
      // Look for the edge up to 65 mm past where it should be, depending on how
      // sure we are. Even if every sensor fails the wheels then stop on the table.
      const float c = cosf(wp_.th), s = sinf(wp_.th);
      // An edge that these sensors have seen in this run is there: look further for it.
      const float unsure = doubt(fabsf(c) > 0.5f ? 0 : 1);
      past_ = open_ & ahead4() ? 0 : seen_ & ahead4() ? fminf(0.03f + unsure, 0.15f) : fminf(0.03f + 0.5f * unsure, 0.065f);
      const float reach = kCliffPos[0].x - past_;
      goalX_ = fabsf(c) > 0.5f ? (c > 0 ? W_ - reach : reach) : wp_.x;
      goalY_ = fabsf(s) > 0.5f ? (s > 0 ? H_ - reach : reach) : wp_.y;
    } else {
      goalX_ = wp_.x; goalY_ = wp_.y;
      lineTh_ = atGoal() ? wp_.th : bearing();
    }
    backUpToTurn(wrapPi(lineTh_ - odo.pose.th));
  }
  void go(const Waypoint& w) { wp_ = w; tries_ = 0; enter(); }
  void think() { st_ = State::Think; dwell_ = 0; v_ = 0; segT_ = 0; qi_ = qn_ = 0; resume_ = false; }

  void next() {
    if (st_ == State::Fault) return;
    if (resume_) { resume_ = false; return go(saved_); }
    if (homing_) return qi_ < qn_ ? go(route_[qi_++]) : approach();
    if (low_ && dockEnabled) return finish();  // back while there is power left
    const float m = cfg.safeMargin;
    if (cluttered() && phase_ == 0) phase_ = 1;  // straight rows no longer fit
    if (phase_ == 0) {  // boustrophedon rows
      while (row_ < 2 * rows_) {
        const int r = row_ / 2;
        // The first row, then the last and back towards the first: so the far edge is found early, and straight on.
        const float y = fminf(m + (r ? rows_ - r : 0) * pitch_, fmaxf(usable(1) - m, m)), th = r % 2 == 0 ? 0 : kPi;
        if (row_ % 2 == 0 && r > 0 && nearHidden(1, {0, y, 0, Waypoint::Line, 0}) && probe(1) < 9) return go({odo.pose.x, odo.pose.y, probe(1), Waypoint::Stroke, 0});
        if (row_++ % 2 == 0) { if (r > 0) return go({odo.pose.x, y, th, Waypoint::Hop, 0}); }
        else return go({0, y, th, Waypoint::Stroke, 0});
      }
      phase_ = 1;
    }
    if (qi_ < qn_) return go(route_[qi_++]);
    think();
  }

  // Standing still. Decide what is most worth doing next.
  void decide() {
    if (homing_) return approach();
    if (low_ && dockEnabled) return finish();
    if (!touchupEnabled || touch_ >= cfg.maxTouchups) return finish();
    const bool dirt = map.cells(&CoverageMap::dirtyLeft) >= 4;
    // The last slivers next to a cup can be out of reach, and the camera can call
    // clean ground dirty for ever. Stop wiping when it no longer gets us anywhere.
    const int s = map.cells(&CoverageMap::settled);
    if (s > best_ + 3) { best_ = s; stale_ = 0; }
    const bool wipe = (dirt || map.fraction() < cfg.coverageTarget) && stale_ < cfg.patience;
    if (!cluttered() && wipe && plan()) {
      ++touch_; ++stale_; qi_ = 0; qn_ = 2;
      route_[0] = {pend_.x, pend_.y, pend_.th, Waypoint::Hop, 0}; route_[1] = pend_;
      for (int a = 0; a < 2; ++a) if (nearHidden(a, pend_) && probe(a) < 9) { route_[0] = {odo.pose.x, odo.pose.y, probe(a), Waypoint::Stroke, 0}; qn_ = 1; break; }
      return next();
    }
    const CoverageMap* w = items.avoidWet ? &map : nullptr;
    bool room = grid_.explore(odo.pose, items, usable(0), usable(1), cfg, rearReach(0), rearReach(1), false, w);
    if (!room && boxed_ < 4 && canBack(0.05f)) { ++boxed_; return beginBackoff(0.05f, true); }  // back off to get room to turn
    if (!room && boxed_ < 8) { boxed_ += 4; room = grid_.explore(odo.pose, items, usable(0), usable(1), cfg, rearReach(0), rearReach(1), true, w); }
    else if (room) boxed_ = 0;
    if (room && cluttered() && wipe && grid_.stroke(map, cfg)) { ++touch_; ++stale_; return follow(); }
    if (room && eyes_ && looks_ < cfg.maxLooks && stale_ < cfg.patience && grid_.look(map)) { ++looks_; return follow(); }
    finish();
  }
  void follow() {
    qi_ = 0; qn_ = grid_.length;
    for (int i = 0; i < qn_; ++i) route_[i] = grid_.route[i];
    for (int a = 0; a < 2 && !homing_; ++a) {
      bool near = false;
      for (int i = 0; i < qn_; ++i) near |= nearHidden(a, route_[i]);
      if (!near || probe(a) > 8 || !grid_.edge((int)lroundf(probe(a) / (kPi / 2)) & 3, dockEnabled ? pod_.y : -1)) continue;
      qn_ = grid_.length;
      for (int i = 0; i < qn_; ++i) route_[i] = grid_.route[i];
      break;
    }
    next();
  }
  void finish() {
    if (dockEnabled) { homing_ = true; squared_ = false; landings_ = detours_ = 0; qi_ = qn_ = 0; return approach(); }
    st_ = State::Done; v_ = 0; doneT_ = 0;
  }

  // ---- out from the container and back onto it
  void launch(bool first) {
    first_launch_ = first; stowed_ = false; released_ = false;
    st_ = State::Launch; v_ = 0; dwell_ = 0; segT_ = 0; backFrom_ = odo.pose;
  }
  // Drive forward, off the container. The click of the latch says exactly how far
  // from the edge the robot is.
  void launching(const Inputs& in, float dt, float& v, float& w) {
    if ((dwell_ += dt) < 1.0f) return;  // hands off
    if (low_ && !released_) return fail(Fault::LowBattery);
    if (!released_ && !in.docked) {
      released_ = true;
      odo.pose.x = Body::kDockX;
      doubt_[0] = 0.015f; seenAt_[0] = path_; stray_[0] = 0;
      if (first_launch_) pod_ = {odo.pose.x - Body::kDockX * cosf(odo.pose.th), odo.pose.y - Body::kDockX * sinf(odo.pose.th), 0};
    }
    if (!released_ && odo.pose.x > backFrom_.x + 0.06f) return fail(Fault::NoClip);
    if (released_ && odo.pose.x > Body::kDockX + 0.035f) {
      if (!first_launch_) return phase_ == 0 ? next() : think();
      if (!squareUp) return next();
      st_ = State::Square; sq_ = 0; segT_ = 0;
      return;
    }
    v = 0.05f;
    w = clampf(2 * wrapPi(backFrom_.th - odo.pose.th), -0.3f, 0.3f);
  }
  // The point in front of the container where the landing starts.
  static constexpr float kApproach = Body::kDockX + 0.17f;
  void approach() {
    qi_ = qn_ = 0;
    const float ay = fmaxf(pod_.y, cfg.safeMargin);
    if (hypotf(odo.pose.x - kApproach, odo.pose.y - ay) < (squared_ ? 0.10f : 0.06f)) {
      if (squared_) { st_ = State::Home; home_ = 0; dwell_ = 0; segT_ = 0; return; }
      squared_ = true; ++landings_;
      st_ = State::Square; sq_ = 0; segT_ = 0;
      return;
    }
    squared_ = false;
    if (wetLanding()) return callFromHere();
    if (++detours_ > 12) return cluttered() ? callFromHere() : fail(Fault::NoDock);
    if (!cluttered()) { route_[0] = {kApproach, ay, odo.pose.th, Waypoint::Hop, 0}; qn_ = 1; return next(); }
    const CoverageMap* w = items.avoidWet ? &map : nullptr;
    bool ok = grid_.explore(odo.pose, items, usable(0), usable(1), cfg, rearReach(0), rearReach(1), false, w) && grid_.to(kApproach, ay);
    if (!ok && boxed_ < 4 && canBack(0.05f)) { ++boxed_; return beginBackoff(0.05f, true); }
    if (!ok) ok = grid_.explore(odo.pose, items, usable(0), usable(1), cfg, rearReach(0), rearReach(1), true, w) && grid_.to(kApproach, ay);
    if (!ok) return callFromHere();  // shut in by items
    if (grid_.length == 0) { route_[0] = {kApproach, ay, odo.pose.th, Waypoint::Hop, 0}; qn_ = 1; return next(); }
    follow();
  }
  void callFromHere() { homing_ = false; st_ = State::Done; v_ = 0; doneT_ = 0; }
  // Vacuum version: liquid where it squares up, turns or backs in.
  bool wetLanding() const {
    if (!items.avoidWet || !map.anyWet()) return false;
    const float y1 = fmaxf(pod_.y, cfg.safeMargin) + Planner::kWetTurn;
    for (int j = 0; j < map.ny && (j + 0.5f) * CoverageMap::kCell < y1; ++j)
      for (int i = 0; i < map.nx && (i + 0.5f) * CoverageMap::kCell < kApproach + Planner::kWetTurn; ++i)
        if (map.wet(i, j) && (i + 0.5f) * CoverageMap::kCell > 0.02f) return true;
    return false;
  }
  void missed() {
    if (home_ == 2) {
      // Both kinds of miss say where we are. Either the sensor behind the caster is
      // on the edge, or we stand against the container with the wheels slipping.
      const bool edge = trip_ & kRearMask;
      odo.pose.x = edge ? -kCliffPos[kRear].x : Body::kDockX;
      doubt_[0] = 0.015f; seenAt_[0] = path_; stray_[0] = 0;
    }
    if (landings_ >= cfg.maxLandings) return fail(Fault::NoDock);
    dwell_ = 0; v_ = 0; squared_ = false;
    if (home_ >= 2) home_ = 3;  // drive out and go round again
    else { ++landings_; squared_ = true; st_ = State::Square; sq_ = 0; segT_ = 0; }
  }
  // Where to aim. If the container was not where it was left, someone has knocked
  // it: search to either side of the old place.
  float berth() const {
    static const float off[5] = {0, 0.018f, -0.018f, 0.036f, -0.036f};
    const float y = pod_.y + off[(landings_ > 0 ? landings_ - 1 : 0) % 5];
    return fmaxf(y, Body::kWheelY + 0.012f);
  }
  // Squared up on the side edge, facing it. Slide level with the container, turn
  // away from it, and back in slowly.
  void landing(const Inputs& in, float dt, float& v, float& w) {
    dwell_ += dt;
    switch (home_) {
      case 0: {
        const float e = odo.pose.y - berth();  // facing -y: too far in means drive forward
        if (fabsf(e) < 0.001f) { home_ = 1; break; }
        v = clampf(2 * e, -0.05f, 0.05f);
        if (fabsf(v) < 0.01f) v = v > 0 ? 0.01f : -0.01f;
        w = clampf(2 * wrapPi(-kPi / 2 - odo.pose.th), -0.3f, 0.3f);
        break;
      }
      case 1: {
        const float e = wrapPi(-odo.pose.th);
        if (fabsf(e) < 0.005f) { home_ = 2; dwell_ = 0; trip_ = 0; break; }
        w = clampf(4 * e, -cfg.wMax, cfg.wMax);
        if (fabsf(w) < 0.12f) w = w > 0 ? 0.12f : -0.12f;
        break;
      }
      case 2: {
        if (in.docked) { st_ = State::Stow; dwell_ = 0; homing_ = false; pod_.y = berth(); odo.pose = {Body::kDockX, pod_.y, 0}; doubt_[0] = doubt_[1] = 0.015f; seenAt_[0] = seenAt_[1] = path_; return; }
        const float left = odo.pose.x - Body::kDockX;
        // How far we are from the edge is only as good as the last edge seen that
        // way, so keep creeping for as long as that could explain it. The sensor
        // behind the caster stops the robot if the container is not there.
        if (left < -0.02f - doubt(0) || dwell_ > 14.0f) return missed();
        v = left > 0.03f + doubt(0) ? -0.08f : -0.03f;
        const float aim = left > 0.03f ? clampf(4 * (odo.pose.y - berth()), -0.15f, 0.15f) : 0;
        w = clampf(4 * wrapPi(aim - odo.pose.th), -0.4f, 0.4f);
        break;
      }
      default:
        if (dwell_ < 0.3f) break;
        if (odo.pose.x >= kApproach - 0.01f) return approach();
        v = 0.08f;
        w = clampf(2 * wrapPi(-odo.pose.th), -0.3f, 0.3f);
    }
  }

  void perceive(const uint8_t* v) {
    if (st_ == State::Look && shotAt_ >= lookAt_) ++views_;
    if (shotAt_ >= facedAt_) aheadSeen_ = true;
    if (items.avoidWet) {  // not dirt this version can take
      for (int i = 0; i < 144; ++i) dry_[i] = v[i] == (uint8_t)Seen::Spill ? (uint8_t)Seen::Unknown : v[i];
      map.look(dry_, shot_); map.lookWet(v, shot_);
    } else map.look(v, shot_);
    items.look(v, shot_, W_, H_, [this](float x, float y, float r) { map.markDisc(x, y, r + 0.02f, false); });  // taken away: wipe there too
  }
  bool inView(int i, int j) const {
    const float c = cosf(odo.pose.th), s = sinf(odo.pose.th);
    const float dx = (i + 0.5f) * CoverageMap::kCell - odo.pose.x, dy = (j + 0.5f) * CoverageMap::kCell - odo.pose.y;
    const float u = dx * c + dy * s, w = -dx * s + dy * c;
    return u > ViewGeometry::kNear && u < ViewGeometry::kNear + ViewGeometry::kSize && fabsf(w) < ViewGeometry::kSize * 0.5f;
  }
  // Is a confirmed item in the part of this line still to be driven, and close?
  bool blockedAhead() const {
    const float c = cosf(lineTh_), s = sinf(lineTh_);
    const float along = (goalX_ - odo.pose.x) * c + (goalY_ - odo.pose.y) * s;
    for (int i = 0; i < items.n; ++i) {
      const Item& it = items.item[i];
      if (!it.confirmed() || it.kind() == 2) continue;  // liquid: see wetAhead
      const float dx = it.x - odo.pose.x, dy = it.y - odo.pose.y, u = dx * c + dy * s, w = fabsf(-dx * s + dy * c);
      const float room = Body::room(u, w, it.r);
      if (u > 0 && w < Body::kHalf + it.r + 0.002f && room < 0.03f + v_ * v_ / cfg.accel && room < along - 0.01f) return true;
    }
    return false;
  }
  bool cluttered() const { return items.any() || (items.avoidWet && map.anyWet()); }
  // Runs f(i, j, u) over the cells between u0 and u1 ahead of the axle that roller or wheels will cross.
  template <class F> void strip(float u0, float u1, F f) const { strip(lineTh_, u0, u1, f); }
  template <class F> void strip(float th, float u0, float u1, F f) const {
    constexpr float cell = CoverageMap::kCell;
    const float c = cosf(th), s = sinf(th), mid = (u0 + u1) * 0.5f, r = hypotf((u1 - u0) * 0.5f, Planner::kWetHalf);
    const float x = odo.pose.x + mid * c, y = odo.pose.y + mid * s;
    for (int j = (int)fmaxf(0, (y - r) / cell); j < map.ny && j * cell < y + r; ++j)
      for (int i = (int)fmaxf(0, (x - r) / cell); i < map.nx && i * cell < x + r; ++i) {
        const float dx = (i + 0.5f) * cell - odo.pose.x, dy = (j + 0.5f) * cell - odo.pose.y, u = dx * c + dy * s;
        if (u >= u0 && u < u1 && fabsf(-dx * s + dy * c) < Planner::kWetHalf) f(i, j, u);
      }
  }
  float leftToGo() const { return (goalX_ - odo.pose.x) * cosf(lineTh_) + (goalY_ - odo.pose.y) * sinf(lineTh_); }
  bool wetAhead() const {
    if (!items.avoidWet || !map.anyWet()) return false;
    const float left = leftToGo(), stop = 0.01f + v_ * v_ / (2 * cfg.accel);
    bool hit = false;
    strip(cfg.rollerX, Planner::kWetFront + fminf(stop, left), [&](int i, int j, float) { hit |= map.wet(i, j); });
    return hit;
  }
  // May it reverse by d? Not over the rear edge, and not into liquid it knows about.
  bool canBack(float d) const {
    if (rearRoom() <= 0.015f) return false;
    if (!items.avoidWet || !map.anyWet()) return true;
    bool hit = false;
    strip(odo.pose.th, -(Planner::kWetRear + d), 0, [&](int i, int j, float) { hit |= map.wet(i, j); });
    return !hit;
  }
  // Is there a part of the coming stretch that no picture has shown yet, but the next one will?
  bool blind() const {
    if (!items.avoidWet || !eyes_ || aheadSeen_ || t_ - facedAt_ > 1.5f) return false;
    int n = 0;
    strip(ViewGeometry::kNear, ViewGeometry::kNear + fminf(0.15f, leftToGo()), [&](int i, int j, float) { n += map.unseen(i, j); });
    return n > 3;
  }
  void onWet(uint16_t f) {
    const float c = cosf(odo.pose.th), s = sinf(odo.pose.th);
    for (int k = 0; k < kFeelers; ++k)
      if (f >> k & 1) map.soakDisc(odo.pose.x + kFeelerPos[k].x * c - kFeelerPos[k].y * s, odo.pose.y + kFeelerPos[k].x * s + kFeelerPos[k].y * c, 0.025f);
    if (st_ == State::Square && inRun_) {  // in the middle of a run: no verdict on the sensors, test them again at another place
      inRun_ = false; testedAt_ = t_ - cfg.recheck + 15; st_ = State::Rotate;
    }
    if (st_ == State::Launch || st_ == State::Square) {  // it was put down in front of a puddle: too near for the camera
      if (items.n < ItemList::kMax) { Item& it = items.item[items.n++]; it = Item(); it.x = odo.pose.x + 0.11f * c; it.y = odo.pose.y + 0.11f * s; it.score = 6; it.asWet = 3; it.known = true; }
      if (!homing_) paused_ = st_;
      return callFromHere();
    }
    if (st_ != State::Drive && st_ != State::Rotate) return;
    resume_ = false; qi_ = qn_ = 0;
    beginBackoff(0.04f, true);
  }
  bool maybeAhead() const {
    const float c = cosf(odo.pose.th), s = sinf(odo.pose.th);
    for (int i = 0; i < items.n; ++i) {
      const float dx = items.item[i].x - odo.pose.x, dy = items.item[i].y - odo.pose.y;
      const float u = dx * c + dy * s;
      if (u > Body::kFront - 0.07f && u < ViewGeometry::kNear + 0.33f && fabsf(-dx * s + dy * c) < Body::kHalf + 0.035f + items.item[i].r) return true;
    }
    return false;
  }

  void moveInward() {
    if (!resume_) saved_ = wp_;
    resume_ = true;
    const float m = cfg.safeMargin;
    go({clampf(odo.pose.x, m, usable(0) - m), clampf(odo.pose.y, m, usable(1) - m), odo.pose.th, Waypoint::Hop, 0});
    if (items.any()) { resume_ = false; qi_ = qn_ = 0; }  // the planned route no longer starts here
  }

  // Closed-loop touch-up: pick the stroke that cleans the most missed cells per
  // second. Used while the
  // table is clear; Planner takes over once there are items to avoid.
  bool plan() {
    const float m = cfg.safeMargin;
    float best = 0;
    for (int d = 0; d < 4; ++d) {
      const bool alongX = d % 2 == 0;
      const float B = usable(alongX);
      for (float b = m; b <= B - m + 1e-4f; b += CoverageMap::kCell) scan(d, b, best);
    }
    return best > 0;
  }
  // d: 0..3 = +x, +y, -x, -y. b: lateral position.
  // u runs along the stroke from the edge behind (0) to the edge ahead (L).
  void scan(int d, float b, float& best) {
    const float m = cfg.safeMargin, cell = CoverageMap::kCell;
    const int half = (int)(cfg.rollerWidth * 0.5f / cell), jc = (int)(b / cell + 0.5f);
    const bool alongX = d % 2 == 0, pos = d < 2;
    const float L = alongX ? W_ : H_, th = d == 0 ? 0 : d == 1 ? kPi / 2 : d == 2 ? kPi : -kPi / 2;
    const int nA = alongX ? map.nx : map.ny, nB = alongX ? map.ny : map.nx;
    const float axleEnd = L - m;  // the stroke really ends at the cliff, a little further on
    int gain = 0;
    for (int k = nA - 1; k >= 0; --k) {
      const int a = pos ? k : nA - 1 - k;
      for (int j = jc - half; j < jc + half; ++j)
        if (j >= 0 && j < nB && !(alongX ? map.settled(a, j) : map.settled(j, a))) gain += (alongX ? map.dirty(a, j) : map.dirty(j, a)) ? 5 : 1;
      const float u = k * cell - cfg.rollerX;  // axle position that puts the roller here
      if (u > axleEnd - 0.02f) continue;
      if (u < m + (pos ? 0 : L - usable(!alongX))) break;
      if (gain < 4) continue;
      const float w = pos ? u : L - u, x = alongX ? w : b, y = alongX ? b : w;
      const float hop = hypotf(x - odo.pose.x, y - odo.pose.y);
      const float hopTh = hop > 0.015f ? atan2f(y - odo.pose.y, x - odo.pose.x) : odo.pose.th;
      const float turn = fabsf(wrapPi(hopTh - odo.pose.th)) + fabsf(wrapPi(th - hopTh));
      const float cost = 1.8f + turn / cfg.wMax + (hop + axleEnd - u) / cfg.vMax;
      if (gain / cost > best) { best = gain / cost; pend_ = {x, y, th, Waypoint::Stroke, 0}; }
    }
  }
  void onBump(uint8_t side) {
    if (++bumps_ > cfg.maxBumps) return fail(Fault::TooManyBumps);
    const float bx = Body::bump(side).x, by = Body::bump(side).y;
    const float c = cosf(odo.pose.th), s = sinf(odo.pose.th);
    const float x = odo.pose.x + bx * c - by * s, y = odo.pose.y + bx * s + by * c;
    items.touch(x, y);
    map.markDisc(x, y, 0.06f);  // nothing to wipe underneath a cup
    resume_ = false; qi_ = qn_ = 0;
    beginBackoff(0.08f, true);
  }

  // Before the first row and before landing: creep to the near side edge, then
  // swing right and left so that every front sensor crosses it. A line through
  // those points gives the heading and the distance, however crookedly the robot
  // was put down.
  void square(const Inputs& in, float dt, float& v, float& w) {
    switch (sq_) {
      case 0: {
        const float e = wrapPi(-kPi / 2 - odo.pose.th);
        w = clampf(4 * e, -cfg.wMax, cfg.wMax);
        if (fabsf(e) < 0.02f) { w = 0; sq_ = 1; backFrom_ = odo.pose; reacted_ = 0; }
        break;
      }
      case 1:
        v = 0.06f;
        w = clampf(2 * wrapPi(-kPi / 2 - odo.pose.th), -0.3f, 0.3f);
        // No edge where one must be: stop while the wheels are still on the table.
        if (odo.pose.y < kCliffPos[0].x - (homing_ ? 0.045f + fminf(doubt(1), 0.05f) : 0.065f)) homing_ ? next() : fail(Fault::LostEdge);
        break;
      case 2: {
        dwell_ += dt;
        if (dwell_ < 0.25f) break;
        backFrom_ = odo.pose; sq_ = 3;
        break;
      }
      default: {
        int l = 0, o = 0;  // outermost front sensors, left and right
        for (int i = 0; i < kCliffs; ++i)
          if (kFrontMask & (1 << i)) { if (kCliffPos[i].y > kCliffPos[l].y) l = i; if (kCliffPos[i].y < kCliffPos[o].y) o = i; }
        const bool lost = fabsf(wrapPi(odo.pose.th - backFrom_.th)) > 0.6f;
        const uint8_t L = (uint8_t)(1 << l), R = (uint8_t)(1 << o);
        if (sq_ == 3) {
          w = -0.35f;
          if ((in.cliff & L) && !(in.cliff & R)) { sq_ = 4; crossed_ = 0; before_ = in.cliff; w = 0; }
          else if (lost) { if (!(reacted_ & L)) return fail(Fault::DeadSensor); sq_ = 5; }  // turned over an edge and saw nothing
          break;
        }
        if (sq_ == 4) {
          for (int i = 0; i < kCliffs; ++i)
            if ((kFrontMask & (1 << i)) && ((in.cliff ^ before_) & (1 << i))) { cross_[i] = onTable(i); crossed_ |= (uint8_t)(1 << i); }
          before_ = in.cliff;
          w = 0.25f;
          if ((crossed_ & L) && (crossed_ & R)) { fitEdge(); face_ = -kPi / 2; dwell_ = 0; sq_ = due(15) ? 6 : 5; }  // also before every landing: it backs towards an edge
          else if (lost) { if (!(reacted_ & R)) return fail(Fault::DeadSensor); sq_ = 5; }
          break;
        }
        if (sq_ >= 6) { testSensors(in, dt, v, w, L, R); break; }
        advance_ = true; wp_ = {0, 0, 0, Waypoint::Hop, 0};
        beginBackoff(cfg.backoff, true);
      }
    }
  }
  // A sensor can also go blind later, with food stuck to it. The front ones watch
  // each other; nothing watches the sides and the rear. So the test is made again
  // now and then, where a stroke ends square to an edge and away from corners.
  bool due(float after) const { return selfTest && (!tested_ || t_ - testedAt_ > after); }
  float ahead() const { return fabsf(cosf(face_)) > 0.5f ? (cosf(face_) > 0 ? W_ - odo.pose.x : odo.pose.x) : sinf(face_) > 0 ? H_ - odo.pose.y : odo.pose.y; }
  bool facesEdge() {
    const float th = odo.pose.th, x = odo.pose.x, y = odo.pose.y;
    face_ = wrapPi(roundf(th / (kPi / 2)) * (kPi / 2));
    const bool ends = fabsf(cosf(face_)) > 0.5f;  // a short side; the container hangs on the one at x = 0
    const float clear = 0.16f + fminf(stray_[ends], 0.06f);  // to the corners, where a sensor would see the other edge
    if (fabsf(wrapPi(th - face_)) > 0.12f || ahead() < 0.07f || ahead() > 0.115f) return false;
    if (dockEnabled && ends && cosf(face_) < 0 && fabsf(y - pod_.y) < 0.25f) return false;
    return ends ? y > clear && y < H_ - clear : x > clear && x < W_ - clear;
  }
  // Standing square to the edge at a known distance. Lean over it until all three
  // front sensors must see it, back up a little and turn once on the spot: the
  // outer front ones, the sides and the rear then pass over the edge one by one,
  // while the wheels stay 12 mm inside. One full turn between two crossings of
  // the same sensor also tells how much the gyro over- or under-reads.
  // A sensor that stays silent gets one more chance 4 mm closer to the edge.
  void retest() {
    if (closer_ > 0) return fail(Fault::DeadSensor);
    closer_ = 0.004f; sq_ = 6; dwell_ = 0;
  }
  static constexpr float kLean = 0.0955f, kSpin = Body::kWheelY + 0.0125f, kTooNear = Body::kWheelY + 0.004f;
  void setAhead(float d) { const float by = ahead() - d; odo.pose.x += by * cosf(face_); odo.pose.y += by * sinf(face_); }
  void testSensors(const Inputs& in, float dt, float& v, float& w, uint8_t L, uint8_t R) {
    const float e = wrapPi(face_ - odo.pose.th);
    if (sq_ < 9) w = clampf(4 * e, -0.6f, 0.6f);
    switch (sq_) {
      case 6: if (fabsf(e) < 0.01f) sq_ = 7; break;
      case 7:
        v = 0.03f;
        if (ahead() > kLean - closer_) break;
        v = 0;
        if ((dwell_ += dt) < 0.10f) break;
        if ((in.cliff & kFrontMask) != kFrontMask) return retest();
        sq_ = 8;
        break;
      case 8:
        v = -0.04f;
        if (inRun_ && (in.cliff & kFrontMask)) setAhead(kCliffPos[0].x);  // it rolled on after the stop; where the sensors see the table again is the edge
        if (ahead() >= kSpin - closer_) { v = 0; sq_ = 9; spun_ = 0; mark_ = -1; saw_ = 0; clear_ = 0; left_ = back_ = 0; before_ = in.cliff; }
        break;
      case 10: {  // too near: straight inwards, forwards or backwards, whichever way it stands
        const float c = cosf(odo.pose.th - face_);
        if (fabsf(c) < 0.3f) { w = 1.4f; near_ = path_; break; }
        w = 0; v = c > 0 ? -0.06f : 0.06f;
        if (path_ - near_ < 0.06f) break;
        v = 0;
        if (!inRun_) { sq_ = 0; break; }
        inRun_ = false; testedAt_ = t_ - cfg.recheck + 15;  // no verdict: again at another place
        return after_ ? next() : enter();
      }
      default: {
        w = 1.4f;
        spun_ += (in.gyroZ - bias_) * dt;
        saw_ |= in.cliff; clear_ |= (uint8_t)~in.cliff;
        for (int i = 0; i < kCliffs; ++i) {
          const uint8_t b = (uint8_t)(1 << i);
          if (in.cliff & ~before_ & ~back_ & b) { out_[i] = spun_; left_ |= b; }
          if (~in.cliff & before_ & left_ & ~back_ & b) { in_[i] = spun_; back_ |= b; }
          // Over the edge for longer than a turn at a safe distance allows: slipping wheels carried the robot outwards.
          if ((in.cliff & left_ & ~back_ & b) && spun_ - out_[i] > 2 * acosf(kTooNear / hypotf(kCliffPos[i].x, kCliffPos[i].y))) { setAhead(kTooNear); near_ = path_; sq_ = 10; return; }
        }
        const bool rose = in.cliff & ~before_ & R;
        before_ = in.cliff;
        const bool again = rose && mark_ >= 0 && spun_ - mark_ > 1.8f * kPi;
        if (rose && mark_ < 0) { mark_ = spun_; markTh_ = odo.pose.th; }
        if (!again && spun_ < (mark_ < 0 ? 0 : mark_) + 2.4f * kPi) break;
        if (!again) return retest();
        const uint8_t must = (uint8_t)(L | R | kRearMask | (useSideCliffs ? kSideMask : 0));
        const float was = gain_;
        gain_ = clampf(2 * kPi / (spun_ - mark_), 0.85f, 1.15f);
        odo.pose.th = markTh_;  // the same sensor on the same edge: the same heading
        // A sensor leaves the table and comes back at equal angles on both sides of the
        // edge's normal. The middle of that arc says where the edge points, its width how far it is.
        float turn = 0, dist = 0; int n = 0;
        for (int i = 0; i < kCliffs; ++i) if (back_ & (1 << i)) {
          const float x = kCliffPos[i].x, y = kCliffPos[i].y, mid = 0.5f * (out_[i] + in_[i] - w * dt);  // read every dt: on average half of it late
          turn += wrapPi(markTh_ + (mid - mark_) * gain_ + atan2f(y, x) - face_);
          dist += hypotf(x, y) * cosf(0.5f * (in_[i] - out_[i]) * gain_); ++n;
        }
        if (n > 2) {
          odo.pose.th = wrapPi(markTh_ - turn / n);
          if (!inRun_) skew_ = clampf(skew_ + turn / n - mark_ * (was - gain_), -0.12f, 0.12f);  // what lining up on the edge got wrong
          setAhead(dist / n);
        }
        if ((saw_ & must) != must || (clear_ & must) != must) return retest();
        tested_ = true; testedAt_ = t_; closer_ = 0; w = 0;
        if (inRun_) { inRun_ = false; return beginBackoff(cfg.backoff, after_); }
        sq_ = homing_ ? 0 : 5;  // slipping wheels have moved it a little: line up again before landing
      }
    }
  }
  void fitEdge() {
    float n = 0, mx = 0, my = 0, xx = 0, xy = 0;
    for (int i = 0; i < kCliffs; ++i) if (crossed_ & (1 << i)) { ++n; mx += cross_[i].x; my += cross_[i].y; }
    mx /= n; my /= n;
    for (int i = 0; i < kCliffs; ++i) if (crossed_ & (1 << i)) { xx += squared(cross_[i].x - mx); xy += (cross_[i].x - mx) * (cross_[i].y - my); }
    const float tilt = atan2f(xy, xx) + skew_, ct = cosf(tilt), st = sinf(tilt);  // the edge runs along x, so this should be 0
    const float dx = odo.pose.x - mx, dy = odo.pose.y - my;
    const Pose was = odo.pose;
    odo.pose.th = wrapPi(odo.pose.th - tilt);
    odo.pose.y = -dx * st + dy * ct;
    if (dockEnabled && !homing_) {  // the container turns with the rest of the map, and it sits on x = 0
      const float px = pod_.x - was.x, py = pod_.y - was.y;
      odo.pose.x = -(px * ct + py * st);
      pod_ = {0, odo.pose.y - px * st + py * ct, 0};
    }
    doubt_[1] = 0.015f; seenAt_[1] = path_; stray_[1] = 0; seen_ |= 8;
    fixed_[1] = true; fixAt_[1] = odo.pose.x;
  }
  static float squared(float v) { return v * v; }
  // Where sensor i is on the table, in the estimated frame.
  Pose onTable(int i) const {
    const float c = cosf(odo.pose.th), s = sinf(odo.pose.th);
    return {odo.pose.x + kCliffPos[i].x * c - kCliffPos[i].y * s, odo.pose.y + kCliffPos[i].x * s + kCliffPos[i].y * c, 0};
  }

  void onEdge() {
    open_ &= (uint8_t)~ahead4();
    const bool front = trip_ & kFrontMask, rear = trip_ & kRearMask;
    const float moved = relocaliseEnabled ? relocalise() : 0;
    // An edge where one was expected, after really driving there, earns trust back.
    if (moved < 0.04f && path_ - edgePath_ > 0.25f && strikes_ > 0) --strikes_;
    edgePath_ = path_;
    if (moved > 0.12f && ++strikes_ > cfg.maxStrikes) return fail(Fault::LostEdge);
    // Front edge on a stroke is the expected end of it. Otherwise retry once corrected.
    if (overran_) { overran_ = false; return beginBackoff(cfg.backoff, false); }  // rolled up to an edge: back off, then make the same turn
    if (rear && !front) {  // reversed as far as the table goes: carry on from here
      rearHit_ = true;
      return advance_ ? next() : enter();
    }
    if (!front) {
      // Side sensor only: we are running almost parallel to that edge, so
      // reversing could swing a wheel over it. Turn on the spot and drive inward.
      if (++strikes_ > cfg.maxStrikes) return fail(Fault::LostEdge);
      moveInward();
      rotTrips_ = 1;
      return;
    }
    if (front && stroking() && moved <= 0.12f) map.giveUp(odo.pose, W_ + H_, cfg);
    // A hop that ends just short of an edge, or keeps meeting one, counts as arrived.
    const float left = (goalX_ - odo.pose.x) * cosf(lineTh_) + (goalY_ - odo.pose.y) * sinf(lineTh_);
    const bool arrived = stroking() || left < 0.06f || ++tries_ >= 2;
    if (due(cfg.recheck) && facesEdge()) { inRun_ = true; after_ = arrived; st_ = State::Square; sq_ = 8; segT_ = 0; return; }
    beginBackoff(cfg.backoff, arrived);
  }

  void beginBackoff(float d, bool advance) {
    const float room = rearRoom();
    if (d > room) d = room > 0 ? room : 0;
    backFrom_ = odo.pose; backDist_ = d; advance_ = advance; v_ = 0; rearHit_ = retrace_ = false; st_ = State::Backoff;
  }
  // How near an edge behind it the axle may get: the caster, plus how far off the
  // pose may be on that axis. With a sensor behind the caster a little is enough.
  float rearReach(int axis) const { return -Body::kCasterX + 0.011f + (kRearMask ? fminf(doubt(axis), 0.02f) : doubt(axis)); }
  float rearRoom() const {
    const float bx = -cosf(odo.pose.th), by = -sinf(odo.pose.th);
    const float kx = rearReach(0), ky = rearReach(1);
    float room = 1e9f;
    if (bx > 0.1f) room = fminf(room, (W_ - kx - odo.pose.x) / bx);
    if (bx < -0.1f) room = fminf(room, (odo.pose.x - kx) / -bx);
    if (by > 0.1f) room = fminf(room, (H_ - ky - odo.pose.y) / by);
    if (by < -0.1f) room = fminf(room, (odo.pose.y - ky) / -by);
    return room;
  }

  // A sensor that just lost the table is on the outline. Snap the coordinate of
  // the nearest table side so that it is. The side must lie the way that sensor
  // faces, and "nearest" is relative to how unsure we are along each axis.
  // Returns the size of the correction.
  float relocalise() {
    int s = -1, side = 0;
    float bestD = 1e9f, bestS = 1e9f, corr = 0;
    bool axisX = true;
    const float c = cosf(odo.pose.th), sn = sinf(odo.pose.th);
    for (int i = 0; i < kCliffs; ++i) {
      if (!(trip_ & (1 << i))) continue;
      const float px = odo.pose.x + kCliffPos[i].x * c - kCliffPos[i].y * sn;
      const float py = odo.pose.y + kCliffPos[i].x * sn + kCliffPos[i].y * c;
      const float e[4] = {W_ - px, -px, H_ - py, -py};
      const bool front = kFrontMask & (1 << i), rear = kRearMask & (1 << i), left = kCliffPos[i].y > 0;
      const float ox = front ? c : rear ? -c : left ? -sn : sn, oy = front ? sn : rear ? -sn : left ? c : -c;  // the way it faces
      const float toward[4] = {ox, -ox, oy, -oy};
      for (int k = 0; k < 4; ++k) {
        const float score = fabsf(e[k]) / (0.02f + doubt(k / 2));
        if (toward[k] > 0.35f && score < bestS) { bestS = score; bestD = fabsf(e[k]); corr = e[k]; axisX = k < 2; s = i; side = k == 1 ? 2 : k == 2 ? 1 : k; }
      }
    }
    if (s >= 0 && bestD <= 0.12f) {
      (axisX ? odo.pose.x : odo.pose.y) += corr;
      // Drift sideways over a known distance means the heading is off by their
      // ratio. Two hits on the same axis therefore also correct the heading,
      // which the gyro alone cannot do.
      const int a = axisX ? 0 : 1;
      const float other = axisX ? odo.pose.y : odo.pose.x, run = other - fixAt_[a];
      if (fixed_[a] && fabsf(run) > 0.40f) odo.pose.th = wrapPi(odo.pose.th + clampf(0.6f * (axisX ? -corr : corr) / run, -0.08f, 0.08f));
      if (!fixed_[a] || fabsf(run) > 0.40f) { fixed_[a] = true; fixAt_[a] = other; }
      doubt_[axisX ? 0 : 1] = 0.015f;
      seenAt_[axisX ? 0 : 1] = path_;
      stray_[axisX ? 0 : 1] = 0; seen_ |= (uint8_t)(1 << side);
    }
    return bestD;
  }

  State st_ = State::Idle, paused_ = State::Idle;  // paused_: where to go on after a call during the first moves
  Fault fault_ = Fault::None;
  float skew_ = 0;  // the front sensors are never mounted exactly in line: this much turned
  float gain_ = 1, spun_ = 0, mark_ = 0, markTh_ = 0;  // gyro scale, and what the self-test turn measures
  uint8_t saw_ = 0, clear_ = 0;
  uint8_t open_ = 0;  // sides where no edge was found: another table may stand there
  uint8_t seen_ = 0;  // sides where one was found in this run; both count like ahead4()
  float stray_[2] = {0, 0};  // how far it may be off its count of the way since the last edge on that axis (m)
  bool tested_ = false, inRun_ = false, after_ = false;  // after_: go on to the next waypoint when the test is done
  float closer_ = 0, face_ = -kPi / 2, testedAt_ = 0, near_ = 0;
  uint8_t reacted_ = 0;  // edge sensors that have reported an edge since squaring up began
  Waypoint wp_{}, pend_{}, saved_{}, route_[Planner::kMaxRoute];
  Planner grid_;
  static constexpr int kPast = 100;  // one second at 100 Hz
  struct Been { Pose pose; bool steady; };
  Been been_[kPast];
  int past_i_ = 0, past_n_ = 0;
  Pose shot_;
  uint8_t dry_[144];
  bool shotOk_ = false, eyes_ = false, aheadSeen_ = false;
  int boxed_ = 0;
  float facedAt_ = 0, shotAt_ = 0, lookAt_ = 0, since_ = 0;
  int qi_ = 0, qn_ = 0, looks_ = 0, views_ = 0;
  float edgePath_ = 0;
  bool fixed_[2] = {false, false};
  float fixAt_[2] = {0, 0};
  float bias_ = 0, zSum_ = 0, still_ = 0, dwell_ = 0;
  float doubt_[2] = {0.065f, 0.065f}, seenAt_[2] = {0, 0}, path_ = 0, sprayedAt_ = 0, spray_ = 0;
  int zN_ = 0;
  bool resume_ = false;
  Pose backFrom_;
  float W_ = 0, H_ = 0, pitch_ = 0, v_ = 0, t_ = 0, segT_ = 0, doneT_ = 0;
  float past_ = 0.03f, goalX_ = 0, goalY_ = 0, lineTh_ = 0, backDist_ = 0;
  int rows_ = 0, row_ = 0, phase_ = 0, touch_ = 0, stale_ = 0, best_ = 0, bumps_ = 0, strikes_ = 0;
  int rotTrips_ = 0, tries_ = 0;
  bool rolls_ = false, overran_ = false;  // the turn began straight after driving; an edge was met while rolling out
  float rollTh_ = 0;
  uint8_t trip_ = 0;
  Wheels cmd_{0, 0};
  float told_[2] = {0, 0}, did_[2] = {0, 0};  // see wheelSilent
  bool turning_[2] = {false, false};
  float wheelTurn_ = 0, gyroTurn_ = 0;     // see gyroSilent
  int sq_ = 0;
  uint8_t crossed_ = 0, before_ = 0, left_ = 0, back_ = 0;
  float out_[kCliffs], in_[kCliffs];  // angles at which a sensor left the table and came back
  Pose cross_[kCliffs];
  Pose pod_;                     // where the container is clamped
  bool homing_ = false, squared_ = false, stowed_ = false, low_ = false, released_ = false, first_launch_ = false;
  int home_ = 0, landings_ = 0, detours_ = 0;
  bool advance_ = false, rearHit_ = false, retrace_ = false;  // retrace_: back over its own track, so the sides are safe

};
}  // namespace atss
