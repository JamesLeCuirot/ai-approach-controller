"""fetch.py <days...>: for every aircraft saved as other traffic or a Gatwick departure on a day, its whole way within 70 NM of Gatwick below FL250 from ten
minutes before its saved track to its end, and the altitude and heading its crew had selected (adsb.lol, ODbL). One file a day in r3/wide/. A point about
every 10 s: [t, lat, lon, alt, selected altitude, selected heading], the selected values as last sent (None if never, or not for two minutes)."""
import sys, os, json, gzip, io, tarfile, time, math
from datetime import date
sys.path.insert(0, "/home/user/aac-order"); os.chdir("/home/user/aac-order")
from approach.data import adsblol
from approach.data.other_traffic import other_path
OUT = "/tmp/claude-0/s/673045013810/scratchpad/r3/wide"; LAT, LON = 51.148, -0.190; C = math.cos(math.radians(LAT))
def rows(tr, t0, t1):
    base = float(tr.get("timestamp", 0)); out = []; sel = (None, None, -1e9); last = -1e9
    for p in tr.get("trace", []):
        t = base + p[0]
        if len(p) > 8 and isinstance(p[8], dict) and (p[8].get("nav_altitude_mcp") is not None or p[8].get("nav_heading") is not None):
            sel = (p[8].get("nav_altitude_mcp"), p[8].get("nav_heading"), t)
        if not t0 <= t <= t1 or p[1] is None: continue
        a = 0 if p[3] == "ground" else p[3]
        if a is None or a > 25000 or math.hypot((p[1] - LAT) * 60, (p[2] - LON) * 60 * C) > 70: continue
        s = sel[:2] if t - sel[2] <= 120 else (None, None)
        if t - last >= 9.5 or (out and s[0] != out[-1][4]): out.append([round(t), round(p[1], 4), round(p[2], 4), a, *s]); last = t
    return out
for d in sys.argv[1:]:
    f = f"{OUT}/{d}.json.gz"
    if os.path.exists(f): continue
    for go in range(3):
        try:
            t = time.time(); want = {}
            for a in json.load(gzip.open(other_path("EGKK", date.fromisoformat(d))))["aircraft"]: want.setdefault(a["hex"], []).append(a)
            _, urls = adsblol.part_urls(date.fromisoformat(d)); found = []
            with tarfile.open(fileobj=io.BufferedReader(adsblol._Concat(urls), buffer_size=1 << 20), mode="r|") as tar:
                for m in tar:
                    h = m.name.rsplit("_", 1)[-1].split(".")[0]
                    if m.isfile() and "trace" in m.name and h in want:
                        raw = tar.extractfile(m).read(); tr = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
                        for a in want[h]: found.append({"hex": h, "callsign": a["callsign"], "kind": a["kind"], "takeoff_t": a.get("takeoff_t"), "runway": a.get("runway"), "from": a["track"][0][0], "rows": rows(tr, a["track"][0][0] - 600, a["track"][-1][0] + 60)})
                    tar.members = []
            with gzip.open(f + ".tmp", "wt") as o: json.dump({"day": d, "source": adsblol.CREDIT, "licence": "ODbL 1.0", "aircraft": found}, o, separators=(",", ":"))
            os.replace(f + ".tmp", f); n = sum(1 for a in found if any(r[4] is not None for r in a["rows"]))
            print(d, len(found), "aircraft", n, "with a selected altitude", f"{time.time() - t:.0f} s", os.path.getsize(f) // 1000, "kB", flush=True); break
        except Exception as e: print(d, "attempt", go + 1, repr(e)[:200], flush=True); time.sleep(20)
