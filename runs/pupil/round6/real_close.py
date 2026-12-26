"""The real controllers' losses and close calls with departures and other traffic, on the 229 recorded hours (16 days) the judging sessions are drawn from."""
import os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3"); os.environ["ROOT"] = "/home/user/aac-order"
from common import *
sys.path.insert(0, ROOT)
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor
from approach.airports import egkk
from approach.data.other_traffic import real_losses_with_traffic
H = sorted({s["hour"] for s in dev_sessions(600, 1)}); K = ("arrivals", "losses_with_departures", "losses_with_others", "close_traffic", "close_traffic_120", "close_traffic_133", "close_traffic_150")
def one(h):
    t = datetime.fromisoformat(h[0]).replace(hour=h[1], tzinfo=timezone.utc).timestamp(); return real_losses_with_traffic(h[0], egkk.load(), t, t + 3600)
if __name__ == "__main__":
    import inspect; print(inspect.signature(real_losses_with_traffic))
    with ProcessPoolExecutor(2) as ex: R = list(ex.map(one, H))
    print(len(R), "hours", {k: sum(r[k] for r in R) for k in K})
