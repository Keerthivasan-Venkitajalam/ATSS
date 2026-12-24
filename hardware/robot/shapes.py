# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: CERN-OHL-P-2.0
"""Small helpers for the CadQuery model. Millimetres, robot frame."""
import math
import cadquery as cq


def box(x0, x1, y0, y1, z0, z1): return cq.Workplane().box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def cyl(r, z0, z1, x=0, y=0): return cq.Workplane().circle(r).extrude(z1 - z0).translate((x, y, z0))
def ycyl(r, y0, y1, x=0, z=0): return cq.Workplane("XZ").circle(r).extrude(-(y1 - y0)).translate((x, y0, z))
def tube(ro, ri, z0, z1): return cq.Workplane().circle(ro).circle(ri).extrude(z1 - z0).translate((0, 0, z0))
def xz(pts, y0, y1): return cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0))


def gear(n, w, bore, m=1.0, slack=.12):
    """Involute spur gear, 20 degree pressure angle, axis along y from y = 0. slack: backlash per flank."""
    a = math.radians(20); rp = m * n / 2; rb = rp * math.cos(a); ra = rp + m; rf = rp - 1.25 * m; inv = lambda t: math.tan(t) - t
    half = math.pi / (2 * n) - slack / rp + inv(a); pts = []
    prof = [(r, half - inv(math.acos(min(1, rb / r)))) for r in [max(rb, rf) + (ra - max(rb, rf)) * k / 6 for k in range(7)]]
    for i in range(n):
        c = 2 * math.pi * i / n
        for r, q in [(rf, prof[0][1])] + prof: pts.append((r * math.cos(c - q), r * math.sin(c - q)))
        for r, q in prof[::-1] + [(rf, prof[0][1])]: pts.append((r * math.cos(c + q), r * math.sin(c + q)))
    s = cq.Workplane("XZ").polyline(pts).close().extrude(-w)
    return s.cut(ycyl(bore / 2, -1, w + 1)) if bore else s
