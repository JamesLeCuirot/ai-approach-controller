"""A saved flight: each loss of separation's first step, and the two aircraft followed back two or three minutes.
PYTHONPATH=<worktree> python trace_loss.py <flight.npz> [steps back]"""
import sys
import numpy as np
z = np.load(sys.argv[1], allow_pickle=True)
back = int(sys.argv[2]) if len(sys.argv) > 2 else 20
x, m, t, did = z["x"], z["m"], z["t"], z["did"]
def state(r):
    return "hold" if r[19] > 0.5 else "loc" if r[16] > 0.5 else "ga" if r[20] > 0.5 else "vect"
def follow(i0, pos):
    out = []; px, py = pos
    for i in range(i0, max(i0 - back, 0), -1):
        idx = np.nonzero(m[i])[0]
        d = [np.hypot(x[i, k, 0] * 40 - px, x[i, k, 1] * 40 - py) for k in idx]
        k = idx[int(np.argmin(d))]
        if min(d) > 2.5: break
        r = x[i, k]; px, py = r[0] * 40, r[1] * 40
        out.append((t[i] / 60, px, py, round(r[2] * 15000), round(r[12] * 15000), round(r[4] * 300), state(r), did[i, k].tolist()))
    return out[::-1]
last = -1e9
for i in range(len(t)):
    idx = np.nonzero(m[i])[0]
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            p, q = x[i, idx[a]], x[i, idx[b]]
            d = float(np.hypot((p[0] - q[0]) * 40, (p[1] - q[1]) * 40)); dz = abs(float(p[2] - q[2])) * 15000
            if d < 3.0 and dz < 950 and not (p[16] > 0.5 and q[16] > 0.5 and d >= 2.4) and t[i] - last > 120:
                last = t[i]
                print(f"=== {t[i] / 60:.1f} min: {d:.1f} NM, {dz:.0f} ft")
                for pos in ((p[0] * 40, p[1] * 40), (q[0] * 40, q[1] * 40)):
                    print("---")
                    for row in follow(i, pos)[::2]:
                        print("  %5.1f (%5.1f,%5.1f) %5d->%5d %3dkt %s %s" % row)
