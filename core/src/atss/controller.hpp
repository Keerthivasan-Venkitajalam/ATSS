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
enum class Fault : uint8_t { None, BadTable, LostEdge, StillOverEdge, TooManyBumps, Stuck, NoClip, NoDock, LowBattery, DeadSensor };

struct Inputs {
  float dLeft = 0, dRight = 0;  // wheel travel since last step, m
  float gyroZ = 0;              // rad/s, bias removed
  uint8_t cliff = 0;            // bit i set = sensor i sees no table
  uint8_t bumper = 0;           // bit 0 left, bit 1 right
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
  bool touchupEnabled = true, relocaliseEnabled = true, useSideCliffs = true, squareUp = Body::kRound;
  bool dockEnabled = Body::kDock;

  State state() const { return st_; }
  Fault fault() const { return fault_; }
  int edgeStops() const { return edges_; }
  int bumps() const { return bumps_; }
  int touchups() const { return touch_; }
  int looks() const { return looks_; }
  int landings() const { return landings_; }  // attempts used for the last landing

  // Robot is placed with its axle safeMargin from both edges of the origin
  // corner, facing along the table's width W. With a container it is put down
  // with the container just clear of the edge behind it.
  bool start(float W, float H) {
    W_ = W; H_ = H;
    const float need = 2 * cfg.safeMargin + 0.05f;
    if (!(W >= need && H >= need) || !map.reset(W, H)) return fail(Fault::BadTable), false;
    odo.pose = {cfg.safeMargin, cfg.safeMargin, 0};
    edges_ = bumps_ = touch_ = strikes_ = looks_ = 0;
    fixed_[0] = fixed_[1] = false;
    items.clear(); items.avoidWet = cfg.tool == Tool::Vacuum;
    past_n_ = 0; qn_ = qi_ = 0; shotOk_ = eyes_ = false; views_ = boxed_ = 0;
    bias_ = zSum_ = 0; zN_ = 0; resume_ = false;
    fault_ = Fault::None; reacted_ = 0; rolls_ = overran_ = false;
    doubt_[0] = doubt_[1] = 0.065f; seenAt_[0] = seenAt_[1] = path_ = edgePath_ = 0;
    v_ = 0; t_ = 0; doneT_ = 0; row_ = 0; phase_ = 0;
    const float span = H - 2 * cfg.safeMargin;
    rows_ = (int)ceilf(span / (cfg.rollerWidth * (1 - cfg.overlap)) - 1e-4f) + 1;
    pitch_ = rows_ > 1 ? span / (rows_ - 1) : 0;
    homing_ = stowed_ = low_ = false; landings_ = detours_ = 0;
    if (dockEnabled) { odo.pose.x = Body::kDockX - 0.008f; pod_ = {0, cfg.safeMargin, 0}; return launch(true), true; }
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
    items.clear();
    bias_ = 0; shotOk_ = false; touch_ = looks_ = boxed_ = 0; phase_ = 1;
    homing_ = false;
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
    if (st_ == State::Backoff && !rearHit_) return (useSideCliffs ? kSideMask : 0) | kRearMask;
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
    const float gyro = in.gyroZ - bias_;
    if (active() || in.dLeft != 0 || in.dRight != 0) odo.update(in.dLeft, in.dRight, gyro, dt, cfg.track, cfg.gyroAlpha);
    t_ += dt;
    path_ += fabsf(0.5f * (in.dLeft + in.dRight));
    Outputs out;
    if (active()) map.markRoller(odo.pose, cfg);
    if (st_ == State::Drive) map.addTravel(0.5f * (in.dLeft + in.dRight));
    if (active()) reacted_ |= in.cliff;
    safetyTrip(in.cliff);
    if (active() && (segT_ += dt) > 40.0f) fail(Fault::Stuck);
    past_n_ += past_n_ < kPast;
    past_i_ = (past_i_ + 1) % kPast;
    been_[past_i_] = {odo.pose, fabsf(gyro) < 0.4f};  // turning blurs the picture
    if (in.shot) {  // where was the robot when the shutter fired?
      const int k = (int)(in.shotAge / dt + 0.5f);
      shotOk_ = k >= 0 && k < past_n_ && been_[(past_i_ + kPast - k) % kPast].steady;
      if (shotOk_) { shot_ = been_[(past_i_ + kPast - k) % kPast].pose; shotAt_ = t_ - in.shotAge; }
      eyes_ = true;
    }
    if (in.view && shotOk_ && active()) perceive(in.view);
    if (st_ == State::Drive && in.bumper) onBump(in.bumper);
    if (st_ == State::Drive && blockedAhead()) think();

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
        if (along <= 0.004f) { if (stroking()) map.giveUp(odo.pose, wp_.len > 0 ? wp_.len + 0.05f : W_ + H_, cfg); next(); break; }
        float cap = sqrtf(2 * cfg.accel * along);
        if (stroking() && along < 0.11f + past_ && cap > cfg.vEdge) cap = cfg.vEdge;
        if (cap > cfg.vEdge && eyes_ && (!aheadSeen_ || maybeAhead())) cap = cfg.vEdge;  // let the camera look first
        if (cap > cfg.vMax) cap = cfg.vMax;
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
        if (dwell_ > 0.06f) { zSum_ += in.gyroZ; ++zN_; }
        if (dwell_ >= 0.20f) onEdge();
        break;
      case State::Backoff: {
        const float dx = odo.pose.x - backFrom_.x, dy = odo.pose.y - backFrom_.y;
        const float gone = sqrtf(dx * dx + dy * dy);
        if (gone >= backDist_) {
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
    out.roller = active() && st_ != State::Look && st_ != State::Think && st_ != State::Launch && st_ != State::Home;
    out.pump = cfg.tool == Tool::Wiper && st_ == State::Drive && phase_ == 0;  // spray on the first pass, dry after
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
  void fail(Fault f) { fault_ = f; st_ = State::Fault; v_ = 0; }
  bool stroking() const { return wp_.kind == Waypoint::Stroke; }
  float bearing() const { return atan2f(wp_.y - odo.pose.y, wp_.x - odo.pose.x); }
  bool atGoal() const { return hypotf(wp_.x - odo.pose.x, wp_.y - odo.pose.y) < 0.015f; }

  // Position uncertainty (m): placement and typing error at first, then growing
  // with travel until an edge is seen again. 12% allows for a robot put down
  // about 7 degrees off square.
  float doubt(int axis) const { return fminf(doubt_[axis] + 0.12f * (path_ - seenAt_[axis]), 0.16f); }

  bool rolling() const { return rolls_ && fabsf(wrapPi(odo.pose.th - rollTh_)) < 0.15f; }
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
      past_ = fminf(0.03f + 0.5f * doubt(fabsf(c) > 0.5f ? 0 : 1), 0.065f);
      const float reach = kCliffPos[0].x - past_;
      goalX_ = fabsf(c) > 0.5f ? (c > 0 ? W_ - reach : reach) : wp_.x;
      goalY_ = fabsf(s) > 0.5f ? (s > 0 ? H_ - reach : reach) : wp_.y;
    } else {
      goalX_ = wp_.x; goalY_ = wp_.y;
      lineTh_ = atGoal() ? wp_.th : bearing();
    }
  }
  void go(const Waypoint& w) { wp_ = w; tries_ = 0; enter(); }
  void think() { st_ = State::Think; dwell_ = 0; v_ = 0; segT_ = 0; qi_ = qn_ = 0; resume_ = false; }

  void next() {
    if (st_ == State::Fault) return;
    if (resume_) { resume_ = false; return go(saved_); }
    if (homing_) return qi_ < qn_ ? go(route_[qi_++]) : approach();
    if (low_ && dockEnabled) return finish();  // back while there is power left
    const float m = cfg.safeMargin;
    if (items.any() && phase_ == 0) phase_ = 1;  // straight rows no longer fit
    if (phase_ == 0) {  // boustrophedon rows
      while (row_ < 2 * rows_) {
        const int r = row_ / 2;
        const float y = m + r * pitch_, th = r % 2 == 0 ? 0 : kPi;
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
    const bool wipe = dirt || map.fraction() < cfg.coverageTarget;
    if (!items.any() && wipe && plan()) {
      ++touch_; qi_ = 0; qn_ = 2;
      route_[0] = {pend_.x, pend_.y, pend_.th, Waypoint::Hop, 0}; route_[1] = pend_;
      return next();
    }
    bool room = grid_.explore(odo.pose, items, W_, H_, cfg, rearReach(0), rearReach(1));
    if (!room && boxed_ < 4 && rearRoom() > 0.015f) { ++boxed_; return beginBackoff(0.05f, true); }  // back off to get room to turn
    if (!room && boxed_ < 8) { boxed_ += 4; room = grid_.explore(odo.pose, items, W_, H_, cfg, rearReach(0), rearReach(1), true); }
    else if (room) boxed_ = 0;
    if (room && items.any() && wipe && grid_.stroke(map, cfg)) { ++touch_; return follow(); }
    if (room && eyes_ && looks_ < cfg.maxLooks && grid_.look(map)) { ++looks_; return follow(); }
    finish();
  }
  void follow() {
    qi_ = 0; qn_ = grid_.length;
    for (int i = 0; i < qn_; ++i) route_[i] = grid_.route[i];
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
  // Drive forward. The jaw of the container meets the table edge, snaps shut and
  // lets go of the robot. That click says exactly how far from the edge we are.
  void launching(const Inputs& in, float dt, float& v, float& w) {
    if ((dwell_ += dt) < 1.0f) return;  // hands off
    if (low_ && !released_) return fail(Fault::LowBattery);
    if (!released_ && !in.docked) {
      released_ = true;
      odo.pose.x = Body::kDockX;
      doubt_[0] = 0.015f; seenAt_[0] = path_;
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
    if (++detours_ > 12) return fail(Fault::NoDock);
    if (!items.any()) { route_[0] = {kApproach, ay, odo.pose.th, Waypoint::Hop, 0}; qn_ = 1; return next(); }
    bool ok = grid_.explore(odo.pose, items, W_, H_, cfg, rearReach(0), rearReach(1)) && grid_.to(kApproach, ay);
    if (!ok && boxed_ < 4 && rearRoom() > 0.015f) { ++boxed_; return beginBackoff(0.05f, true); }
    if (!ok) ok = grid_.explore(odo.pose, items, W_, H_, cfg, rearReach(0), rearReach(1), true) && grid_.to(kApproach, ay);
    if (!ok) { homing_ = false; st_ = State::Done; v_ = 0; doneT_ = 0; return; }  // shut in by items: call someone from here
    if (grid_.length == 0) { route_[0] = {kApproach, ay, odo.pose.th, Waypoint::Hop, 0}; qn_ = 1; return next(); }
    follow();
  }
  void missed() {
    if (home_ == 2) {
      // Both kinds of miss say where we are. Either the sensor behind the caster is
      // on the edge, or we stand against the container with the wheels slipping.
      const bool edge = trip_ & kRearMask;
      odo.pose.x = edge ? -kCliffPos[5].x : Body::kDockX;
      doubt_[0] = 0.015f; seenAt_[0] = path_;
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
      map.look(dry_, shot_);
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
      if (!it.confirmed()) continue;
      const float dx = it.x - odo.pose.x, dy = it.y - odo.pose.y, u = dx * c + dy * s, w = fabsf(-dx * s + dy * c);
      const float room = Body::room(u, w, it.r);
      if (u > 0 && w < Body::kHalf + it.r + 0.002f && room < 0.03f + v_ * v_ / cfg.accel && room < along - 0.01f) return true;
    }
    return false;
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
    go({clampf(odo.pose.x, m, W_ - m), clampf(odo.pose.y, m, H_ - m), odo.pose.th, Waypoint::Hop, 0});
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
      const float B = alongX ? H_ : W_;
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
      if (u < m) break;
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
        if (odo.pose.y < backFrom_.y - 0.25f) next();  // no edge where there must be one: go on without
        break;
      case 2: {
        dwell_ += dt;
        if (dwell_ > 0.06f) { zSum_ += in.gyroZ; ++zN_; }
        if (dwell_ < 0.25f) break;
        bias_ = zSum_ / (zN_ > 0 ? zN_ : 1);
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
          if ((crossed_ & L) && (crossed_ & R)) { fitEdge(); sq_ = 5; }
          else if (lost) { if (!(reacted_ & R)) return fail(Fault::DeadSensor); sq_ = 5; }
          break;
        }
        advance_ = true; wp_ = {0, 0, 0, Waypoint::Hop, 0};
        beginBackoff(cfg.backoff, true);
      }
    }
  }
  void fitEdge() {
    float n = 0, mx = 0, my = 0, xx = 0, xy = 0;
    for (int i = 0; i < kCliffs; ++i) if (crossed_ & (1 << i)) { ++n; mx += cross_[i].x; my += cross_[i].y; }
    mx /= n; my /= n;
    for (int i = 0; i < kCliffs; ++i) if (crossed_ & (1 << i)) { xx += sq(cross_[i].x - mx); xy += (cross_[i].x - mx) * (cross_[i].y - my); }
    const float tilt = atan2f(xy, xx), ct = cosf(tilt), st = sinf(tilt);  // the edge runs along x, so this should be 0
    const float dx = odo.pose.x - mx, dy = odo.pose.y - my;
    const Pose was = odo.pose;
    odo.pose.th = wrapPi(odo.pose.th - tilt);
    odo.pose.y = -dx * st + dy * ct;
    if (dockEnabled && !homing_) {  // the container turns with the rest of the map, and it sits on x = 0
      const float px = pod_.x - was.x, py = pod_.y - was.y;
      odo.pose.x = -(px * ct + py * st);
      pod_ = {0, odo.pose.y - px * st + py * ct, 0};
    }
    doubt_[1] = 0.015f; seenAt_[1] = path_;
    fixed_[1] = true; fixAt_[1] = odo.pose.x;
  }
  static float sq(float v) { return v * v; }
  // Where sensor i is on the table, in the estimated frame.
  Pose onTable(int i) const {
    const float c = cosf(odo.pose.th), s = sinf(odo.pose.th);
    return {odo.pose.x + kCliffPos[i].x * c - kCliffPos[i].y * s, odo.pose.y + kCliffPos[i].x * s + kCliffPos[i].y * c, 0};
  }

  void onEdge() {
    ++edges_;
    bias_ = zSum_ / (zN_ > 0 ? zN_ : 1);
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
    beginBackoff(cfg.backoff, front && (stroking() || left < 0.06f || ++tries_ >= 2));
  }

  void beginBackoff(float d, bool advance) {
    const float room = rearRoom();
    if (d > room) d = room > 0 ? room : 0;
    backFrom_ = odo.pose; backDist_ = d; advance_ = advance; v_ = 0; rearHit_ = false; st_ = State::Backoff;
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
    int s = -1;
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
        if (toward[k] > 0.35f && score < bestS) { bestS = score; bestD = fabsf(e[k]); corr = e[k]; axisX = k < 2; s = i; }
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
    }
    return bestD;
  }

  State st_ = State::Idle;
  Fault fault_ = Fault::None;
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
  float facedAt_ = 0, shotAt_ = 0, lookAt_ = 0;
  int qi_ = 0, qn_ = 0, looks_ = 0, views_ = 0;
  float edgePath_ = 0;
  bool fixed_[2] = {false, false};
  float fixAt_[2] = {0, 0};
  float bias_ = 0, zSum_ = 0, dwell_ = 0;
  float doubt_[2] = {0.065f, 0.065f}, seenAt_[2] = {0, 0}, path_ = 0;
  int zN_ = 0;
  bool resume_ = false;
  Pose backFrom_;
  float W_ = 0, H_ = 0, pitch_ = 0, v_ = 0, t_ = 0, segT_ = 0, doneT_ = 0;
  float past_ = 0.03f, goalX_ = 0, goalY_ = 0, lineTh_ = 0, backDist_ = 0;
  int rows_ = 0, row_ = 0, phase_ = 0, touch_ = 0, edges_ = 0, bumps_ = 0, strikes_ = 0;
  int rotTrips_ = 0, tries_ = 0;
  bool rolls_ = false, overran_ = false;  // the turn began straight after driving; an edge was met while rolling out
  float rollTh_ = 0;
  uint8_t trip_ = 0;
  int sq_ = 0;
  uint8_t crossed_ = 0, before_ = 0;
  Pose cross_[kCliffs];
  Pose pod_;                     // where the container is clamped
  bool homing_ = false, squared_ = false, stowed_ = false, low_ = false, released_ = false, first_launch_ = false;
  int home_ = 0, landings_ = 0, detours_ = 0;
  bool advance_ = false, rearHit_ = false;
};
}  // namespace atss
