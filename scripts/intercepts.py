"""Stage 2's second gate: every intercept at 45 degrees or less. Measured from flights the network has flown (fly
--out: the .npz beside each .csv), with nothing flown again.

At every 10 s step a flight keeps each aircraft's row (approach.ai.pupil.features): where it is along and beside
the final approach, its track and the heading it has been told against the runway's course, and whether it is on
the localiser. The rows carry no call signs, so an aircraft is followed from one step to the next by where it is:
the row nearest to where it was (within MATCH_NM, and within MATCH_FT of its height: one aircraft can pass over
another). Where one is on the localiser at a step and was not at the step
before, it has intercepted, and two angles are taken at the step before: between the heading it was told to close
with (the controller's intercept angle, which the gate is about) and the runway's course; and between its track
and the course (what the wind made of it; 10 s before the capture, it can still be turning in). The autopilot
captures up to 70 degrees of track (approach.sim.world.MAX_CAPTURE_TRACK_DEG). An aircraft that goes around and
comes in again is counted again.

    python scripts/intercepts.py <flight.npz>... [--over 45] [--show]
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

ALONG, LATERAL, ALT, TRK_SIN, TRK_COS, TOLD_SIN, TOLD_COS, LOC = 0, 1, 2, 8, 9, 10, 11, 16  # (pupil.features)
MATCH_NM, MATCH_FT = 1.0, 600.0  # an aircraft moves well under a mile, and under 600 ft, in 10 s


def intercepts(path: Path) -> list[dict]:
    """Each intercept in a flight: the session, the time, how far out, and the angles in degrees of the heading
    told (angle) and of the track."""
    d = np.load(path, allow_pickle=True)
    x, m, t, sid = d["x"], d["m"], d["t"], d["sid"]
    out = []
    for k in range(1, len(x)):
        if sid[k] != sid[k - 1]:
            continue  # another session begins
        before = [(x[k - 1, i, ALONG] * 40.0, x[k - 1, i, LATERAL] * 40.0, x[k - 1, i, ALT] * 15000.0, i)
                  for i in np.flatnonzero(m[k - 1])]
        for j in np.flatnonzero(m[k]):
            if x[k, j, LOC] < 0.5 or not before:
                continue
            a, b, h = x[k, j, ALONG] * 40.0, x[k, j, LATERAL] * 40.0, x[k, j, ALT] * 15000.0
            near = [(math.hypot(a - pa, b - pb), i) for pa, pb, ph, i in before if abs(h - ph) <= MATCH_FT]
            if not near:
                continue
            dist, i = min(near)
            if dist > MATCH_NM or x[k - 1, i, LOC] > 0.5:
                continue
            told = abs(math.degrees(math.atan2(x[k - 1, i, TOLD_SIN], x[k - 1, i, TOLD_COS])))
            track = abs(math.degrees(math.atan2(x[k - 1, i, TRK_SIN], x[k - 1, i, TRK_COS])))
            out.append({"flight": path.stem, "session": int(sid[k]), "t": float(t[k]), "along_nm": round(float(a), 1),
                        "angle": round(told, 1), "track": round(track, 1)})
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("flights", type=Path, nargs="+")
    ap.add_argument("--over", type=float, default=45.0, help="the gate (degrees)")
    ap.add_argument("--show", action="store_true", help="list each intercept over the gate")
    args = ap.parse_args()
    every = [c for f in args.flights for c in intercepts(f)]
    if not every:
        print("no intercepts found")
        return
    over = [c for c in every if c["angle"] > args.over]
    print(f"{len(every)} intercepts in {len(args.flights)} flights")
    for key, what in (("angle", "heading told"), ("track", "track")):
        angles = np.array([c[key] for c in every])
        n_over = int((angles > args.over).sum())
        print(f"  {what}: median {np.median(angles):.0f} deg, 95th percentile {np.percentile(angles, 95):.0f}, "
              f"steepest {angles.max():.0f}; over {args.over:.0f} deg: {n_over} ({100 * n_over / len(every):.1f}%); "
              + ", ".join(f"{lo}-{hi}: {int(((angles >= lo) & (angles < hi)).sum())}"
                          for lo, hi in ((0, 20), (20, 30), (30, 40), (40, 46), (46, 60), (60, 181))))
    if args.show:
        for c in over:
            print("  ", c)


if __name__ == "__main__":
    main()
