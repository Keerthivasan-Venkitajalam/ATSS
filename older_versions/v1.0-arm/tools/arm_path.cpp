// Writes every pose the arm passes through to hardware/robot/arm_path.csv, so that
// check_fit.py can test the drawing against the motion the firmware really makes.
//   g++ -std=c++17 -Icore/src tools/arm_path.cpp -o arm_path && ./arm_path > hardware/robot/arm_path.csv
#include <cstdio>
#include "atss/arm.hpp"
using namespace atss;
int main() {
  using G = ArmGeometry;
  printf("# y %.1f shoulder %.1f %.1f link %.1f tool %.1f, mm\njob,step,shoulder,elbow,wrist,grip\n", G::kY * 1000, G::kShoulderX * 1000, G::kShoulderZ * 1000, G::kLink * 1000, G::kTool * 1000);
  for (int j = 1; j <= 2; ++j) {
    Arm a;
    if (j == 1) a.pick(); else a.drop();
    for (int k = 0; !a.step(0.01f) && k < 3000; ++k)
      if (k % 10 == 0) printf("%s,%d,%.1f,%.1f,%.1f,%.2f\n", j == 1 ? "pick" : "drop", k / 10, a.now.shoulder, a.now.elbow, a.now.wrist, a.now.grip);
  }
}
