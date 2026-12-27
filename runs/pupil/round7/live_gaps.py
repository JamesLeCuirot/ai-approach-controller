"""Every landing of the live flights: how far behind the next one on the final was, along it, and what it needed (wake); shadow mode's own count (gaps_inside_minimum) is not to be trusted. Worst first."""
import glob, json, math, os, sys
from approach import wake
from approach.airports import egkk
wake.use_scheme("RECAT-EU"); os.environ["APPROACH_WAKE_OFFICIAL"] = "1"  # (by the rules of the day, the types as EASA assigns them)
D = "/tmp/claude-0/s/673045013810/scratchpad/r6/live_new/"; A = egkk.load(); T = {}
for v in sys.argv[1:] or ("std", "room", "cap", "prop", "hvy"):
    for f in sorted(glob.glob(f"{D}{v}_2026-12-06T*_?.session.json")):
        if not os.path.exists(f.replace(".session", "")) or not os.path.getsize(f.replace(".session", "")): continue
        s = json.load(open(f)); rw = s["meta"].get("runway") or json.load(open(f.replace(".session", "")))["runway"]; h, k = os.path.basename(f)[len(v) + 12:].split(".")[0].split("_")
        F = [(x["t"], {a["cs"]: a for a in x["ac"]}) for x in s["frames"]]; land = {e["cs"]: e["t"] for e in s["events"] if e["kind"] == "landed"}; bad = []; n = 0
        for c, t in land.items():
            q = next(((u, X) for u, X in reversed(F) if u <= t), None)
            if q is None: continue
            on = sorted((A.runway_frame(rw, a["x"], a["y"])[0], b, a["type"]) for b, a in q[1].items() if b != c and a["phase"] == "established" and land.get(b, 1e9) > t and A.runway_frame(rw, a["x"], a["y"])[0] > 0)
            lead = next((X[c]["type"] for u, X in reversed(F) if c in X), None)
            if on and lead: n += 1; need = max(3.0, wake.separation_nm(lead, on[0][2])); g = on[0][0] - (t - q[0]) * 0.04; (need - g > 0.02) and bad.append((round(need - g, 2), f"{on[0][1]} ({on[0][2]}) {g:.1f} NM behind {c} ({lead}), needs {need:g}"))
        T.setdefault((h, v), []).append((k, n, sorted(bad, reverse=True)))
for (h, v), R in sorted(T.items()): print(h, v, len(R), "flights:", sum(len(b) for _, _, b in R), "pairs too close,", sum(x > 1 for _, _, b in R for x, _ in b), "by more than a mile", [(f"crews {k}", *b[0]) for k, _, b in R if b and b[0][0] > 0.3])
