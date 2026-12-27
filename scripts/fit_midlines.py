# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "scipy", "trimesh", "networkx"]
# ///
"""Check each fossil's midline plane against a fresh fit to its own symmetry:  uv run scripts/fit_midlines.py

scripts/build.py uses the planes below. The check fails if a fit has moved away from them.
"""
import logging
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.optimize import minimize
from scipy.spatial import cKDTree

log = logging.getLogger("fit_midlines")
ROOT = Path(__file__).resolve().parent.parent

# Midsagittal planes: (yaw deg, roll deg, offset mm), rounded from these fits.
PENGHU_PLANE = (-3.5, -5.5, 26.6)
HARBIN_PLANE = (0.01, 1.66, 1.13)
TOLERANCE = .25     # degrees and mm; judgement
TURN = {"penghu1_mandible.stl": (-1, -1, 1)}      # scans that face the wrong way


def load(name):
    """A scan from sources/, facing forwards and centred on its bounding box."""
    m = trimesh.load(ROOT / "sources" / name)
    m.apply_transform(np.diag([*TURN.get(name, (1, 1, 1)), 1.0]))
    m.apply_translation(-m.bounds.mean(0))
    return m


def plane_normal(yaw, roll):
    """Unit normal of a midsagittal plane, from angles in radians."""
    return np.array([np.cos(roll) * np.cos(yaw), np.cos(roll) * np.sin(yaw), np.sin(roll)])


def mirrored(points, q):
    """Points reflected in the plane q = (yaw rad, roll rad, offset mm)."""
    n = plane_normal(q[0], q[1])
    return points - 2 * np.outer(points @ n - q[2], n)


def best(cost, starts):
    """Lowest of several simplex searches, so that one bad start doesn't matter."""
    steps = np.array([[0, 0, 0], [.05, 0, 0], [0, .05, 0], [0, 0, 1.5]])
    fits = [minimize(cost, q, method="Nelder-Mead", options={"initial_simplex": q + steps}) for q in starts]
    r = min(fits, key=lambda r: r.fun)
    return (*np.degrees(r.x[:2]), r.x[2]), r.fun


def penghu():
    """Only the front of the chin crosses the midline, so fit that patch to its own mirror image."""
    m = load("penghu1_mandible.stl")
    v, n = m.vertices, m.vertex_normals
    x, y, z = v.T
    patch = v[(x > 9) & (x < 35) & (y < -40) & (n[:, 1] < -.35) & (z > -36) & (z < -16)][::4]
    front = y < -35
    tree, tv, tn = cKDTree(v[front]), v[front], n[front]

    def cost(q):
        r = mirrored(patch, q)
        d, i = tree.query(r)
        d = np.where(d > 3, 3, np.abs(((r - tv[i]) * tn[i]).sum(1)))      # distance to the surface, capped
        return np.sort(d)[:int(.8 * len(d))].mean()                       # ignore the worst fifth: damage
    return best(cost, [np.array([0, np.radians(roll), 22.0]) for roll in (-15, -10, -5, 0)])


def harbin():
    """The whole cranium against its mirror image, ignoring the least symmetrical 30%."""
    v = load("harbin_cranium.stl").vertices
    tree, sample = cKDTree(v), v[np.random.default_rng(0).choice(len(v), 6000, replace=False)]
    return best(lambda q: np.sort(tree.query(mirrored(sample, q))[0])[:4200].mean(),
                [np.array([yaw, 0, 1.0]) for yaw in (-.03, .03)])


def main():
    off = []
    for name, used, fit in (("PENGHU_PLANE", PENGHU_PLANE, penghu), ("HARBIN_PLANE", HARBIN_PLANE, harbin)):
        plane, misfit = fit()
        ok = np.abs(np.subtract(plane, used)).max() <= TOLERANCE
        log.info("%s %s = %s, fitted (%.2f, %.2f, %.2f), mean misfit %.3f mm",
                 "PASS" if ok else "FAIL", name, used, *plane, misfit)
        off += [] if ok else [name]
    if off:
        sys.exit(f"more than {TOLERANCE} degrees or mm from a fresh fit: {', '.join(off)}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    main()
