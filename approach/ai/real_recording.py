"""Recordings of real hours, in the form of the teacher's: what the real controllers had each aircraft doing.

A recording of the teacher (approach.ai.pupil teach) is, for every ten seconds of a session, a row for each aircraft
(what a controller sees of it, and what it has been told) and the mark: what it should be doing after that step. This
builds the same from a real hour. The rows come from the real tracks; what each aircraft had been told, and the marks,
come from the instructions read from what its crew had selected and flown (approach.data.real_instructions):

- on its way to a stack from the handover, until something else is read;
- holding at a stack while the arrivals file has it holding;
- on a heading from the first heading instruction that it flew (a selected heading is taken as an instruction only
  if the track then came round to it, and not while holding);
- cleared for the approach from its last heading before it was on the localiser;
- its level from the selected altitude, its speed from where its airspeed settled.

What is rebuilt and not seen: the wind is the forecast's (as in the simulator), the heading is worked out from the
track and that wind, "on the localiser" and "on the glide path" are told from where the aircraft is, and the time an
instruction was given is known only to the gap between two readings (it is put in the middle of the gap). Sessions
with a go-around are left out (what a controller said to an aircraft going around is not read from these values).
For learning from only: nothing here is flown or scored.

    python -m approach.ai.real_recording --sessions 100 --seed 8101 --out real_a.npz
"""

from __future__ import annotations

import argparse
import bisect
import gzip
import json
import math
import random
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np

from approach import wake
from approach.ai import pupil as P
from approach.data.arrivals import arrivals_path
from approach.data.real_instructions import _turn, instructions
from approach.data.selected import selected_path

STEP_S = 10.0
ON_LOC_NM, ON_LOC_DEG, LOC_OUT_NM = 0.3, 12.0, 25.0
FLOWN_DEG, FLOWN_S = 15.0, 150.0


def _interp(ts: list[float], vs: list[float], t: float) -> float:
    i = bisect.bisect_right(ts, t)
    if i <= 0:
        return vs[0]
    if i >= len(ts):
        return vs[-1]
    w = (t - ts[i - 1]) / max(ts[i] - ts[i - 1], 1e-6)
    return vs[i - 1] + w * (vs[i] - vs[i - 1])


def _interp_deg(ts: list[float], vs: list[float], t: float) -> float:
    i = bisect.bisect_right(ts, t)
    if i <= 0:
        return vs[0]
    if i >= len(ts):
        return vs[-1]
    w = (t - ts[i - 1]) / max(ts[i] - ts[i - 1], 1e-6)
    return (vs[i - 1] + w * ((vs[i] - vs[i - 1] + 180.0) % 360.0 - 180.0)) % 360.0


class RealAircraft:
    """One real arrival through its approach: where it was at any time, and what it had been told by then."""

    def __init__(self, arrival: dict, rows: list[list], fix: str, runway: str, airport, geo: dict):
        self.cs, self.actype, self.wake = arrival["callsign"], arrival["type"], arrival.get("wake") or wake.category(arrival["type"])
        self.t0, self.t1 = arrival["handover"]["t"], arrival["landed_t"]
        tr = [p for p in arrival["track"] if isinstance(p[3], (int, float)) and p[4] is not None and p[5] is not None]
        self.ts = [p[0] for p in tr]
        xy = [airport.grid.to_xy(p[1], p[2]) for p in tr]
        frame = [airport.runway_frame(runway, x, y) for x, y in xy]
        self.lat, self.lon = [p[1] for p in tr], [p[2] for p in tr]
        self.along, self.lateral = [f[0] for f in frame], [f[1] for f in frame]
        self.alt, self.gs, self.trk = [float(p[3]) for p in tr], [float(p[4]) for p in tr], [float(p[5]) for p in tr]
        self.vs = [float(p[6] or 0.0) for p in tr]
        ias = [(r[0], float(r[3])) for r in rows if r[3] is not None]
        self.ias_t, self.ias = [x[0] for x in ias], [x[1] for x in ias]
        sel = [(r[0], round(r[1] / 100.0) * 100.0) for r in rows if r[1] is not None]
        self.sel_t, self.sel = [x[0] for x in sel], [x[1] for x in sel]
        course = airport.runways[runway].course_true
        # on the localiser: from the first moment it is on the line, pointing along it, and stays so
        on = [abs(self.lateral[i]) < ON_LOC_NM and _turn(self.trk[i], course) < ON_LOC_DEG and 0.5 < self.along[i] < LOC_OUT_NM
              for i in range(len(tr))]
        self.loc_t = next((self.ts[i] for i in range(len(on)) if all(on[i:i + 4]) and len(on[i:i + 4]) == 4), self.t1)
        self.hold = arrival.get("hold_t") or None
        self.hold_mode = 4 + P.FIXES.index(fix)
        # ---- what it had been told, as (time, which of mode / heading / level / speed, class) in order of time
        ev = instructions(arrival, rows)
        told: list[tuple[float, int, int]] = [(self.t0, 0, 2 + P.FIXES.index(fix))]
        if self.sel:
            told.append((self.t0, 2, P.alt_class(_interp(self.sel_t, self.sel, self.t0) if self.sel_t[0] <= self.t0 else self.sel[0])))
        if self.hold:
            told.append((self.hold[0], 0, self.hold_mode))
        flown = []
        for e in ev:
            t = e["t"] - e["since"] / 2.0
            if t < self.t0 - 30.0:
                continue
            t = max(t, self.t0)
            if e["kind"] == "level":
                told.append((t, 2, P.alt_class(e["value"])))
            elif e["kind"] == "speed":
                told.append((t, 3, P.spd_class(e["value"])))
            elif t < self.loc_t and not (self.hold and self.hold[0] <= t < self.hold[1] - 30.0):
                seg = [self.trk[i] for i in range(len(self.ts)) if e["t"] <= self.ts[i] <= e["t"] + FLOWN_S]
                if seg and min(_turn(x, airport.magnetic_to_true(e["exact"])) for x in seg) <= FLOWN_DEG:
                    flown.append((t, P.hdg_class(airport.magnetic_to_true(e["value"]), geo)))
        if self.hold and not any(self.hold[1] - 60.0 <= t for t, _ in flown):  # left the hold with no heading read
            flown.append((self.hold[1], P.hdg_class(_interp_deg(self.ts, self.trk, self.hold[1] + 30.0), geo)))
        for t, k in flown:
            told += [(t, 0, 1), (t, 1, k)]
        self.cleared_t = max((t for t, _ in flown if t < self.loc_t), default=self.loc_t - 60.0)
        told.append((max(self.cleared_t, self.t0), 0, 6))
        self.told = sorted(told, key=lambda x: x[0])
        self.target_hdg_true = [(t, P.hdg_value(k, geo)) for t, k in flown]

    def standing(self, t: float) -> list[int]:
        s = [0, 0, 0, 0]
        for when, j, k in self.told:
            if when > t:
                break
            if j == 0 and s[0] == 6:
                continue  # cleared for the approach: nothing read after that changes what it is doing
            s[j] = k
        return s

    def view(self, t: float, wind, airport, runway_obj, start: float, speeds: dict[int, float]) -> dict:
        lat, lon, alt = _interp(self.ts, self.lat, t), _interp(self.ts, self.lon, t), _interp(self.ts, self.alt, t)
        gs, trk = _interp(self.ts, self.gs, t), _interp_deg(self.ts, self.trk, t)
        we, wn = wind.uv(lat, lon, alt) if wind is not None else (0.0, 0.0)
        ae, an = gs * math.sin(math.radians(trk)) - we, gs * math.cos(math.radians(trk)) - wn  # through the air
        hdg, tas = math.degrees(math.atan2(ae, an)) % 360.0, math.hypot(ae, an)
        cas = _interp(self.ias_t, self.ias, t) if self.ias else tas / (1.0 + 0.0175 * alt / 1000.0)
        along, lateral = _interp(self.ts, self.along, t), _interp(self.ts, self.lateral, t)
        s = self.standing(t)
        loc = t >= self.loc_t
        on_heading = [h for when, h in self.target_hdg_true if when <= t]
        return {"along": along, "lateral": lateral, "alt_ft": alt, "vs_fpm": _interp(self.ts, self.vs, t), "cas_kt": cas,
                "gs_kt": gs, "hdg": hdg, "trk": trk, "wind_e_kt": we, "wind_n_kt": wn,
                "target_hdg": on_heading[-1] if s[0] == 1 and on_heading else hdg,
                "target_alt": (s[2] + 1) * 1000.0 if s[2] else alt, "target_spd": speeds.get(s[3], cas),
                "cleared": runway_obj.name if s[0] == 6 else None, "loc": loc,
                "gs": loc and alt >= runway_obj.glide_path_altitude_ft(max(along, 0.0)) - 100.0, "expedite": False,
                "holding": bool(self.hold and self.hold[0] <= t < self.hold[1]),
                "phase": "established" if loc else "vectoring", "released_t": self.t0 - start,
                "actype": self.actype, "wake": self.wake}

    def stage(self, t: float, course: float) -> int:
        """The teacher's word for where an aircraft is in its approach, as near as it can be told for a real one."""
        s = self.standing(t)
        if s[0] == 6:
            return P.STAGES.index("cleared")
        if s[0] == 1:
            return P.STAGES.index("downwind" if _turn(_interp_deg(self.ts, self.trk, t), course) > 135.0 else "base")
        return P.STAGES.index("inbound")


def _day(day: str) -> tuple[dict, dict]:
    d = date.fromisoformat(day)
    with gzip.open(arrivals_path("EGKK", d), "rt") as f:
        arrivals = json.load(f)
    with gzip.open(selected_path("EGKK", d), "rt") as f:
        rows = {(a["hex"], a["landed_t"]): a["rows"] for a in json.load(f)["arrivals"]}
    return arrivals, rows


def record_window(day: str, hour: int, offset_s: float, sid: int, wind=None, window_s: float = 3600.0) -> dict | None:
    """One real session (the arrivals handed over in the hour from ``offset_s`` into ``hour``), as steps to learn
    from; None where it has a go-around or no arrivals with readings."""
    from approach.data import real_sessions

    airport = P.airport()
    arrivals, rows = _day(day)
    start = datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp() + hour * 3600 + offset_s
    mine = real_sessions.window_arrivals(arrivals, start, start + window_s)
    if not mine or any(a.get("go_arounds") for a in mine):
        return None
    runway = real_sessions.runway_in_use(mine)
    geo, rwy = P.geometry(runway), airport.runways[runway]
    acs = []
    for a in mine:
        r = rows.get((a["hex"], a["landed_t"]), [])
        if a["runway"] != runway or len(r) < 8:
            return None  # an arrival for the other runway, or one that sent nothing: the picture would not be whole
        h = a["handover"]
        fix = min(airport.holds.values(), key=lambda hold: math.hypot(
            *(u - v for u, v in zip(airport.xy(hold.position), airport.grid.to_xy(h["lat"], h["lon"]))))).fix
        acs.append(RealAircraft(a, r, fix if fix in P.FIXES else P.FIXES[0], runway, airport, geo))
    speeds = {k: 150.0 + 10.0 * k for k in range(1, P.N_SPD)}
    out = {k: [] for k in ("x", "m", "y", "prev", "exp", "stage", "slot", "sid", "held")}
    t = start + STEP_S * math.ceil((min(a.t0 for a in acs) - start) / STEP_S)
    end = max(a.t1 for a in acs)
    while t < end:
        here = [a for a in acs if a.t0 <= t < a.t1 - STEP_S][:P.N_MAX]
        if here:
            k = {"x": np.zeros((P.N_MAX, P.N_FEATURES), dtype=np.float32), "m": np.zeros(P.N_MAX, dtype=bool),
                 "y": np.zeros((P.N_MAX, 4), dtype=np.int64), "prev": np.zeros((P.N_MAX, 4), dtype=np.int64),
                 "exp": np.zeros(P.N_MAX, dtype=np.float32), "stage": np.zeros(P.N_MAX, dtype=np.int64),
                 "slot": np.full(P.N_MAX, -1.0, dtype=np.float32), "sid": np.int64(sid),
                 "held": np.zeros((P.N_MAX, 4), dtype=bool)}
            for i, a in enumerate(here):
                first = t - a.t0 < STEP_S  # its first step: nothing told yet, as an aircraft just handed over
                s = [0, 0, 0, 0] if first else a.standing(t - 1e-3)
                v = a.view(t, wind, airport, rwy, start, speeds)
                if first:
                    v.update(target_hdg=v["hdg"], target_alt=v["alt_ft"], target_spd=v["cas_kt"], cleared=None)
                k["x"][i], k["m"][i], k["prev"][i] = P.features(v, t - start, geo, s), True, s
                k["y"][i] = a.standing(t + STEP_S - 1e-3)
                k["stage"][i] = a.stage(t + STEP_S - 1e-3, rwy.course_true)
                k["slot"][i] = P.slot_of(a.t1 - t)
            for name in out:
                out[name].append(k[name])
        t += STEP_S
    return {name: np.stack(v) for name, v in out.items()} if out["x"] else None


def record(sessions: list[dict], log=print) -> dict:
    """Real sessions as one recording (``sessions``: as approach.ai.pupil.sessions_of draws them)."""
    from approach.data.gfs import fetch_for_airport, parse_time

    parts, left_out = [], 0
    for n, s in enumerate(sessions):
        d, h = s["hour"]
        mid = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + s["offset_s"] + 1800
        try:
            wind = fetch_for_airport(parse_time(datetime.fromtimestamp(mid, tz=timezone.utc).strftime("%Y-%m-%dT%H")), P.airport())
        except Exception as e:  # noqa: BLE001 (no forecast for the hour: the session is left out)
            log(f"session {n}: no wind ({e!r})")
            wind = None
        z = None if wind is None else record_window(d, h, s["offset_s"], n, wind)
        if z is None:
            left_out += 1
            continue
        parts.append(z)
        if log and n % 20 == 0:
            log(f"session {n}: {d} {h:02d}h, {len(z['x'])} steps")
    out = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    if log:
        told = (out["y"] != out["prev"]) & out["m"][..., None]
        log(f"{len(parts)} sessions ({left_out} left out), {len(out['x'])} steps, {int(out['m'].sum())} aircraft-steps; "
            f"told: mode {int(told[..., 0].sum())}, heading {int(told[..., 1].sum())}, level {int(told[..., 2].sum())}, "
            f"speed {int(told[..., 3].sum())}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--sessions", type=int, default=100)
    ap.add_argument("--seed", type=int, default=8101)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--busy", type=int, default=3)
    ap.add_argument("--splits", default="train")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.seed == P.PRACTICE_SEED:
        raise SystemExit("the practice sessions are not learnt from: another seed")
    random.seed(args.seed)
    out = record(P.sessions_of(args.seed, args.sessions, args.first, args.busy, splits=args.splits))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(args.out, share=1.0, noise=1.0, **out)  # (noise 1: none of it is held out as the teacher's)


if __name__ == "__main__":
    main()
