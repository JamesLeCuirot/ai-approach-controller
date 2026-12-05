"""How the real arrivals flew on the recorded hours that kept their real tracks: for each, the miles still to fly,
height and speed over the ground at points along the way, and where it joined the final approach."""
import json, math, sys
from pathlib import Path
from approach.airports import egkk
ap = egkk.load()
for hour in sys.argv[1:]:
    d = Path("runs/shadow") / hour
    s = json.loads((d / "real_session.json").read_text())
    rwy = s["meta"]["runway"]; r = ap.runways[rwy]
    course = math.radians(r.course_true)
    # threshold position in x, y (NM east, north of the airport reference)
    ref = ap.reference
    tx = (r.threshold.lon - ref.lon) * 60 * math.cos(math.radians(ref.lat)); ty = (r.threshold.lat - ref.lat) * 60
    tracks = {}
    for f in s["frames"]:
        for a in f["ac"]:
            tracks.setdefault(a["cs"], []).append((f["t"], a["x"], a["y"], a["alt"], a["gs"], a["vs"], a["phase"]))
    comp = {a["callsign"]: a for a in json.loads((d / "compare.json").read_text())["aircraft"] if a.get("real_minutes") is not None}
    print(f"\n{hour} {rwy}: {len(tracks)} real tracks; columns: to-go NM: height ft / speed over the ground kt")
    print(f"{'':9} {'from':>8} {'min':>5} {'track':>5} | " + " | ".join(f"{m:>2} NM to go" for m in (30, 25, 20, 15, 12, 10, 8, 6, 4)) + " | joined final at")
    for cs, tr in sorted(tracks.items(), key=lambda kv: kv[1][0][0]):
        if cs not in comp or len(tr) < 20:
            continue
        # along/lateral
        pts = []
        for t, x, y, alt, gs, vs, ph in tr:
            dx, dy = x - tx, y - ty
            along = -(dx * math.sin(course) + dy * math.cos(course))
            lat = dx * math.cos(course) - dy * math.sin(course)
            pts.append((t, x, y, alt, gs, along, lat))
        # cut at touchdown: the last point with along > 0.2 and alt below 1500
        end = max((i for i, p in enumerate(pts) if p[5] > 0.0), default=None)
        if end is None: continue
        pts = pts[:end + 1]
        togo = [0.0] * len(pts)
        for i in range(len(pts) - 2, -1, -1):
            togo[i] = togo[i + 1] + math.hypot(pts[i + 1][1] - pts[i][1], pts[i + 1][2] - pts[i][2])
        togo = [g + pts[-1][5] for g in togo]
        def at(m):
            i = min(range(len(pts)), key=lambda i: abs(togo[i] - m))
            return f"{pts[i][3]:5.0f}/{pts[i][4]:3.0f}" if abs(togo[i] - m) < 1.0 else "         "
        join = next((i for i in range(len(pts)) if all(abs(p[6]) < 0.4 for p in pts[i:i + 6]) and pts[i][5] < 25), None)
        x0, y0 = pts[0][1], pts[0][2]
        brg = math.degrees(math.atan2(x0, y0)) % 360
        j = f"{pts[join][5]:4.1f} NM, {pts[join][3]:5.0f} ft, {pts[join][4]:3.0f} kt" if join is not None else "?"
        print(f"{cs:9} {brg:4.0f}/{math.hypot(x0, y0):3.0f} {comp[cs]['real_minutes']:5.1f} {togo[0]:5.1f} | " + " | ".join(at(m) for m in (30, 25, 20, 15, 12, 10, 8, 6, 4)) + f" | {j}")
