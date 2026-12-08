"""Where the departure controller stops a departure, and which arrival is in its way: fly a session alone with
departures and the departure controller, logging each stop as it begins. PYTHONPATH=<worktree> python why_held.py <fly args>"""
import math
from approach.sim import world as W

orig = W.World._departure_control_tick
state = {}


def tick(self, views):
    before = {d["cs"]: d.get("stopped") for d in self.departures}
    orig(self, views)
    for d in self.departures:
        if d.get("stopped") and not before.get(d["cs"]):
            dt = self.t - d["gone_s"]
            x, y = self._dep_xy(d, dt)
            near = min(views.values(), key=lambda v: math.hypot(v.x - x, v.y - y), default=None)
            al, la = self.airport.runway_frame(self.runway.name, x, y)
            if near is not None:
                nal, nla = self.airport.runway_frame(self.runway.name, near.x, near.y)
                print(f"STOP t={self.t/60:5.1f} {self.runway.name} dep {d['cs']} {dt:4.0f}s after take-off at {d['alt']:5.0f} ft "
                      f"(along {al:5.1f} lat {la:5.1f}) | arrival {near.cs} at {near.alt_ft:5.0f} ft told {near.target_alt:5.0f} "
                      f"along {nal:5.1f} lat {nla:5.1f} {math.hypot(near.x - x, near.y - y):.1f} NM", flush=True)


W.World._departure_control_tick = tick
from approach.ai import pupil  # noqa: E402
pupil.main()
