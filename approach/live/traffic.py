"""The live feed's Gatwick departures and other traffic, for shadow mode's simulator.

The recorder keeps every aircraft within 50 NM. Shadow mode hands the Gatwick arrivals to the AI; the rest is what the
AI's arrivals have to be kept clear of, as in the benchmark's stage 3 world. LiveTraffic follows the feed point by
point and sorts each aircraft as it is seen:

* an arrival: the spotter says so when it enters the handover region, or it comes down one of Gatwick's finals. Never
  replayed: the simulator flies its own copy of it, or it was somebody else's before the hour began;
* a Gatwick departure: seen on the ground there and then airborne, or first seen climbing away low. It is replayed from
  its take-off along its real climb-out for DEPARTURE_TRACK_S. It is not held for a gap between the AI's landings:
  it goes when it really went;
* the other traffic: everything else with an airline's call sign, where it really is, near the radar manoeuvring areas
  and below 15,000 ft (as approach.data.other_traffic keeps it for the recorded days);
* not known: already inside the region when the recording began. A Gatwick arrival part-way in cannot be told from
  other traffic there, so it is left out until it leaves the region.

Nobody knows where an aircraft will go next. Every track handed to the simulator is what has been seen of it and, from
its last point on, straight ahead at the speed and climb it has (approach.sim.world.projected). Every step brings what
has been seen since.
"""

from __future__ import annotations

import math

from approach.data.other_traffic import (AIRLINE_CS, DEPARTURE_RADIUS_NM, DEPARTURE_TRACK_S, FINAL_GHOST_FT,
                                         FINAL_GHOST_NM, NEAR_RMA_NM, OTHER_CEILING_FT)
from approach.live.spotter import ARRIVAL_P, Entries, Spotter
from approach.sim.world import PREDICT_HOLD_S, PREDICT_LOST_S, projected

AIRBORNE_FT = 200.0  # above the airfield: a departure is airborne (as approach.data.other_traffic has it)
CLIMBING_LOW_FT, CLIMBING_FPM = 2000.0, 300.0  # first seen so near Gatwick: a departure whose take-off was missed
AT_THE_START_S = 30.0  # first seen this soon after the recording began, inside the region: not known
AGAIN_S = 600.0  # not seen for this long: the next point is a new visit
KEEP_S = 120.0  # how much of the other traffic's track is kept: its speed is taken from the end of it


class LiveTraffic:
    def __init__(self, airport, t0: float, spotter: Spotter | None = None):
        from shapely.ops import unary_union

        self.airport, self.t0 = airport, t0
        self.entries, self.spotter = Entries(airport), spotter or Spotter()
        self.elev = max(r.elevation_ft for r in airport.runways.values())
        self.near = unary_union([airport.rma(r).polygon for r in airport.runways
                                 if airport.rma(r) is not None]).buffer(NEAR_RMA_NM)
        self.first_t: float | None = None
        self.seen: dict[str, dict] = {}  # hex -> {"kind", "cs", "track" [(t, x, y, alt)], "t", "takeoff_t"}
        self.whole: dict[str, list[dict]] = {"departures": [], "others": []}  # everything replayed, kept for compare

    def add(self, hexid: str, p: list) -> None:
        """A point of the feed (approach.live.feed.FIELDS), in the order they come."""
        t, alt = p[0], p[3]
        if p[1] is None or p[2] is None:
            return
        self.first_t = t if self.first_t is None else self.first_t
        a = self.seen.get(hexid)
        if a is None or t - a["t"] > AGAIN_S:
            a = self.seen[hexid] = {"kind": None, "cs": "", "track": [], "t": t, "takeoff_t": None}
            x0, y0 = self.entries.xy(p[1], p[2])
            if t - self.first_t <= AT_THE_START_S and alt not in (None, "ground") and alt <= OTHER_CEILING_FT \
                    and math.hypot(x0, y0) <= 40.0:
                a["kind"] = "not known"
        elif t <= a["t"]:
            return
        a["t"] = t
        a["cs"] = (p[7] or "").strip() or a["cs"]
        judged = self.entries.add(hexid, p)
        if alt is None:
            return
        ground = alt == "ground"
        x, y = self.airport.grid.to_xy(p[1], p[2])
        z = 0.0 if ground else float(alt)
        rx, ry = self.entries.xy(p[1], p[2])
        r = math.hypot(rx, ry)
        if ground and r <= DEPARTURE_RADIUS_NM:
            a.update(kind="at the airport", track=[], takeoff_t=None)
            return
        if a["kind"] == "at the airport":
            if z >= self.elev + AIRBORNE_FT:
                self._took_off(a, t)
        elif a["kind"] is None and r <= DEPARTURE_RADIUS_NM and z <= CLIMBING_LOW_FT and (p[6] or 0.0) > CLIMBING_FPM:
            self._took_off(a, t)
        elif a["kind"] == "not known" and (r > 40.0 or z > OTHER_CEILING_FT):
            a["kind"] = None  # it has left: the next time it enters it is judged as any other
        # An arrival stays one for as long as it is about: judged again as it crosses the region's edge a second time (it
        # climbs back over the ceiling, say), it would fly as other traffic beside the copy the AI already has of it.
        if judged and a["kind"] not in ("departure", "at the airport", "not known", "arrival"):
            a["kind"] = "arrival" if float(self.spotter.chance([judged[1]])[0]) >= ARRIVAL_P else "other"
            a["track"] = [] if a["kind"] == "arrival" else a["track"]
            a.pop("kept", None)
        if a["kind"] == "other" and z <= FINAL_GHOST_FT and any(
                0.0 < al < FINAL_GHOST_NM and abs(la) < 2.0
                for al, la in (self.airport.runway_frame(n, x, y) for n in self.airport.runways)):
            a.update(kind="arrival", track=[])  # the spotter missed it: it is on one of Gatwick's finals
        if a["kind"] in ("departure", "other", None):
            a["track"].append((t, x, y, z))
            if a["kind"] != "departure":
                while a["track"][0][0] < t - KEEP_S:
                    a["track"].pop(0)
        if a["kind"] in ("departure", "other"):
            if "kept" not in a:
                a["kept"] = {"cs": a["cs"] or hexid, "hex": hexid, "track": list(a["track"])}
                self.whole[a["kind"] + "s"].append(a["kept"])
            else:
                a["kept"]["track"].append((t, x, y, z))

    def _took_off(self, a: dict, t: float) -> None:
        a.update(kind="departure", takeoff_t=t, track=[])
        a.pop("kept", None)

    def now(self, t: float) -> tuple[list[dict], list[dict]]:
        """(the departures, the other traffic) at ``t`` (seconds since 1970), as the simulated world has them
        (World.departures, World.others), in the session's seconds from t0: what has been seen of each so far, and from
        there on projected."""
        from shapely import contains_xy

        departures, others = [], []
        for hexid, a in self.seen.items():
            if a["kind"] not in ("departure", "other") or not a["track"]:
                continue
            last = a["track"][-1]
            if t - last[0] > PREDICT_LOST_S:
                continue
            if a["kind"] == "departure":
                off = a["takeoff_t"]
                if t - off > DEPARTURE_TRACK_S:
                    continue
                track = projected([(p[0] - off, *p[1:]) for p in a["track"]], max(t, last[0]) - off,
                                  PREDICT_HOLD_S["departure"])
                gone = round(off - self.t0, 1)
                departures.append({"cs": a["cs"] or hexid, "ready_s": gone, "gone_s": gone,
                                   "track": [p for p in track if p[0] <= DEPARTURE_TRACK_S]})
            elif AIRLINE_CS.match(a["cs"]) and last[3] <= OTHER_CEILING_FT and contains_xy(self.near, last[1], last[2]):
                track = projected([(p[0] - self.t0, *p[1:]) for p in a["track"]], max(t, last[0]) - self.t0,
                                  PREDICT_HOLD_S["traffic"])
                others.append({"cs": a["cs"], "track": track})
        return departures, others

    def into(self, env, t: float) -> None:
        """Give the simulated world the traffic as it is known at ``t``, before the AI looks ahead or speaks."""
        env.departures_on = env.others_on = True
        env.session.world.departures, env.session.world.others = self.now(t)


class Rows:
    """A finished recording, read as it would have come live."""

    def __init__(self, path):
        import json

        self.rows = []
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    self.rows.append(json.loads(line))
                except ValueError:  # (a last line cut short)
                    continue
        self.k = 0

    def until(self, t: float) -> list[dict]:
        """The polls served since the last call and by ``t``."""
        k = self.k
        while self.k < len(self.rows) and self.rows[self.k]["now"] <= t:
            self.k += 1
        return self.rows[k:self.k]


def real_losses(traffic: LiveTraffic, arrivals: list[dict], airport) -> dict:
    """The real controllers' arrivals (approach.data.arrivals) against the same departures and other traffic, counted
    as the simulated world counts the AI's (approach.data.other_traffic.losses_with). An arrival the spotter missed is
    other traffic to the AI until it is on the final; it is not counted against itself here, nor against the rest."""
    from approach.data.other_traffic import losses_with

    own = {a["hex"] for a in arrivals}

    arr = {a["callsign"] or a["hex"]: [(p[0], *airport.grid.to_xy(p[1], p[2]),
                                        float(p[3]) if isinstance(p[3], (int, float)) else 0.0)
                                       for p in a["track"] if p[1] is not None and p[0] >= a["handover"]["t"]]
           for a in arrivals if a.get("landed_t")}
    deps = {o["cs"]: [p for p in o["track"] if p[0] - o["track"][0][0] <= DEPARTURE_TRACK_S]
            for o in traffic.whole["departures"]}
    others = {f"{o['cs']}/{k}": o["track"] for k, o in enumerate(traffic.whole["others"]) if AIRLINE_CS.match(o["cs"]) and o["hex"] not in own}
    return losses_with(arr, deps, others, airport, traffic.t0)
