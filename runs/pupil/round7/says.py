"""What the guide changed in a flight with its record: how many of the climbs told near the approach were its own, and what it told the aircraft that went around."""
import json, math, re, sys
D = "/tmp/claude-0/s/673045013810/scratchpad/r6/live_new/says_" + sys.argv[1]; r = json.load(open(D + ".json")); s = json.load(open(D + ".session.json")); G = r["guide_says"]
F = {}
for x in s["frames"]:
    for a in x["ac"]: F.setdefault(a["cs"], []).append((x["t"], a))
ft = lambda k: (k + 1) * 1000 if k else None  # (alt_class: class 1 is 2,000 ft)
at = lambda c, t: min(F[c], key=lambda p: abs(p[0] - t))[1]
own = lambda c, t: next((g for g in reversed(G) if g["aircraft"] == c and abs(g["t"] - t) <= 10 and g["made"][2] != g["wanted"][2]), None)
C = [e for e in s["events"] if e["kind"] == "instruction" and re.search(r", climb (altitude|flight level)", e["text"])]
near = [e for e in C if math.hypot(at(e["cs"], e["t"])["x"], at(e["cs"], e["t"])["y"]) < 18 and at(e["cs"], e["t"])["phase"] != "holding"]
print(sys.argv[1], "answers changed", len(G), "| climbs told", len(C), "of them the guide's", sum(bool(own(e["cs"], e["t"])) for e in C), "| near the approach", len(near), "the guide's", sum(bool(own(e["cs"], e["t"])) for e in near))
for e in near: g = own(e["cs"], e["t"]); a = at(e["cs"], e["t"]); print("  ", int(e["t"]), e["cs"], round(math.hypot(a["x"], a["y"]), 1), "NM,", a["alt"], "ft:", e["text"].split(", ", 1)[1], "| GUIDE: wanted" if g else "| not the guide", (ft(g["wanted"][2]), "made", ft(g["made"][2])) if g else "")
for e in s["events"]:
    if e["kind"] == "go_around": print("  go-around", e["cs"], int(e["t"]), "| guide in the 10 min before:", [(g["t"] - int(e["t"]), "level", ft(g["wanted"][2]), "->", ft(g["made"][2]), "heading class", g["wanted"][1], "->", g["made"][1]) for g in G if g["aircraft"] == e["cs"] and 0 <= e["t"] - g["t"] <= 600][-10:])
