"""Which real hours each stored flight flew, and whether today's network flew it: for every flight with looks."""
import csv, functools, glob, json, os, random, re, sys, collections, numpy as np, torch
from datetime import date, datetime, timezone
sys.path.insert(0, "/home/user/aac-order")
from approach.ai import pupil as P
from approach.airports import egkk
from approach.data.arrivals import load_day
from approach.data.real_sessions import window_arrivals
torch.set_num_threads(1); SC = "/tmp/claude-0/s/673045013810/scratchpad"
airport = egkk.load()
@functools.lru_cache(None)
def day(d): return load_day(date.fromisoformat(d), "EGKK")
@functools.lru_cache(None)
def count(d, h, off):
    s = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + off
    return len(window_arrivals(day(d), s, s + 3600))
@functools.lru_cache(None)
def draw(seed, n, busy, splits, hard):
    return P.sessions_of(seed, n, busy=busy, splits=splits, hard=hard)
seeds = set(json.load(open(SC + "/r3/seeds.json")))
flights = sorted(f[:-12] for f in glob.glob(SC + "/**/*.looks.jsonl", recursive=True))
by = collections.defaultdict(list)
for f in flights:
    if not (os.path.exists(f + ".csv") and os.path.exists(f + ".npz")): continue
    r = list(csv.DictReader(open(f + ".csv")))
    if len(r) != 1: continue
    stem = re.sub(r"_?\d+$", "", f); by[stem].append((f, int(r[0]["session"]), int(r[0]["arrivals"] or 0), r[0]["runway"]))
out, unknown = {}, []
for stem, fs in sorted(by.items()):
    best = None
    for seed in seeds:
        for busy, splits in ((3, "train"), (13, "train"), (13, "train,train2"), (20, "train"), (20, "train,train2"), (3, "train,train2")):
            ss = draw(seed, 110, busy, splits, None)
            probe = fs[:4] + fs[-2:]
            if all(count(*ss[k]["hour"], ss[k]["offset_s"]) == n for _, k, n, _ in probe if k < 110):
                ok = sum(count(*ss[k]["hour"], ss[k]["offset_s"]) == n for _, k, n, _ in fs if k < 110)
                if best is None or ok > best[0]: best = (ok, seed, busy, splits, ss)
    if best is None or best[0] < 0.9 * len(fs): unknown.append((stem.replace(SC + "/", ""), len(fs), best and best[:4])); continue
    for f, k, n, _ in fs: out[f] = {"seed": best[1], "busy": best[2], "splits": best[3], "session": k, "hour": list(best[4][k]["hour"]), "group": stem.replace(SC + "/", "")}
json.dump(out, open(SC + "/r3/catalog.json", "w"))
print(len(flights), "flights,", len(out), "placed;", len({tuple(v["hour"]) for v in out.values()}), "distinct real hours,", len({v["hour"][0] for v in out.values()}), "days")
print("not placed:", sum(n for _, n, _ in unknown), unknown[:40])
print(collections.Counter(v["seed"] for v in out.values()).most_common(40))
