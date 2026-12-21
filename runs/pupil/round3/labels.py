"""Was the lesson of rounds 1 and 2 right? A try's gain is against the network flying on as it likes; the lesson gave
that nought to the answer that STOOD. How often is what the network itself wanted at that look the answer that stood?"""
import glob, json, sys, collections, numpy as np, torch
sys.path.insert(0, "/home/user/aac-order")
from approach.ai import pupil as P
torch.set_num_threads(1)
SC = "/tmp/claude-0/s/673045013810/scratchpad"
m = P.load_model("/home/user/aac-order/runs/pupil/pupil_64_trial.pt"); m.eval()
files = sorted(f[:-12] for d in ("round2", "round1", "join/m4/change", "join/std/surprise") for f in glob.glob(f"{SC}/{d}/**/*.looks.jsonl", recursive=True))
files = files[::3]
c = collections.Counter(); worth_not = [0, 0]
for f in files:
    z = np.load(f + ".npz"); x, mk, prev = P.with_day(z["x"]), z["m"], z["prev"]
    looks = [json.loads(l) for l in open(f + ".looks.jsonl")]
    for l in looks:
        if not l["tried"]: continue
        s = l["step"]
        with torch.no_grad(): out, _, _ = m(torch.from_numpy(x[s:s+1]), torch.from_numpy(mk[s:s+1]))
        by = {}
        for r, k, a, h, g in l["tried"]:
            if r >= 0 and k in (1, 2, 3): by.setdefault((r, k), {}).setdefault(a, []).append(g)
        mode_own = out["mode"][0].argmax(-1).numpy()
        for (r, k), an in by.items():
            stood = int(prev[s, r, k]); lp = torch.log_softmax(out[P.HEADS[k][0]][0, r], -1); own = int(lp.argmax())
            best = max(max(g) for g in an.values()); name = P.HEADS[k][0]
            c[name, "groups"] += 1
            c[name, "no change was worth making"] += best < 1
            if best < 1: c[name, "...and the network wanted something else than what stood"] += own != stood
            if best < 1: c[name, "...or was about to change what it is doing"] += (own != stood) or (mode_own[r] not in (0, prev[s, r, 0]))
            c[name, "stood is 0 (nothing told)"] += stood == 0
print(len(files), "flights")
for k in ("hdg", "alt", "spd"):
    g = c[k, "groups"]; n = c[k, "no change was worth making"]
    print(k, "groups", g, "| none worth making", n, f"| of those the network wanted something else than what stood: {100*c[k,'...and the network wanted something else than what stood']/max(n,1):.0f}%, or was about to change what it does: {100*c[k,'...or was about to change what it is doing']/max(n,1):.0f}%", "| nothing told yet", c[k, "stood is 0 (nothing told)"])
