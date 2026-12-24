# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""ATSS eye: Raspberry Pi Zero 2 W with a Camera Module 3 Wide.

Takes a picture, flattens it to a 40 cm square of table, maps it with the network
and sends 144 classes to the controller. Pictures stay on the Pi, and nothing is
stored unless you pass --save.

    python3 pi/eye.py                 # run
    python3 pi/eye.py --print         # maps to the screen, no serial port
    python3 pi/eye.py --save shots/   # also keep flattened pictures, for training"""
import argparse, ctypes, math, os, sys, time
from pathlib import Path
import numpy as np

W, H = 1152, 648                    # a quarter of the sensor, full field of view
FOCAL = 2.75e-3 / 1.4e-6 / 4        # lens and pixel size from the data sheet, in our pixels
OUT = 96


class Engine:
    """The same C++ network and serial format as the rest of ATSS."""

    def __init__(self, lib, stride=3 * W, height=0.17, tilt=40.0):
        self.lib = ctypes.CDLL(str(lib))
        self.lib.atss_aim.argtypes = [ctypes.c_int] * 3 + [ctypes.c_float] * 3
        self.cells = self.lib.atss_aim(W, H, stride, FOCAL, height, math.radians(tilt))
        self.flat = np.zeros((OUT, OUT, 3), np.uint8)
        self.line = ctypes.create_string_buffer(self.lib.atss_line_max())

    def see(self, rgb):
        rgb = np.ascontiguousarray(rgb)
        assert rgb.shape == (H, W, 3) and rgb.dtype == np.uint8, rgb.shape
        n = self.lib.atss_see(rgb.ctypes.data_as(ctypes.c_void_p), self.flat.ctypes.data_as(ctypes.c_void_p), self.line)
        return self.line.raw[:n]

    def shot(self, age_ms):
        b = ctypes.create_string_buffer(16)
        n = self.lib.atss_shot(b, 16, int(age_ms))
        return b.raw[:n]


def open_port(path):
    import termios, tty
    fd = os.open(path, os.O_WRONLY | os.O_NOCTTY)
    tty.setraw(fd)
    a = termios.tcgetattr(fd)
    a[4] = a[5] = termios.B115200
    termios.tcsetattr(fd, termios.TCSANOW, a)
    return fd


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default="/dev/serial0")
    ap.add_argument("--height", type=float, default=0.17, help="lens above the table, m")
    ap.add_argument("--tilt", type=float, default=40.0, help="degrees below horizontal")
    ap.add_argument("--save", type=Path, help="folder for flattened pictures")
    ap.add_argument("--print", action="store_true", dest="show")
    a = ap.parse_args()
    from libcamera import controls
    from picamera2 import Picamera2

    eye = Engine(Path(__file__).resolve().with_name("engine.so"), height=a.height, tilt=a.tilt)
    if eye.cells < 144:
        print(f"the lens reaches only {eye.cells} of 144 cells: check height and tilt", file=sys.stderr)
    cam = Picamera2()
    cam.configure(cam.create_video_configuration(
        main={"size": (W, H), "format": "BGR888"},       # picamera2's name for bytes in R, G, B order
        sensor={"output_size": (2304, 1296), "bit_depth": 10}, buffer_count=3,
        controls={"FrameDurationLimits": (100000, 100000), "AfMode": controls.AfModeEnum.Manual, "LensPosition": 3.0}))  # sharp at 1/3 m
    cam.start()
    port = None if a.show else open_port(a.port)
    if a.save:
        a.save.mkdir(parents=True, exist_ok=True)
    while True:
        req = cam.capture_request()
        try:
            rgb, meta = req.make_array("main"), req.get_metadata()
        finally:
            req.release()
        line = eye.see(rgb)
        # Both clocks count from boot, so this is the true age, camera and network delays included.
        age = (time.clock_gettime_ns(time.CLOCK_BOOTTIME) - meta["SensorTimestamp"]) / 1e6
        if a.show:
            cells = line[3:147].decode()
            print(f"\n{age:.0f} ms", *(cells[i:i + 12] for i in range(0, 144, 12)), sep="\n")
        else:
            os.write(port, eye.shot(age) + line)
        if a.save:
            (a.save / f"{time.time_ns()}.ppm").write_bytes(b"P6 96 96 255\n" + eye.flat.tobytes())


if __name__ == "__main__":
    main()
