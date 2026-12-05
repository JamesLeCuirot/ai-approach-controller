"""Real arrivals on the recorded hours that kept their tracks: how fast each came down between 7,000 and 3,500 ft,
against how short of distance it was (its height above the airfield for each NM still to fly, at 7,000 ft)."""
import json, math, sys
from pathlib import Path
from statistics import median
from approach.airports import egkk
ap = egkk.load()
rows = []
for hour in sys.argv[1:]:
    d = Path("runs/shadow") / hour
    s = json.loads((d / "real_session.json").read_text())
    rwy = s["meta"]["runway"]; r = ap.runways[rwy]; course = math.radians(r.course_true); ref = ap.reference
    tx = (r.threshold.lon - ref.lon) * 60 * math.cos(math.radians(ref.lat)); ty = (r.threshold.lat - ref.lat) * 60
    tracks = {}
    for f in s["frames"]:
        for a in f["ac"]:
            tracks.setdefault(a["cs"], []).append((f["t"], a["x"], a["y"], a["alt"], a["gs"]))
    for cs, tr in tracks.items():
        pts = [(t, x, y, alt, gs, -((x - tx) * math.sin(course) + (y - ty) * math.cos(course))) for t, x, y, alt, gs in tr]
        end = max((i for i, p in enumerate(pts) if p[5] > 0.0), default=None)
        if end is None or pts[end][3] > 1500: continue
        pts = pts[:end + 1]
        togo = [0.0] * len(pts)
        for i in range(len(pts) - 2, -1, -1):
            togo[i] = togo[i + 1] + math.hypot(pts[i + 1][1] - pts[i][1], pts[i + 1][2] - pts[i][2])
        togo = [g + pts[-1][5] for g in togo]
        hi = next((i for i, p in enumerate(pts) if p[3] <= 7000), None)
        lo = next((i for i, p in enumerate(pts) if p[3] <= 3500), None)
        if hi is None or lo is None or hi == 0 or lo <= hi or pts[hi][3] < 6500: continue
        secs = pts[lo][0] - pts[hi][0]
        # level time inside the band (less than 200 ft/min over 20 s)
        rate = (pts[hi][3] - pts[lo][3]) / secs * 60
        rows.append({"hour": hour, "cs": cs, "ft_per_nm": (pts[hi][3] - r.elevation_ft) / togo[hi], "togo": togo[hi], "rate": rate,
                     "gs": sum(p[4] for p in pts[hi:lo + 1]) / (lo - hi + 1), "secs": secs})
rows.sort(key=lambda r: -r["ft_per_nm"])
print(f"{len(rows)} real arrivals; each from 7,000 ft down to 3,500 ft")
print(f"{'':10} {'ft per NM to go at 7,000':>24} {'NM to go':>8} {'ft/min':>7} {'kt over ground':>14}")
for r in rows:
    print(f"{r['cs']:10} {r['ft_per_nm']:24.0f} {r['togo']:8.1f} {r['rate']:7.0f} {r['gs']:14.0f}")
for lo, hi in ((0, 250), (250, 300), (300, 999)):
    sel = [r["rate"] for r in rows if lo <= r["ft_per_nm"] < hi]
    if sel: print(f"  {lo}-{hi} ft per NM at 7,000 ft: {len(sel)} flights, median {median(sel):.0f} ft/min, quickest {max(sel):.0f}, slowest {min(sel):.0f}")
