"""duel_score.py: what each way's choice was really worth, a look (over 12 crews none of the ways drew), and how often it made one."""
import glob, json, numpy as np
R = "/tmp/claude-0/s/673045013810/scratchpad/r3/duel"; L = []
for f in sorted(glob.glob(R + "/*.jsonl")): L += [(f.split("/")[-1][:-6], json.loads(l)) for l in open(f)]
L = [(f, l) for f, l in L if all(v is not None for v in l["val"].values())]; print(len(L), "looks from", len({f for f, _ in L}), "hours")
def worth(l, k): return float(np.mean(l["val"][k])) - float(np.mean(l["val"]["None"])) if k != "None" else 0.0
W = {w: np.array([worth(l, l["pick"][w]) for _, l in L]) for w in ("usual", "confirm", "advice", "told")}
for w, v in W.items():
    made = np.array([l["pick"][w] != "None" for _, l in L]); d = v - W["usual"]; t = d.mean() / (d.std(ddof=1) / len(d) ** .5) if w != "usual" and d.std() else 0
    print(f"{w:8} made a change at {100 * made.mean():3.0f}% of looks, worth {v[made].mean() if made.any() else 0:+.2f} each, {v.mean():+.3f} a look; harmful (under -0.5) {100 * (v < -.5).mean():.0f}%; against usual {d.mean():+.3f} (t {t:+.1f})")
said = np.array([l["said"]["usual"] for _, l in L]); m = np.array([l["pick"]["usual"] != "None" for _, l in L])
print(f"what the usual way thought its changes worth: {said[m].mean():+.2f}; what they were: {W['usual'][m].mean():+.2f}")
