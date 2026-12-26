"""An hour kept: each aircraft that went around, its way for the ten minutes before, what the guide and the look-ahead told it, and the one ahead of it on the final."""
import json, sys
K = [json.loads(l) for l in open(f"/tmp/claude-0/s/673045013810/scratchpad/r3/kept/{sys.argv[1]}.jsonl")]; P = [k for k in K if "pos" in k]; seen = {}
for i, f in enumerate(P):
    for cs, p in f["pos"].items():
        if p[5].startswith("go") and cs not in seen: seen[cs] = f["t"]
print(sys.argv[1], "go-arounds:", {c: round(t / 60, 1) for c, t in seen.items()})
for cs, T in seen.items():
    n = 0
    for k in K:
        if not T - float(sys.argv[2] if len(sys.argv) > 2 else 480) <= k["t"] <= T + 20: continue
        if "pos" in k and cs in k["pos"]:
            n += 1
            if n % 3 != 1 and k["t"] < T: continue
            p = k["pos"][cs]; ah = [(q[0], c, q) for c, q in k["pos"].items() if c != cs and q[7] and q[0] < p[0]]; a = max(ah)[1:] if ah else None
            gs = 3.0 and round(p[0] * 318 + 200)
            print(f"  {k['t'] - T:5} s along {p[0]:5.1f} lat {p[1]:5.1f} {p[2]:6} ft (3 deg {gs if p[0] > 0 else '-':>5}) {p[3]:4} kt {p[5]} {str(p[6]):4} loc {p[7]!s:5} told {p[8]:3}/{p[9]:5}/{p[10]:3}", f"| ahead {a[0]} {p[0] - a[1][0]:.1f} NM at {a[1][3]} kt" if a else "")
        elif k.get("guide") == cs: print("        GUIDE want", k["want"], "told", k["told"], "now", k["now"], "at", k["t"] - T)
        elif k.get("look") == cs: print("        LOOK kind", k["kind"], "answer", k["answer"], "until", k["until"] - T, "at", k["t"] - T)
