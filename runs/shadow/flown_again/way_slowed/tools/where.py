"""Where the package is still slower than the real controllers on the live hours: by runway and by where each
aircraft was handed over (bearing from the airport). Usage: where.py <folder of package results> [way]"""
import json, math, sys
from pathlib import Path
from statistics import mean, median
from approach.live.shadow import handovers
from approach.airports import egkk

ap = egkk.load()
ref = ap.reference
ROOT = Path("runs/shadow")
folder = Path(sys.argv[1]); way = sys.argv[2] if len(sys.argv) > 2 else "three_options_safeguards"
rows = []
for d in sorted(p for p in ROOT.iterdir() if (p / "compare.json").is_file()):
    h = d.name
    f = folder / f"{h}_{way}.json"
    s = ROOT / "flown_again" / f"{h}_as_it_stands.json"
    if not f.is_file() or not s.is_file():
        continue
    pk, st = json.loads(f.read_text()), json.loads(s.read_text())
    c = json.loads((d / "compare.json").read_text())
    info = json.loads((d / "run.json").read_text())
    hand = {r["sim_callsign"]: r for r in handovers(d, ap, info["t0_epoch"])}
    made = {}
    for ch in pk.get("changes", []):
        made.setdefault(ch["aircraft"], []).append("time" if ch.get("for_time") else ch["kind"])
    for a in c["aircraft"]:
        cs = a["callsign"]
        if a.get("real_minutes") is None or cs not in pk["aircraft"] or cs not in st["aircraft"] or cs not in hand:
            continue
        r = hand[cs]
        dn = (r["lat"] - ref.lat) * 60.0
        de = (r["lon"] - ref.lon) * 60.0 * math.cos(math.radians(ref.lat))
        brg = math.degrees(math.atan2(de, dn)) % 360
        rows.append({"hour": h, "rwy": c["runway"], "cs": cs, "brg": brg, "dist": math.hypot(dn, de), "alt": r["alt"],
                     "real": a["real_minutes"], "held": a.get("real_held_min") or 0.0, "stands": st["aircraft"][cs],
                     "pk": pk["aircraft"][cs], "made": made.get(cs, [])})
def sector(b):
    return "N" if b >= 315 or b < 45 else "E" if b < 135 else "S" if b < 225 else "W"
print(f"{len(rows)} aircraft, {len({r['hour'] for r in rows})} hours; real {mean(r['real'] for r in rows):.2f}, as it stands {mean(r['stands'] for r in rows):.2f}, package {mean(r['pk'] for r in rows):.2f}")
print(f"{'':10} {'n':>3} {'real':>6} {'stands':>6} {'pkg':>6} {'pkg-real':>8} {'share of gap':>12} {'median d':>8} {'pkg>real+2':>10} {'real held':>9}")
gap = sum(r["pk"] - r["real"] for r in rows)
for rwy in ("08R", "26L"):
    for sec in "NESW":
        sel = [r for r in rows if r["rwy"] == rwy and sector(r["brg"]) == sec]
        if not sel: continue
        d = [r["pk"] - r["real"] for r in sel]
        print(f"{rwy} from {sec:2} {len(sel):>3} {mean(r['real'] for r in sel):6.2f} {mean(r['stands'] for r in sel):6.2f} {mean(r['pk'] for r in sel):6.2f} {mean(d):8.2f} {sum(d) / gap:12.0%} {median(d):8.2f} {sum(1 for x in d if x > 2):>10} {mean(r['held'] for r in sel):9.2f}")
print("\nby how much slower or quicker than the real flight (package):")
d = sorted(r["pk"] - r["real"] for r in rows)
for lo, hi in ((-99, -2), (-2, -1), (-1, 0), (0, 1), (1, 2), (2, 3), (3, 5), (5, 99)):
    sel = [x for x in d if lo <= x < hi]
    print(f"  {lo:>4} to {hi:<3}: {len(sel):>3} aircraft, sum {sum(sel):7.1f} min")
print("\nthe twenty slowest against the real flight:")
for r in sorted(rows, key=lambda r: r["real"] - r["pk"])[:20]:
    print(f"  {r['hour']} {r['rwy']} {r['cs']:8} from {r['brg']:3.0f} deg {r['dist']:3.0f} NM {r['alt']:>6} ft: real {r['real']:5.1f} (held {r['held']:.1f}) stands {r['stands']:5.1f} pkg {r['pk']:5.1f}  {','.join(r['made'])}")
with_change = [r for r in rows if r["made"]]
print(f"\naircraft with a change of the options: {len(with_change)}; their package - as it stands: {mean(r['pk'] - r['stands'] for r in with_change):+.2f}; the others: {mean(r['pk'] - r['stands'] for r in rows if not r['made']):+.2f}")
