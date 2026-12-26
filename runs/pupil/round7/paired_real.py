"""The standard and the real controllers on the same new hours: losses and close calls with departures and other traffic."""
import glob, json, math, os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3"); os.environ["ROOT"] = "/home/user/aac-close-fly"
from common import *
sys.path.insert(0, ROOT)
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor
from approach.airports import egkk
from approach.data.other_traffic import real_losses_with_traffic
S = dev_sessions(600, 1); K = ("losses_with_departures", "losses_with_others", "close_traffic", "close_traffic_120", "close_traffic_133", "close_traffic_150")
def one(k):
    d, h = S[k]["hour"]; t = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + S[k]["offset_s"]; return k, real_losses_with_traffic(d, egkk.load(), t, t + 3600)
if __name__ == "__main__":
    D = {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob(f"{R}/gated/new_std/plain/*.json")}
    with ProcessPoolExecutor(2) as ex: Q = dict(ex.map(one, sorted(D)))
    print(len(D), "hours; arrivals: ours", sum(int(r["arrivals"]) for r in D.values()), "real", sum(q["arrivals"] for q in Q.values()))
    for k in K:
        d = [float(D[h].get(k) or 0) - Q[h][k] for h in D]; m = sum(d) / len(d); s = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1)); print(f"{k:24} ours {int(sum(float(r.get(k) or 0) for r in D.values())):4} real {sum(q[k] for q in Q.values()):4}  t {m / (s / math.sqrt(len(d))) if s else 0:.1f}")
