"""A session that can be advanced a second at a time.

run_session (approach.sim.session_runner) runs one straight through; the training world
(approach.ai.env) advances it ten seconds at a time and adds the AI's own instructions in
between. Both go through this class, so training and the benchmark run the same code.
"""

from __future__ import annotations

import math
import os

from approach import scoring
from approach.airports.model import Airport
from approach.controllers.safety import SafetyCheck
from approach.instructions import Instruction
from approach.scenarios import Scenario
from approach.session import SessionLog
from approach.sim.world import World

DECISION_INTERVAL_S = 5  # how often the controller is asked
FRAME_INTERVAL_S = 4  # how often a radar frame is logged
FLOW_FIXES = ("WILLO", "TIMBA")  # flow_cap: the stacks it looks at
FLOW_GAP_S = 60  # flow_cap: an arrival for a stack handed over this long ago is counted as bound for it
CLOSURE_GAP_S = 90  # closure_hold: after the runway reopens, those held back are handed over one this often
CLOSURE_LONGEST_S = 1800  # closure_hold: a closure longer than this is a change of runway, not held for


def frame(t: float, views) -> dict:
    return {
        "t": t,
        "ac": [
            {"cs": v.cs, "type": v.actype, "wake": v.wake, "x": round(v.x, 3), "y": round(v.y, 3),
             "alt": round(v.alt_ft), "cas": round(v.cas_kt), "gs": round(v.gs_kt), "hdg": round(v.hdg, 1),
             "vs": round(v.vs_fpm), "phase": v.phase}
            for v in views
        ],
    }


def _compass(x: float, y: float) -> str:
    brg = (math.degrees(math.atan2(x, y)) + 360) % 360
    return "N NE E SE S SW W NW".split()[int(((brg + 22.5) % 360) // 45)]


def _real_entry(a, wind) -> tuple[float, float]:
    """Heading and indicated airspeed that give a real arrival's ground track and speed in the wind."""
    from bluesky.tools.aero import ft, kts, vtas2cas

    trk = math.radians(a.track or 0.0)
    ge, gn = (a.gs_kt or 250.0) * math.sin(trk), (a.gs_kt or 250.0) * math.cos(trk)
    we, wn = wind.uv(a.lat, a.lon, a.level_ft) if wind is not None else (0.0, 0.0)
    ae, an = ge - we, gn - wn
    hdg = math.degrees(math.atan2(ae, an)) % 360
    tas = math.hypot(ae, an)
    cas = float(vtas2cas(tas * kts, a.level_ft * ft)) / kts
    return hdg, max(170.0, min(320.0, cas))


class LiveSession:
    def __init__(self, airport: Airport, scenario: Scenario, controller, log: SessionLog, seed: int = 1,
                 wind=None, use_safety: bool = True, frames: bool = True, pilots: str = "bluesky",
                 lookahead: str = "old", go_arounds: str = "published", descents: str = "by_height",
                 slowing: str = "drawn", speed_check: bool = False, level_margin_ft: float | None = None,
                 pressed: str = "drawn", stack_seen: bool | None = None):
        self.airport = airport
        self.scenario = scenario
        self.controller = controller
        self.log = log
        self.world = World(airport, scenario.runway, seed=seed, wind=wind, pilots=pilots, go_arounds=go_arounds,
                           descents=descents, slowing=slowing, pressed=pressed)
        self.safety = (SafetyCheck(airport, scenario.runway, lookahead, descents, speed_check, level_margin_ft,
                                   stack_seen) if use_safety else None)
        self.pending = sorted(scenario.arrivals, key=lambda a: a.release_s)
        self.released = 0
        # flow_cap (off; the environment variable APPROACH_FLOW_CAP, a number of aircraft): flow control, as area
        # control holds arrivals further back when a stack is full. An arrival due to be handed over for WILLO or
        # TIMBA while that many are holding there or bound for it (or another is already waiting for it) is held
        # back, and handed over when there is room, where and as it would have been; its minutes are counted from
        # when it was due (scoring: "due_t"), and one still waiting at the end counts its minutes to the end. With a
        # runway closed, every arrival still handed over at its time filled both stacks to FL150 and doubled their
        # levels (a fresh closed hour of 13 December 2026, flown again: 13 losses of separation, all in the stacks).
        self.flow_cap = int(os.environ.get("APPROACH_FLOW_CAP", "0") or 0)
        self.waiting: list = []
        self.flow_last: dict[str, float] = {}  # fix -> when an arrival for it was last handed over
        # flow_recent (with flow_cap; the environment variable APPROACH_FLOW_RECENT set to "count"): an arrival for a
        # stack handed over less than FLOW_GAP_S ago, and not yet holding there or bound for it, is counted towards
        # the cap, rather than holding back the next for FLOW_GAP_S whatever the count. As first built, flow control
        # also held back arrivals on fresh ordinary hours (16 December 2026), one or two an hour, where no stack was
        # anywhere near full, and the hours lost separation that the standard's did not.
        self.flow_count_recent = os.environ.get("APPROACH_FLOW_RECENT", "") == "count"
        # closure_hold (off; the environment variable APPROACH_CLOSURE_HOLD, a number of minutes, 0 or more): with
        # the runway closed, area control stops sending arrivals in. An arrival due to be handed over from when a
        # closure is told (or begins, if not told) until that many minutes before it reopens is held back, and those
        # held back are handed over after that, in turn, one every CLOSURE_GAP_S, where and as they would have been;
        # their minutes are counted from when they were due, as with flow control. A closure that is a change of
        # runway (with a cutoff, or longer than CLOSURE_LONGEST_S) is not held for: the other end is open. The user's
        # go of 16 December 2026, after the stacks overflowed on closed hours whatever the controllers' rules did.
        hold = os.environ.get("APPROACH_CLOSURE_HOLD", "")
        self.closure_hold = float(hold) * 60.0 if hold != "" else None
        self.closure_waiting: list = []
        self.closure_last = -1e9  # closure_hold: when one held back was last handed over
        self.flow_recent: dict[str, list] = {}  # flow_recent: fix -> [(time handed over, callsign)]
        self.t = 0
        self.frames = frames
        self.views = []
        log.add_event(0, "note", None, f"{controller.name} controller, runway {scenario.runway}")
        if wind is not None:
            surface = log.meta.get("weather", {}).get("levels", [{}])[0]
            log.add_event(0, "note", None, f"Real winds from {wind.source}, valid {wind.valid}"
                          + (f": surface {surface['dir']:03d}/{surface['kt']} kt" if surface else ""))

    @property
    def done(self) -> bool:
        if self.t > self.scenario.duration_s:
            return True
        return (self.released == len(self.pending) and not self.world.pilots and not getattr(self, "waiting", None)
                and not getattr(self, "closure_waiting", None)
                and self.t > (self.pending[-1].release_s if self.pending else 0) + 10)

    def _flow_full(self, fix: str) -> bool:
        """flow_cap: whether the stack at ``fix`` has no room for another arrival yet: as many holding there or
        bound for it as the cap, or one handed over for it less than FLOW_GAP_S ago (not yet told where to go).
        flow_recent: as many holding there, bound for it or handed over for it less than FLOW_GAP_S ago as the
        cap."""
        bound = {cs for cs, p in self.world.pilots.items()
                 if p.hold_fix == fix or getattr(p, "direct_fix", None) == fix}
        if getattr(self, "flow_count_recent", False):
            recent = {cs for t0, cs in self.flow_recent.get(fix, ())
                      if self.t - t0 < FLOW_GAP_S and cs in self.world.pilots and cs not in bound}
            return len(bound) + len(recent) >= self.flow_cap
        return len(bound) >= self.flow_cap or self.t - self.flow_last.get(fix, -1e9) < FLOW_GAP_S

    def _closure_until(self, t: float) -> float | None:
        """closure_hold: while arrivals are held back for a closure, when that stops (the closure's reopening less
        the hold's lead); None when none is."""
        lead = getattr(self, "closure_hold", None)
        if lead is None:
            return None
        for c in self.world.closed:
            if c.get("after") is not None or c["to_s"] - c["from_s"] > CLOSURE_LONGEST_S:
                continue
            start, end = min(c["from_s"], c.get("told_s", c["from_s"])), c["to_s"] - lead
            if start <= t < end:
                return end
        return None

    def _release(self) -> None:
        airport, world, log, t = self.airport, self.world, self.log, self.t
        if getattr(self, "closure_hold", None) is not None and self.closure_waiting and self._closure_until(t) is None \
                and t - self.closure_last >= CLOSURE_GAP_S:  # (closure_hold: the next held back, in turn)
            a = self.closure_waiting.pop(0)
            self.closure_last = t
            self._hand_over(a, due=a.release_s)
        cap = getattr(self, "flow_cap", 0)
        if cap:  # (flow_cap: those held back first, in turn, while there is room)
            for a in list(self.waiting):
                if not self._flow_full(a.fix):
                    self.waiting.remove(a)
                    self._hand_over(a, due=a.release_s)
        while self.released < len(self.pending) and self.pending[self.released].release_s <= t:
            a = self.pending[self.released]
            self.released += 1
            if getattr(self, "closure_hold", None) is not None and (
                    self._closure_until(t) is not None or self.closure_waiting):
                self.closure_waiting.append(a)
                log.add_event(t, "held_upstream", a.callsign, f"{a.callsign} ({a.actype}) held back: the runway is "
                              f"closed", actype=a.actype, fix=a.fix, due_t=round(a.release_s, 1))
                continue
            if cap and a.lat is not None and a.fix in airport.holds and a.fix in FLOW_FIXES and (
                    any(w.fix == a.fix for w in self.waiting) or self._flow_full(a.fix)):
                self.waiting.append(a)
                log.add_event(t, "held_upstream", a.callsign, f"{a.callsign} ({a.actype}) held back: no room at "
                              f"{a.fix}", actype=a.actype, fix=a.fix, due_t=round(a.release_s, 1))
                continue
            # (flow control: one held back before a change of runway is carried on with its time before the change
            # as a release time behind now; its minutes still count from when it was due)
            self._hand_over(a, due=a.release_s if cap and a.release_s < t - 1 else None)

    def _hand_over(self, a, due: float | None = None) -> None:
        """An arrival handed over (released) into the session; ``due``: when it was due, if it was held back."""
        airport, world, log, t = self.airport, self.world, self.log, self.t
        if getattr(self, "flow_cap", 0) and a.fix:
            self.flow_last[a.fix] = t
            if getattr(self, "flow_count_recent", False):
                self.flow_recent[a.fix] = [(t0, cs) for t0, cs in self.flow_recent.get(a.fix, ())
                                           if t - t0 < FLOW_GAP_S] + [(t, a.callsign)]
        extra = {"due_t": round(due, 1)} if due is not None else {}
        level = f"FL{a.level_ft // 100}" if a.level_ft > airport.transition_altitude_ft else f"{a.level_ft:,} ft"
        if a.lat is not None:
            hdg, cas = _real_entry(a, world.wind)
            world.spawn(a.callsign, a.actype, a.lat, a.lon, hdg, a.level_ft, cas, vs_fpm=a.vrate_fpm)
            x, y = airport.grid.to_xy(a.lat, a.lon)
            where = f"{(x * x + y * y) ** 0.5:.0f} NM {_compass(x, y)}"
            log.add_event(t, "takeover", a.callsign, f"{a.callsign} ({a.actype}) handed over {where}, {level}, "
                          f"{cas:.0f} kt", actype=a.actype, fix=a.fix, **extra)
            held = getattr(self, "carried_holds", {}).get(a.callsign)
            if held and a.callsign in world.pilots:  # (carried on holding: fly change_holds)
                p = world.pilots[a.callsign]
                p.hold_fix, p.hold_state, p.hold_t = held["fix"], held["state"], world.t - held["since_s"]
            kept = getattr(self, "carried", {}).get(a.callsign)
            if kept and a.callsign in world.pilots:  # (carried on as it was: fly change_carry)
                world.carry_on(world.pilots[a.callsign], kept)
        else:
            hold = airport.holds[a.fix]
            pos = hold.position
            world.spawn(a.callsign, a.actype, pos.lat, pos.lon, airport.magnetic_to_true(hold.inbound_course_mag),
                        a.level_ft, a.speed_kt)
            log.add_event(t, "takeover", a.callsign, f"{a.callsign} ({a.actype}) released at {a.fix}, {level}, "
                          f"{a.speed_kt} kt", actype=a.actype, fix=a.fix, **extra)

    def instruct(self, instr: Instruction, notify_controller: bool = True) -> tuple[bool, str]:
        """Check an instruction with the safety check and pass it to the pilot; log it either way."""
        by_cs = {v.cs: v for v in self.views}
        v = by_cs.get(instr.callsign)
        if v is None:
            return False, "no such aircraft"
        # Climb or descend, and which way to turn, from where the aircraft is now (as a pilot hears it), not from
        # its last clearance: stopped part way down, it is told to descend to the new level, not climb.
        phrase = instr.phrase(v.hdg, v.alt_ft, self.airport.magnetic_variation_east,
                              self.airport.transition_altitude_ft)
        if self.safety:
            self.safety.now = self.t  # (for cells that move)
            self.safety.others = (self.world.traffic_positions if (self.world.departures or self.world.others)
                                  else None)
        ok, reason = self.safety.review(instr, self.views) if self.safety else (True, "")
        if ok:
            self.world.instruct(instr)
            self.log.add_event(self.t, "instruction", instr.callsign, phrase, instr=instr.kind, value=instr.value)
            self.views = self.world.views()
        else:
            self.log.add_event(self.t, "blocked", instr.callsign, f"{phrase} (blocked: {reason})", instr=instr.kind,
                               reason=reason)
            if notify_controller:
                self.controller.on_event({"kind": "blocked", "instruction": instr, "reason": reason, "t": self.t})
        return ok, reason

    def tick(self) -> list[dict]:
        """One second: release arrivals, ask the controller (every 5 s), log a frame (every 4 s), move the world."""
        self._release()
        self.views = self.world.views()
        if self.safety and (getattr(self.safety, "stack_order", "") or getattr(self.safety, "stack_levels", "") == "left"):
            self.safety.see(self.views, self.t)  # (who is holding where, and since when; who is still of a stack)
        if self.t % DECISION_INTERVAL_S == 0:
            for instr in self.controller.decide(self.t, self.views):
                self.instruct(instr)
        if self.frames and self.t % FRAME_INTERVAL_S == 0:
            self.log.frames.append(frame(self.t, self.views))
        events = []
        for e in self.world.step(1.0):
            self.log.add_event(self.world.t, e.pop("kind"), e.pop("cs", None), e.pop("text", ""), **e)
            self.controller.on_event(self.log.events[-1])
            events.append(self.log.events[-1])
        self.t += 1
        return events

    def finish(self) -> SessionLog:
        self.log.frames.append(frame(self.t, self.world.views()))
        self.log.meta["duration"] = self.t
        self.log.scores = scoring.score(self.log, self.airport, self.scenario.runway)
        self.log.meta["scores_labels"] = scoring.LABELS
        return self.log
