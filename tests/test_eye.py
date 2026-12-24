# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Checks the Raspberry Pi side on any PC: what a pinhole camera would photograph
goes through pi/engine.cpp, and the map must match the network run on the original
flat view. The projection here is written independently, with OpenCV.

    python tests/test_eye.py <path to the compiled engine>"""
import sys
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pi"))
import eye

LENS, NEAR, SIZE, HEIGHT, TILT = 0.100, 0.200, 0.400, 0.17, np.radians(40)
e = eye.Engine(Path(sys.argv[1]).resolve())
assert e.cells == 144, f"lens reaches {e.cells} of 144 cells"
# World: x ahead, y left, z up. Rows of R are the camera's right, down and forward axes.
f = np.array([np.cos(TILT), 0, -np.sin(TILT)]); right = np.array([0, -1.0, 0]); down = np.cross(f, right)
K = np.array([[eye.FOCAL, 0, eye.W / 2], [0, eye.FOCAL, eye.H / 2], [0, 0, 1]])
corners = np.array([[NEAR + SIZE, SIZE / 2, 0], [NEAR + SIZE, -SIZE / 2, 0], [NEAR, -SIZE / 2, 0], [NEAR, SIZE / 2, 0]])  # far left, far right, near right, near left
p = (K @ np.array([right, down, f]) @ (corners - [LENS, 0, HEIGHT]).T).T; p = p[:, :2] / p[:, 2:]
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [96, 0], [96, 96], [0, 96]]), np.float32(p))
half = np.array([[1, 0, .5], [0, 1, .5], [0, 0, 1.0]])  # OpenCV counts from pixel centres
M = np.linalg.inv(half) @ M @ half
size = 96 * 96 * 3 + 144 * 6 * 4; b = (ROOT / "ml/results/parity.bin").read_bytes(); same = total = 0
for i in range(len(b) // size):
    flat = np.frombuffer(b, np.uint8, 27648, i * size).reshape(96, 96, 3); want = np.frombuffer(b, "<i4", 864, i * size + 27648).reshape(144, 6).argmax(1)
    photo = cv2.warpPerspective(flat, M, (eye.W, eye.H), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
    got = np.array(list(e.see(photo)[3:147])) - 48; ok = got != 7; same += (got[ok] == want[ok]).sum(); total += ok.sum()
share, sure = same / total, total / (144 * (len(b) // size))
print(f"{len(b) // size} photographs: {share:.1%} of cells as on the flat view, {1 - sure:.1%} unsure; shot line {e.shot(312)}")
assert share > 0.95 and sure > 0.85 and e.shot(312).startswith(b"$C,0312*")
