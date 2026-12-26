"""An hour kept: go-arounds low on the final (phase go), and approaches broken off further out (the clearance taken back): the way before each."""
import json, sys
K = [json.loads(l) for l in open(f"/tmp/claude-0/s/673045013810/scratchpad/r3/kept/{sys.argv[1]}.jsonl")]; P = [k for k in K if "pos" in k]; tr = {}
for f in P:
    for cs, p in f["pos"].items(): tr.setdefault(cs, []).append((f["t"], p))
E = []
for cs, T in tr.items():
    for (t, a), (u, b) in zip(T, T[1:]):
        if (b[5].startswith("go") and not a[5].startswith("go")) or (a[6] and not b[6] and b[9] >= a[9] + 1000): E.append((cs, u, "around" if b[5].startswith("go") else "broken off")); break
print(sys.argv[1], [(c, round(t / 60, 1), w) for c, t, w in E])
for cs, T, w in E:
    print(cs, w); last = -9999
    for k in K:
        d = k["t"] - T
        if not -float(sys.argv[2] if len(sys.argv) > 2 else 420) <= d <= 30: continue
        if "pos" in k and cs in k["pos"] and d - last >= (30 if d < -40 else 10):
            last = d; p = k["pos"][cs]; ah = [(q[0], c, q) for c, q in k["pos"].items() if c != cs and q[7] and q[0] < p[0]]; a = max(ah)[1:] if ah else None
            print(f"  {d:5.0f} s along {p[0]:5.1f} lat {p[1]:5.1f} {p[2]:5} ft (3 deg {round(p[0] * 318 + 200):5}) {p[3]} kt {p[5]} {str(p[6]):4} loc {p[7]!s:5} told {p[8]}/{p[9]}/{p[10]}", f"| ahead {a[0]} {p[0] - a[1][0]:.1f} NM, {a[1][3]} kt" if a else "")
        elif k.get("guide") == cs and k["now"] != k["told"]: print("        GUIDE", k["want"][:3], k["told"][:3], "->", k["now"][:3], round(d))
        elif k.get("look") == cs: print("        LOOK", k["kind"], k["answer"], "for", round(k["until"] - k["t"]), "at", round(d))
