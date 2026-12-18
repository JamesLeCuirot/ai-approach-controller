"""The safety check: a fixed, rule-based check between any controller and the aircraft.

It never learns. Before an instruction is passed on, it checks:

* altitude: not below the minimum altitude where the aircraft is and where it is
  heading over the next two minutes (2,000 ft inside the minimum-altitude area,
  3,000 ft outside it), unless it is established on the localiser;
* speed: between 160 kt (until 4 DME) and 250 kt;
* separation: looking ahead two minutes, the instruction must not bring any pair
  of aircraft within 3 NM and 1,000 ft sooner than would happen without it;
* the RMA (radar manoeuvring area) for the runway in use: once an aircraft is
  inside it, a heading must keep it inside for the next minute, or until it crosses
  the final approach track, and must not leave it worse off than its current
  heading. Outside it, an aircraft may only be turned towards it; otherwise it
  stays on its route, goes direct to a fix or holds;
* airspace: a heading must not take the aircraft more than 40 NM from the airport.

Every block is logged with its reason, and counted in the scores.

The separation look-ahead is either the original one (``lookahead="old"``, every result before stage 2): turns
at 2 degrees a second, climbs and descents at 1,500 ft/min, constant speed, no response delay. Or the model of how
aircraft respond (``lookahead="model"``, approach.response), flown by a typical pilot: its response delay, a bank
in proportion to the turn still to make, the measured descent rate and rates of speed change, and the ILS. In
the simulator it predicts where aircraft will be in 2 minutes about five times more closely
(scripts/response_check.py, scripts/lookahead_check.py).
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass

from approach.airports.model import Airport
from approach.geo import heading_difference
from approach.instructions import Instruction
from approach.sim import storms as storm_cells

LOOKAHEAD_S = 120
ALERT_S = 90  # avoiding_action: a loss of separation the look-ahead has within this long is acted on
AVOID_AGAIN_S = 30  # ... and an aircraft given avoiding action is given none again for this long
STEP_S = 5
H_SEP_NM = 3.0
V_SEP_FT = 1000.0
# With lookahead="model": two aircraft holding this close to each other are in the same stack. The hold takes each
# anywhere around the racetrack, so only height keeps them apart, and the check counts them as one above the other.
NO_DEEPER = 0.1  # no_deeper: a predicted loss brought closer by more than this share of the minima (100 ft, 0.3 NM)
SAME_STACK_NM = 10.0  # WILLO and TIMBA are 17 NM apart; a hold reaches up to about 8 NM from its fix
DEP_TOWER_FT = 1500.0  # stage 3: a departure below this above the airfield is still the tower's
# dep_band (off unless APPROACH_DEP_BAND is set to 1): a departure still climbing is taken to be anywhere between where
# it is (or DEP_STOP_FT, if it is lower: the departure controller lets one climb to the SIDs' first altitude) and
# where its climb takes it, since the departure controller stops one where it is once an arrival is in its way
# (World.departure_control). Traced on 100 storm hours (17 December 2026): each of the three losses of separation
# with a departure was an arrival sent down across a departure's climb-out that the look-ahead had climbing above
# it, and that was stopped, as the arrival came, at the level it was coming down through.
DEP_STOP_FT = 4000.0  # (World's SID_ALT_FT)
STACK_BELOW_FT = 300.0  # stack_order "bottom": another holding more than this below it is below it
AHEAD_NM = 2.0  # stack_order "ahead": one on its way more than this nearer the fix is ahead of it
STACK_VACATED_FT = 900.0  # stack_levels "left": a level is left behind once its aircraft is this far from it
SEEN_FPM = 200.0  # stack_seen: an aircraft changing height at this rate or more is taken to go on at the rate seen
TURN_RATE_DEG_S = 2.0
CLIMB_FT_S = 25.0
AREA_RADIUS_NM = 40.0
RMA_TOLERANCE_NM = 0.5  # how far a predicted path may stray over the RMA's edge
RMA_LOOKAHEAD_S = 60  # a heading must keep the aircraft inside for the next minute: the controller turns it again
# intercept_max_deg (stage 2's gate, every intercept at 45 degrees or less; off unless APPROACH_INTERCEPT_MAX_DEG is
# set): an aircraft cleared for the approach is not given a heading that closes with the final approach more steeply
# than that and reaches it within LOOKAHEAD_S; nor is one cleared while it flies such a heading and would reach the
# line within INTERCEPT_CLEAR_S (a clearance given further out, on a base leg, leaves time to turn it in)
INTERCEPT_CLEAR_S = 60.0
# departure_side_floor_ft (stage 3, off unless APPROACH_DEPARTURE_SIDE_FLOOR_FT is set): no arrival is told to come
# down below this over the departure side of the runway in use (DEPARTURE_SIDE_NM beyond its end, within
# DEPARTURE_SIDE_HALF_NM of its line), where the departures climb: on 26L, 95% of 617 real arrivals that cross there
# are at 8,000 ft or above (on 3 days in 10 since 28 December 2023; on 08R hardly any cross there at all). Not one
# on the localiser or going around, and never a level above where it is.
DEPARTURE_SIDE_NM, DEPARTURE_SIDE_HALF_NM = (4.0, 20.0), 4.0


@dataclass
class Track:
    cs: str
    x: float
    y: float
    hdg: float
    gs_kt: float
    alt: float
    target_hdg: float
    target_alt: float
    on_glide_path: bool
    on_localiser: bool = False
    tas_kt: float = 0.0
    wind_e_kt: float = 0.0  # wind at the aircraft (towards east, towards north)
    wind_n_kt: float = 0.0
    holding: bool = False  # flying a hold: stays near its fix
    fix: str | None = None  # the fix it is holding at, has been told to hold at, or is going direct to
    left: str | None = None  # the fix whose hold it was taken out of in the last two minutes (stack_seen)
    cleared: bool = False  # cleared for the approach (avoiding_action: it will take the glide path whatever its level)


class SafetyCheck:
    def __init__(self, airport: Airport, runway: str, lookahead: str = "old", descents: str = "by_height",
                 speed_check: bool = False, level_margin_ft: float | None = None,
                 stack_seen: bool | None = None):
        """``level_margin_ft`` (0: off; with the model's look-ahead; None: from the environment variable
        APPROACH_LEVEL_MARGIN_FT): a level (or an expedite) is also blocked where it would leave the aircraft less
        than the vertical minimum plus this margin from another that is still changing height, within the lateral
        minimum of it (or within ten miles of it where either is holding: _closer), and closer than without it. The test below blocks at exactly
        1,000 ft as the model predicts it, and lets an instruction through that makes a loss already predicted no
        sooner. Of seven losses of separation traced on hard hours (5 December 2026), four were an aircraft told
        down with another about 1,000 ft below it that was coming down too (two in a stack stepped down together,
        two on converging headings sent down together): the upper crew came down a little faster than the lower
        one, and the pair were 872 to 896 ft apart for a few seconds. With the margin the upper aircraft waits for
        the lower one to have a head start. Once the lower one is level the upper one may come down to 1,000 ft
        above it as before: an aircraft cannot overshoot the level it has been given.

        ``speed_check`` (off; with the model's look-ahead): speed instructions are tested for separation too.
        Where descent rates follow the airspeed (descents="by_speed"), an aircraft told to slow down comes down more
        slowly, and one coming down behind it at its own speed can close on it from above; while rates went by
        height alone a speed could not do that, and speeds were not tested. On the 120 test sessions in the standard
        world (2 December 2026) two of the look-ahead's losses of separation were an aircraft told 250 kt and then
        180 kt half a minute later, with another descending onto it 800 ft above.

        ``stack_seen`` (off; with the margin; None: on where the environment variable APPROACH_STACK_SEEN is set to
        1): by a stack, a level is judged on what is seen, not on what is predicted. Two things. An aircraft counts
        as at a stack from when it could be there, not from where its predicted track puts it: one holding at a fix
        throughout, and one bound for the fix from the moment of the look-ahead by which, flying straight at it at
        its speed over the ground, it could be within SAME_STACK_NM of it; two aircraft at one stack are separated
        by height or not at all. And an aircraft that is already changing height is taken to go on no faster than
        it is seen to be going (_seen), where the model has a typical crew's rate. Of the losses of separation left
        with the margin on twenty-four hard hours (6 December 2026), two were these: a holder at 12,000 ft cleared
        down through the level of an arrival 16 NM away and bound for its stack, which the predicted tracks kept
        more than ten miles off for the whole look-ahead (they met 595 ft apart); and a holder given the level an
        arrival was coming down through at 750 ft/min, where the model had it clear in a minute (822 ft apart).
        An aircraft taken out of a hold in the last two minutes (AircraftView.left) still counts as at that stack:
        in a hard hour flown with this, a holder at 5,000 ft was released and, ten seconds later, climbed to the level
        an aircraft released half a minute before it was coming down to, 2.7 NM away; both were then on headings,
        turning, and the predicted tracks had them three miles apart when they were two (812 ft)."""
        if lookahead not in ("old", "model"):
            raise ValueError("lookahead must be 'old' or 'model'")
        self.airport = airport
        self.runway = airport.runways[runway]
        self.blocks = 0
        self.avoided = 0  # avoiding actions given (avoiding_action)
        self.avoided_at: dict[str, float] = {}  # (and when each aircraft was last given one)
        # Storm cells (approach.sim.storms) and the session's time, both set by the session: a heading that would
        # take an aircraft into a cell within the look-ahead, sooner than the heading it has, is kept back (_rules).
        self.storms: list[dict] = []
        self.now = 0.0
        # Stage 3: where the departures on their climb-outs will be (a function of the session's time giving
        # (cs, x, y, alt_ft) for each; World.departed_positions), set by the session when it has departures: an
        # instruction that brings an arrival sooner within the minimum of one is kept back as of any other aircraft
        # (_separation_model), once the departure is DEP_TOWER_FT above the airfield (below it the tower's).
        self.others = None
        self.dep_band = os.environ.get("APPROACH_DEP_BAND", "") == "1"  # (see DEP_STOP_FT)
        self.lookahead = lookahead
        # speed_check: also on where the environment variable APPROACH_SPEED_CHECK is set to 1 (fly passes none; a
        # speed changes how fast an aircraft comes down, and on fresh change hours of 13 December 2026 an aircraft
        # sped up above another coming down caught it from above)
        self.speed_check = (speed_check or os.environ.get("APPROACH_SPEED_CHECK", "") == "1") and lookahead == "model"
        if level_margin_ft is None:
            level_margin_ft = float(os.environ.get("APPROACH_LEVEL_MARGIN_FT", "0") or 0)
        self.level_margin_ft = float(level_margin_ft) if lookahead == "model" else 0.0
        if stack_seen is None:
            stack_seen = os.environ.get("APPROACH_STACK_SEEN", "") == "1"
        self.stack_seen = bool(stack_seen) and self.level_margin_ft > 0
        # hold_area_nm (the environment variable APPROACH_HOLD_AREA_NM, off where it is not set; fly sets it, at 5 NM
        # as standard from 13 December 2026, the user's decision: pupil.HOLD_AREA_NM): a hold's airspace is protected, as a
        # real one is. With the model's look-ahead, an aircraft holding at a fix and any other within this distance
        # of that fix are taken to be separated by height alone, wherever their predicted tracks put them: the
        # holder flies a racetrack some eight miles long, and the predicted one may be a few miles off. Of the
        # losses of separation traced on fresh hours (12 and 13 December 2026), one with a closed runway and several
        # at a change of runway were an aircraft in a hold changing level onto one passing close to its stack.
        self.hold_area_nm = float(os.environ.get("APPROACH_HOLD_AREA_NM", "0") or 0) if lookahead == "model" else 0.0
        # new_party (off; the environment variable APPROACH_NEW_PARTY set to 1; with the model's look-ahead): an
        # instruction is also blocked where it brings a loss of separation with an aircraft the look-ahead has no
        # loss with without it. The usual test only blocks a first loss that comes sooner, so an aircraft already
        # in one predicted loss (two at one level in a stack, say) could be given anything that did not bring that
        # loss sooner: on a fresh change hour of 13 December 2026 one holding at FL150 beside another at FL150 five
        # miles off was given FL140, onto a third holding there a mile away.
        self.new_party = os.environ.get("APPROACH_NEW_PARTY", "") == "1" and lookahead == "model"
        # check_routes (off; APPROACH_CHECK_ROUTES set to 1; with the model's look-ahead): an instruction to fly to
        # a fix or to hold at it is checked as a heading towards the fix would be (as with the level margin, whose
        # third rule it is, but alone). An aircraft sent to hold at a fix where another held at its level was not.
        self.check_routes = os.environ.get("APPROACH_CHECK_ROUTES", "") == "1" and lookahead == "model"
        # no_deeper (APPROACH_NO_DEEPER set to 1, which fly does as standard from 15 December 2026, the user's
        # decision; off where it is not set; with the model's look-ahead): where the look-ahead has a loss
        # of separation with the same aircraft both with an instruction and without it, coming no sooner with it,
        # the instruction is still blocked if it brings the two closer at their closest (by more than NO_DEEPER of
        # the way to the minima). On fresh hours of 13 December 2026, two side by side at the edge of the minima
        # were turned or climbed into each other because a loss between them was already predicted.
        self.no_deeper = os.environ.get("APPROACH_NO_DEEPER", "") == "1" and lookahead == "model"
        # stack_levels (off; on where the environment variable APPROACH_STACK_LEVELS is set to 1): one level to one
        # aircraft in a stack (_one_level). Two aircraft sent back for a closed runway were both given 6,000 ft at
        # one stack and held there 2 NM apart (the pair of networks, practice session 17, 7 December); the margin
        # with its stack rules stops that and 400 instructions more.
        # "left" (APPROACH_STACK_LEVELS=left): and a level is an aircraft's until it has left it behind (_one_level);
        # ``of_stack`` is which stack each aircraft that has held is still counted of, kept by see().
        # "free" (APPROACH_STACK_LEVELS=free): as "left", and ``free_levels`` tells a controller it may ask for a level
        # that is free (free_level) when its hold or direct is refused for the level: a refusal alone left an arrival
        # with no place to wait, flying on to the stack at the level that was taken.
        # "holders" (APPROACH_STACK_LEVELS=holders): only a level change for an aircraft holding at a fix, onto a level
        # another holding there has or has not yet left (within STACK_VACATED_FT): the move that set off a closed
        # runway's cascade on 15 December 2026 (one in a hold climbed onto the level of the next above, let through
        # as each was already in a predicted loss). "1", "left" and "free" also refused arrivals' directs and holds,
        # and on fresh ordinary and change hours blocked ten times as many instructions as the standard did.
        self.stack_levels = {"1": "1", "left": "left", "free": "left", "holders": "holders"}.get(
            os.environ.get("APPROACH_STACK_LEVELS", ""), "")
        self.free_levels = os.environ.get("APPROACH_STACK_LEVELS", "") == "free"
        self.of_stack: dict[str, str] = {}
        # stack_order (off; the environment variable APPROACH_STACK_ORDER set to "first", "bottom" or "built"): a
        # stack is emptied in order (_in_turn). "first": no aircraft is taken off a stack while one that began to
        # hold there before it is still holding there. "bottom": none while another is holding more than
        # STACK_BELOW_FT below it there. "built": as "bottom", and the stack is built in order too: no aircraft of
        # a stack is given a level at or below that of one ahead of it there (one that began to hold there before
        # it; for one still on its way, every aircraft holding there), so that the lowest is the first that came.
        # "ahead": as "built", and among those still on their way to a stack the one nearer the fix is ahead too: no
        # aircraft on its way is given a level at or below that of one on its way there that is more than AHEAD_NM
        # nearer the fix (two on their way, the one that will come second sent lower first, was what still left
        # out of turn under "built": closed-runway and landing-rate hour 35, 11 December 2026).
        # An aircraft that has declared an emergency is taken off, or given a level, whenever it is asked.
        # ``held_since`` is who is holding where and since when, kept by see() (the session calls it every second).
        self.stack_order = os.environ.get("APPROACH_STACK_ORDER", "")
        self.intercept_max_deg = float(os.environ.get("APPROACH_INTERCEPT_MAX_DEG", "0") or 0) or None
        self.departure_side_floor_ft = float(os.environ.get("APPROACH_DEPARTURE_SIDE_FLOOR_FT", "0") or 0) or None
        if self.stack_order not in ("", "first", "bottom", "built", "ahead"):
            raise ValueError("APPROACH_STACK_ORDER must be 'first', 'bottom', 'built' or 'ahead'")
        self.held_since: dict[str, tuple[str, float]] = {}
        self.order_blocks = 0
        self.new_party_blocks = 0  # new_party: instructions blocked for a loss with a new aircraft
        self.deeper_blocks = 0  # no_deeper: instructions blocked for bringing a predicted loss closer
        if lookahead == "model":
            from approach.response import ResponseModel, median_pilot

            self._model = ResponseModel(airport, runway, descents=descents)
            self._pilot = median_pilot(airport.icao)

    def _tracks(self, views) -> dict[str, Track]:
        return {
            v.cs: Track(v.cs, v.x, v.y, v.hdg, v.gs_kt, v.alt_ft, v.target_hdg if not v.loc else self.runway.course_true,
                        v.target_alt, v.gs, v.loc, v.tas_kt or v.gs_kt, v.wind_e_kt, v.wind_n_kt,
                        getattr(v, "phase", "") == "holding", getattr(v, "fix", None), getattr(v, "left", None),
                        bool(getattr(v, "cleared", None)))
            for v in views
        }

    def _predict(self, tracks: dict[str, Track]) -> list[dict[str, tuple[float, float, float]]]:
        """Positions (x, y, alt) of every aircraft every STEP_S seconds over the look-ahead."""
        out = []
        state = {cs: Track(**vars(t)) for cs, t in tracks.items()}
        for _ in range(0, LOOKAHEAD_S, STEP_S):
            snap = {}
            for t in state.values():
                if t.holding:  # circling a fix: stays close to where it is
                    pass
                elif t.on_localiser:  # the pilot holds the centreline whatever the wind
                    d = t.gs_kt * STEP_S / 3600.0
                    t.x += d * math.sin(math.radians(self.runway.course_true))
                    t.y += d * math.cos(math.radians(self.runway.course_true))
                else:  # flies the heading through the air and drifts with the wind
                    turn = heading_difference(t.target_hdg, t.hdg)
                    t.hdg = (t.hdg + max(-TURN_RATE_DEG_S * STEP_S, min(TURN_RATE_DEG_S * STEP_S, turn))) % 360
                    k = STEP_S / 3600.0
                    t.x += (t.tas_kt * math.sin(math.radians(t.hdg)) + t.wind_e_kt) * k
                    t.y += (t.tas_kt * math.cos(math.radians(t.hdg)) + t.wind_n_kt) * k
                if t.on_glide_path:
                    along, _ = self.airport.runway_frame(self.runway.name, t.x, t.y)
                    t.alt = self.runway.glide_path_altitude_ft(max(along, 0.0))
                else:
                    dz = t.target_alt - t.alt
                    t.alt += max(-CLIMB_FT_S * STEP_S, min(CLIMB_FT_S * STEP_S, dz))
                snap[t.cs] = (t.x, t.y, t.alt)
            out.append(snap)
        return out

    @staticmethod
    def _same_stack(tracks: dict[str, Track], involving: str) -> set[str]:
        """The aircraft holding in the same stack as `involving`, if it is holding."""
        me = tracks.get(involving)
        if me is None or not me.holding:
            return set()
        return {cs for cs, t in tracks.items()
                if cs != involving and t.holding and math.hypot(t.x - me.x, t.y - me.y) < SAME_STACK_NM}

    def _fix(self, name: str):
        """Where a fix an aircraft is sent to or held at is."""
        fixes = getattr(self.airport, "fixes", None) or {}
        return fixes[name] if name in fixes else self.airport.holds[name].position

    @staticmethod
    def _first_conflict(pred, involving: str) -> tuple[int, str, float, float] | None:
        for k, snap in enumerate(pred):
            if involving not in snap:
                continue
            x, y, a = snap[involving]
            for other, (ox, oy, oa) in snap.items():
                if other == involving:
                    continue
                h, v = math.hypot(ox - x, oy - y), abs(oa - a)
                if h < H_SEP_NM and v < V_SEP_FT:
                    return k, other, h, v
        return None

    def review(self, instr: Instruction, views) -> tuple[bool, str]:
        by_cs = {v.cs: v for v in views}
        me = by_cs.get(instr.callsign)
        if me is None:
            return False, "no such aircraft"
        ok, reason = self._rules(instr, me)
        if ok and getattr(self, "stack_levels", ""):
            if self.stack_levels == "left":
                self.see(views, self.now)
            ok, reason = self._one_level(instr, me, by_cs)
        if ok and getattr(self, "stack_order", ""):
            self.see(views, self.now)
            ok, reason = self._in_turn(instr, me, by_cs)
            if not ok:
                self.order_blocks += 1
        if ok and (instr.kind in ("heading", "altitude") or (instr.kind == "expedite" and self.lookahead == "model")
                   or (instr.kind == "speed" and self.speed_check)
                   or (instr.kind in ("direct", "hold") and (self.level_margin_ft > 0 or self.check_routes))):  # (joining a stack's aircraft)
            ok, reason = self._separation(instr, views)
        if not ok:
            self.blocks += 1
        return ok, reason

    def avoiding_action(self, views, pending: list | None = None, alert_s: float = ALERT_S) -> list[Instruction]:
        """A conflict alert that acts (fly --avoid): every pair of aircraft the look-ahead has losing separation
        within ``alert_s`` on what they have been told (and ``pending``, what is being told them now) is given
        avoiding action, as a controller does on a short-term conflict alert: the aircraft coming down onto the
        other stopped 1,000 ft above it (or the one climbing, 1,000 ft below), else a turn of 30 or 60 degrees
        either way for one not on the localiser; the first that clears the pair over the whole look-ahead without
        bringing that aircraft a loss of separation sooner with any other. Pairs both on the localiser (the
        spacing on the final is kept by speed, and the tower's) and pairs in one stack are left alone. The safety
        check otherwise only refuses an instruction that would make things worse, and nothing acted on a loss
        already built into what two aircraft had been told (test sessions 67 and 74 of 9 December 2026)."""
        tracks = self._tracks(views)
        for instr in pending or []:  # (what is being told them in the same breath)
            t = tracks.get(instr.callsign)
            if t is None:
                continue
            if instr.kind == "heading":
                t.target_hdg, t.holding = float(instr.value), False
            elif instr.kind == "altitude":
                t.target_alt = float(instr.value)
            elif instr.kind == "cleared_ils":
                t.cleared = True
        pred = self._predict(tracks)
        horizon = int(alert_s // STEP_S)
        found = []
        for k, snap in enumerate(pred[:horizon]):
            names = list(snap)
            for i, a in enumerate(names):
                for b in names[i + 1:]:
                    ta, tb = tracks[a], tracks[b]
                    if (ta.on_localiser and tb.on_localiser) or (ta.holding and tb.holding
                                                                and math.hypot(ta.x - tb.x, ta.y - tb.y) < SAME_STACK_NM):
                        continue
                    (xa, ya, za), (xb, yb, zb) = snap[a], snap[b]
                    if math.hypot(xa - xb, ya - yb) < H_SEP_NM and abs(za - zb) < V_SEP_FT:
                        found.append((k, a, b))
        out, acted, seen = [], set(), set()
        for k, a, b in sorted(found):
            if a in acted or b in acted or (a, b) in seen:
                continue
            seen.add((a, b))
            for cs, other in self._avoid_order(tracks, a, b):
                instr = self._avoid_for(tracks, cs, other)
                if instr is not None:
                    out.append(instr)
                    acted |= {a, b}
                    self.avoided_at[cs] = self.now
                    break
        self.avoided += len(out)
        return out

    def _avoid_order(self, tracks: dict, a: str, b: str) -> list[tuple[str, str]]:
        """Which of a pair to give avoiding action first: the one changing level towards the other, then the one
        not on the localiser."""
        def moving(cs, other):
            t, o = tracks[cs], tracks[other]
            return (t.target_alt < t.alt - 50 and o.alt < t.alt) or (t.target_alt > t.alt + 50 and o.alt > t.alt)
        order = sorted([(a, b), (b, a)], key=lambda p: (not moving(*p), tracks[p[0]].on_localiser))
        # (not an aircraft cleared for the approach: turned off its intercept it misses the final and nobody turns it
        # back, and told a level it takes the glide path down through it all the same; nor one given avoiding
        # action in the last AVOID_AGAIN_S, which then traded headings with the pupil: hard hour 9, 10 December)
        return [p for p in order if not tracks[p[0]].on_localiser and not tracks[p[0]].cleared
                and self.now - self.avoided_at.get(p[0], -1e9) >= AVOID_AGAIN_S]

    def _avoid_for(self, tracks: dict, cs: str, other: str) -> Instruction | None:
        """The first avoiding action for ``cs`` that clears it of ``other`` over the look-ahead without bringing
        it a loss of separation with any aircraft sooner than it had one."""
        t, o = tracks[cs], tracks[other]
        tries = []
        if t.cleared:  # (cleared for the approach, it takes the glide path whatever level it is told: a turn only)
            pass
        elif t.target_alt < t.alt - 50 and o.alt < t.alt:  # coming down onto it: stopped 1,000 ft above it
            level = math.ceil((max(o.alt, o.target_alt) + V_SEP_FT - 50.0) / 100.0) * 100.0
            # (a stop only, never a climb: crews here climb at 400 to 800 ft a minute where the look-ahead has 1,500,
            # and an aircraft told to climb back to 4,000 ft joined the final still climbing slowly through the level
            # of one on its base leg: practice session 7, 10 December)
            if level <= t.alt + 50.0:
                tries.append(("altitude", level))
        elif t.target_alt > t.alt + 50 and o.alt > t.alt:  # climbing into it: stopped 1,000 ft below it
            level = math.floor((min(o.alt, o.target_alt) - V_SEP_FT + 50.0) / 100.0) * 100.0
            if level >= t.alt - 50.0:
                tries.append(("altitude", level))
        if not t.on_glide_path:
            for turn in (30, -30, 60, -60):
                tries.append(("heading", round(((t.hdg + turn) % 360.0) / 5.0) * 5.0 % 360.0))
        before = self._first_conflict(self._predict(tracks), cs)
        for kind, value in tries:
            trial = {c: Track(**vars(x)) for c, x in tracks.items()}
            if kind == "heading":
                trial[cs].target_hdg, trial[cs].holding = value, False
            else:
                trial[cs].target_alt = value
            pred = self._predict(trial)
            with_other = any(math.hypot(s[cs][0] - s[other][0], s[cs][1] - s[other][1]) < H_SEP_NM
                             and abs(s[cs][2] - s[other][2]) < V_SEP_FT for s in pred if cs in s and other in s)
            first = self._first_conflict(pred, cs)
            if not with_other and (first is None or (before is not None and first[0] >= before[0])):
                return Instruction(cs, kind, value)
        return None

    def see(self, views, now: float) -> None:
        """stack_order: note who is holding at which fix, and since when (the session's second it was first seen
        holding there; one no longer holding there is forgotten). stack_levels "left": note which stack each
        aircraft that has held is still of: the one it holds at, and after it is taken out, that one still, until
        it is on the localiser, more than SAME_STACK_NM from the fix, or sent to another fix."""
        holding = {v.cs: v.fix for v in views if getattr(v, "phase", "") == "holding" and getattr(v, "fix", None)}
        if getattr(self, "stack_levels", "") == "left":
            flying = set()
            for v in views:
                flying.add(v.cs)
                if v.cs in holding:
                    self.of_stack[v.cs] = holding[v.cs]
                elif v.cs in self.of_stack:
                    fix = self.of_stack[v.cs]
                    fx, fy = self.airport.xy(self._fix(fix))
                    if (getattr(v, "loc", False) or getattr(v, "fix", None) not in (None, fix)
                            or math.hypot(v.x - fx, v.y - fy) > SAME_STACK_NM):
                        del self.of_stack[v.cs]
            for cs in [c for c in self.of_stack if c not in flying]:
                del self.of_stack[cs]
        if not getattr(self, "stack_order", ""):
            return
        for cs in [c for c, (fix, _) in self.held_since.items() if holding.get(c) != fix]:
            del self.held_since[cs]
        for cs, fix in holding.items():
            self.held_since.setdefault(cs, (fix, float(now)))

    def _in_turn(self, instr: Instruction, me, by_cs: dict) -> tuple[bool, str]:
        """stack_order: a stack is emptied in order. Looked at: an instruction that takes an aircraft out of its hold
        (a heading, a direct, a hold at another fix). "first": refused while an aircraft that began to hold at that
        fix before it is still holding there. "bottom": refused while another is holding there more than
        STACK_BELOW_FT below it. "built": as "bottom"; and a level for an aircraft of a stack (holding at the fix
        or on its way to it) is refused where it is at or below the level one ahead of it there has been given.
        Never refused for an aircraft that has declared an emergency."""
        if getattr(me, "emergency", False) or not getattr(me, "fix", None):
            return True, ""
        if instr.kind == "altitude" and self.stack_order in ("built", "ahead"):
            mine = self.held_since.get(me.cs) if getattr(me, "phase", "") == "holding" else None
            for v in by_cs.values():
                theirs = self.held_since.get(v.cs)
                if v.cs == me.cs or theirs is None or theirs[0] != me.fix or getattr(v, "phase", "") != "holding":
                    continue
                if (mine is None or theirs[1] < mine[1]) and float(instr.value) < float(v.target_alt) + 500.0:
                    return False, f"{v.cs} is ahead of it at {me.fix}: a stack is built in order"
            if self.stack_order == "ahead" and mine is None and getattr(me, "phase", "") != "holding":
                fx, fy = self.airport.xy(self._fix(me.fix))
                mine_nm = math.hypot(me.x - fx, me.y - fy)
                for v in by_cs.values():
                    if (v.cs == me.cs or getattr(v, "fix", None) != me.fix or getattr(v, "phase", "") == "holding"
                            or getattr(v, "loc", False) or getattr(v, "emergency", False)):
                        continue
                    if (math.hypot(v.x - fx, v.y - fy) < mine_nm - AHEAD_NM
                            and float(instr.value) < float(v.target_alt) + 500.0):
                        return False, f"{v.cs} is nearer {me.fix}: a stack is built in order"
            return True, ""
        if instr.kind not in ("heading", "direct", "hold") or getattr(me, "phase", "") != "holding":
            return True, ""
        if instr.kind == "hold" and str(instr.value) == me.fix:
            return True, ""
        others = [v for v in by_cs.values()
                  if v.cs != me.cs and getattr(v, "phase", "") == "holding" and getattr(v, "fix", None) == me.fix]
        if self.stack_order in ("bottom", "built", "ahead"):
            for v in others:
                if v.alt_ft < me.alt_ft - STACK_BELOW_FT:
                    return False, f"{v.cs} is below it at {me.fix}: a stack is emptied from the bottom"
            return True, ""
        mine = self.held_since.get(me.cs)
        for v in others:
            theirs = self.held_since.get(v.cs)
            if mine and theirs and theirs[0] == me.fix and theirs[1] < mine[1]:
                return False, f"{v.cs} was at {me.fix} before it: a stack is emptied in order"
        return True, ""

    def _one_level(self, instr: Instruction, me, by_cs: dict) -> tuple[bool, str]:
        """stack_levels: one level to one aircraft in a stack. Refused: a level, for an aircraft holding at a fix or
        on its way to it, that another aircraft holding at that fix or on its way to it has been given (within
        500 ft); and a hold at a fix, or a direct to it, for an aircraft whose own level another there has. An
        aircraft taken off its stack is no longer of it, so the one above may then be given its level.

        "left" (APPROACH_STACK_LEVELS=left): a level is an aircraft's until it has left it behind. As above, and:
        a level is also refused while another aircraft of the stack is still within STACK_VACATED_FT of it in
        height, whatever level that one has been given since; and an aircraft taken out of its hold still counts
        as of the stack (see: until it is on the localiser, or SAME_STACK_NM from the fix), both ways: its level
        is not given to the next one, and it is not given the level of one still there or out just before it. In
        the first flight of the whole arrangement at a landing rate (practice session 17, 7 December) both losses
        of separation were of this kind: an aircraft stepped down to 8,000 ft while the one leaving that level
        was 700 ft below it, and one taken off the stack a minute and a half after another, given the same
        6,000 ft, that turned inside it (2.9 NM)."""
        if getattr(self, "stack_levels", "") == "holders":
            if instr.kind != "altitude" or getattr(me, "phase", "") != "holding" or not getattr(me, "fix", None):
                return True, ""
            level = float(instr.value)
            for v in by_cs.values():
                if v.cs != me.cs and getattr(v, "phase", "") == "holding" and getattr(v, "fix", None) == me.fix and (
                        abs(float(v.target_alt) - level) < 500.0 or abs(float(v.alt_ft) - level) < STACK_VACATED_FT):
                    return False, f"{v.cs} is holding at that level at {me.fix}"
            return True, ""
        if instr.kind == "altitude":
            fix, level = self._of(me), float(instr.value)
        elif instr.kind in ("hold", "direct"):
            fix, level = str(instr.value), float(me.target_alt)
        else:
            return True, ""
        if not fix:
            return True, ""
        taken = self._taken(fix, level, by_cs.values(), me.cs)
        return (False, taken) if taken else (True, "")

    def _of(self, v):
        """The stack an aircraft is of: the fix it holds at or is on its way to; with "left", the one it was taken
        out of, while see() still counts it of it."""
        left = getattr(self, "stack_levels", "") == "left"
        return getattr(v, "fix", None) or (self.of_stack.get(v.cs) if left else None)

    def _taken(self, fix: str, level: float, views, but: str) -> str:
        """Why a level at a stack is not free for the aircraft ``but``: the reason, or "" where it is free."""
        left = getattr(self, "stack_levels", "") == "left"
        for v in views:
            if v.cs == but or self._of(v) != fix:
                continue
            if abs(float(v.target_alt) - level) < 500.0:
                return f"{v.cs} has that level at {fix}"
            if left and abs(float(v.alt_ft) - level) < STACK_VACATED_FT:
                return f"{v.cs} has not left that level at {fix}"
        return ""

    def free_level(self, cs: str, fix: str, views) -> float | None:
        """stack_levels "free": the level an aircraft refused its hold or direct to ``fix`` may be given instead:
        the lowest whole thousand feet above the level it has been given that is free there and is no climb from
        where it is; None where there is none (it is not sent down through the others, and not up)."""
        me = next((v for v in views if v.cs == cs), None)
        if me is None:
            return None
        level = (math.floor(float(me.target_alt) / 1000.0) + 1) * 1000.0
        while level <= float(me.alt_ft) + 300.0:
            if not self._taken(fix, level, views, cs):
                return level
            level += 1000.0
        return None

    def _path(self, me, target_hdg: float, seconds: int = LOOKAHEAD_S) -> list[tuple[float, float]]:
        """Where one aircraft goes over the look-ahead on a heading, turning at the standard rate, in the wind."""
        x, y, hdg = me.x, me.y, me.hdg
        tas = me.tas_kt or me.gs_kt
        out = []
        for _ in range(0, seconds, STEP_S):
            turn = heading_difference(target_hdg, hdg)
            hdg = (hdg + max(-TURN_RATE_DEG_S * STEP_S, min(TURN_RATE_DEG_S * STEP_S, turn))) % 360
            k = STEP_S / 3600.0
            x += (tas * math.sin(math.radians(hdg)) + me.wind_e_kt) * k
            y += (tas * math.cos(math.radians(hdg)) + me.wind_n_kt) * k
            out.append((x, y))
        return out

    def _intercept(self, instr: Instruction, me) -> tuple[bool, str]:
        """intercept_max_deg: a heading for an aircraft cleared for the approach, or a clearance for one on its
        heading, that would bring it onto the final approach more steeply than that, soon (see INTERCEPT_CLEAR_S)."""
        if me.loc:
            return True, ""
        if instr.kind == "heading" and me.cleared is not None:
            hdg, within = float(instr.value), LOOKAHEAD_S
        elif instr.kind == "cleared_ils":
            # the steeper of the heading it has been told and the track it is flying: one turned in from a base
            # leg in the same breath as its clearance meets the line while it is still turning (practice session
            # 17, 7 December 2026: told 30 degrees, it caught the localiser 10 s later at 61 to 82 degrees of track)
            told = heading_difference(me.target_hdg, self.runway.course_true)
            flying = heading_difference(getattr(me, "trk", me.target_hdg), self.runway.course_true)
            hdg, within = (me.target_hdg if abs(told) >= abs(flying) else getattr(me, "trk", me.target_hdg)), INTERCEPT_CLEAR_S
        else:
            return True, ""
        angle = heading_difference(hdg, self.runway.course_true)  # + right of the course
        if abs(angle) <= self.intercept_max_deg + 0.5 or not ((me.lateral < 0 < angle) or (me.lateral > 0 > angle)):
            return True, ""  # within the angle, or not closing with the line
        across = (me.tas_kt or me.gs_kt) * math.sin(math.radians(min(abs(angle), 90.0)))
        if across <= 0 or abs(me.lateral) / across * 3600.0 > within:
            return True, ""
        return False, f"would intercept the final approach at {abs(angle):.0f} degrees"

    def _rules(self, instr: Instruction, me) -> tuple[bool, str]:
        if getattr(self, "intercept_max_deg", None):
            ok, reason = self._intercept(instr, me)
            if not ok:
                return ok, reason
        if instr.kind == "expedite" and (me.loc or me.target_alt >= me.alt_ft - 300):
            return False, "not cleared to descend"
        if instr.kind == "altitude":
            alt = float(instr.value)
            if alt < self.airport.min_assignable_altitude_ft:
                return False, f"below the minimum altitude of {self.airport.min_assignable_altitude_ft:,} ft"
            if not me.loc:
                ahead = [(me.x, me.y)] + self._path(me, me.target_hdg)[5::6]
                need = max(self.airport.minimum_altitude_ft(x, y) for x, y in ahead)
                if alt < need:
                    return False, f"below the minimum altitude of {need:,} ft for where it is going"
                floor = getattr(self, "departure_side_floor_ft", None)
                if (floor and alt < floor and alt < me.alt_ft - 100 and getattr(me, "phase", "") != "go_around"
                        and any(DEPARTURE_SIDE_NM[0] <= -al <= DEPARTURE_SIDE_NM[1] and abs(la) <= DEPARTURE_SIDE_HALF_NM
                                for al, la in (self.airport.runway_frame(self.runway.name, x, y)
                                               for x, y in [(me.x, me.y)] + self._path(me, me.target_hdg)))):
                    return False, f"below {floor:,.0f} ft over the departure side"
        if instr.kind == "speed":
            spd = float(instr.value)
            if spd > 250:
                return False, "above 250 kt"
            if spd < 160 and me.along > 4:
                return False, "below 160 kt before 4 DME"
        if instr.kind == "heading":
            h = math.radians(float(instr.value))
            k = LOOKAHEAD_S / 3600.0
            tas = me.tas_kt or me.gs_kt
            x = me.x + (tas * math.sin(h) + me.wind_e_kt) * k
            y = me.y + (tas * math.cos(h) + me.wind_n_kt) * k
            if math.hypot(x, y) > AREA_RADIUS_NM:
                return False, "would take the aircraft out of Gatwick's airspace"
            rma = self.airport.rma(self.runway.name)
            if rma is not None and not me.loc:
                new, cur = self._rma_path(me, float(instr.value)), self._rma_path(me, me.target_hdg)
                if rma.contains(me.x, me.y):
                    worst = max(rma.distance_nm(px, py) for px, py in new)
                    worst_now = max(rma.distance_nm(px, py) for px, py in cur)
                    if worst > RMA_TOLERANCE_NM and worst >= worst_now - 0.1:
                        return False, f"would take it {worst:.1f} NM outside the RMA"
                else:
                    before = rma.distance_nm(me.x, me.y)
                    after, after_now = rma.distance_nm(*new[-1]), rma.distance_nm(*cur[-1])
                    flown = (me.tas_kt or me.gs_kt) * RMA_LOOKAHEAD_S / 3600.0
                    towards = after == 0 or before - after >= 0.3 * flown or after + 0.5 < after_now
                    if not towards:
                        return False, "outside the RMA: it may only be turned towards it, or sent direct to a fix or held"
            if self.storms and not me.loc and not storm_cells.inside(self.storms, me.x, me.y, self.now):
                into = storm_cells.enters(self.storms, self._path(me, float(instr.value)), self.now, STEP_S)
                if into is not None:  # (an aircraft inside a cell already may be turned any way: it has to come out)
                    as_is = storm_cells.enters(self.storms, self._path(me, me.target_hdg), self.now, STEP_S)
                    if as_is is None or into < as_is:
                        return False, "would take it into the weather"
        if instr.kind in ("direct", "hold") and self.storms and not me.loc \
                and not storm_cells.inside(self.storms, me.x, me.y, self.now):
            # The whole way to the fix is known, so the whole way is looked at, with the cells moving as it is flown;
            # and a hold under a cell is no place to hold. (The first sessions flown with cells: five aircraft of one
            # session went into a cell, every one of them going direct to its stack.)
            way = self._way_to(me, self._fix(str(instr.value)))
            if storm_cells.enters(self.storms, way, self.now, STEP_S) is not None:
                return False, f"its way to {instr.value} goes through the weather"
        return True, ""

    def _way_to(self, me, fix) -> list[tuple[float, float]]:
        """Straight from the aircraft to a fix at the speed it has over the ground, a point every STEP_S (the last
        one the fix itself); at least a minute of it."""
        fx, fy = self.airport.xy(fix)
        d = math.hypot(fx - me.x, fy - me.y)
        steps = max(int(d / max(me.gs_kt, 120.0) * 3600.0 / STEP_S), 60 // STEP_S)
        return [(me.x + (fx - me.x) * k / steps, me.y + (fy - me.y) * k / steps) for k in range(1, steps + 1)]

    def _rma_path(self, me, hdg: float) -> list[tuple[float, float]]:
        """The next minute on a heading, cut short where it crosses the final approach track (it joins final there,
        or the controller turns it)."""
        path = self._path(me, hdg, RMA_LOOKAHEAD_S)
        _, lat0 = self.airport.runway_frame(self.runway.name, me.x, me.y)
        for k, (px, py) in enumerate(path):
            along, lat = self.airport.runway_frame(self.runway.name, px, py)
            if 0 < along < 25 and (lat == 0 or (lat > 0) != (lat0 > 0)):
                return path[: k + 1]
        return path

    def _separation(self, instr: Instruction, views) -> tuple[bool, str]:
        if self.lookahead == "model":
            return self._separation_model(instr, views)
        tracks = self._tracks(views)
        base = self._first_conflict(self._predict(tracks), instr.callsign)
        t = tracks[instr.callsign]
        if instr.kind == "heading":
            t.target_hdg = float(instr.value)
        else:
            t.target_alt = float(instr.value)
        new = self._first_conflict(self._predict(tracks), instr.callsign)
        if new is None or (base is not None and base[0] <= new[0]):
            return True, ""
        k, other, h, v = new
        return False, f"would bring it within {h:.1f} NM and {v:,.0f} ft of {other} in about {(k + 1) * STEP_S} s"

    def _separation_model(self, instr: Instruction, views) -> tuple[bool, str]:
        """The same test with the model of how aircraft respond: blocked only if the instruction brings a loss of
        separation sooner than without it."""
        from approach.response import state_from_views

        views = list(views)
        state = state_from_views(views)
        i = next(k for k, v in enumerate(views) if v.cs == instr.callsign)
        names = [v.cs for v in views]
        tracks = self._tracks(views)
        stack = self._same_stack(tracks, instr.callsign)

        # level_margin_ft: the aircraft at or bound for the same fix as this one (see _closer)
        on = self.level_margin_ft > 0

        def mates_of(fix) -> set[str]:
            return {cs for cs, t in tracks.items() if on and fix and cs != instr.callsign and t.fix == fix}

        mates = mates_of(tracks[instr.callsign].fix if instr.callsign in tracks else None)
        there = self._there(tracks) if self.stack_seen else {}  # stack_seen: from which step each could be at its stack

        def at_one_stack(other: str, k: int, fix) -> bool:
            """stack_seen: whether this aircraft, at or bound for ``fix``, and ``other`` could both be at that
            stack by step k of the look-ahead."""
            a, b = there.get(instr.callsign), there.get(other)
            if fix is None or b is None or b[0] != fix:
                return False
            mine = a[1] if a is not None and a[0] == fix else self._from_step(tracks[instr.callsign], fix)
            return k >= mine and k >= b[1]

        floor = self.runway.elevation_ft + DEP_TOWER_FT
        others_at = None  # (stage 3: the departures on their climb-outs at each step, from the session's replay)
        dep_now: dict[str, float] = {}  # (dep_band: each departure's height now)
        # hold_area_nm: each holding aircraft's fix, so that one within hold_area_nm of it and the holder are
        # separated by height alone
        held_at = {}
        if self.hold_area_nm > 0:
            for cs, t in tracks.items():
                if t.holding and t.fix:
                    try:
                        held_at[cs] = self.airport.xy(self._fix(t.fix))
                    except (KeyError, AttributeError):
                        pass

        def conflicts(pred, mates: set[str] = mates, heights=None, fix=None) -> tuple[int, str, float, float] | None:
            """The first loss of separation in a prediction. ``heights`` (stack_seen): each aircraft's height at
            each step with the rate it is seen changing height at (_seen), used for pairs at one stack. And with
            departures (self.others), the first with a departure above DEP_TOWER_FT."""
            return next(losses(pred, mates, heights, fix), None)

        def depths(pred, mates: set[str] = mates, heights=None, fix=None) -> dict[str, float]:
            """no_deeper: for each aircraft (or departure) the prediction has this one losing separation with, how
            close they come inside the minima: the least over those steps of the distance and the height between
            them, each as a share of its minimum, taken together (math.hypot; 0: on top of each other)."""
            out: dict[str, float] = {}
            for _, other, h, v in losses(pred, mates, heights, fix):
                out[other] = min(out.get(other, 2.0), math.hypot(h / H_SEP_NM, v / V_SEP_FT))
            return out

        def parties(pred, mates: set[str] = mates, heights=None, fix=None) -> set[str]:
            """new_party: every aircraft (or departure) the prediction has this one losing separation with."""
            return {other for _, other, _, _ in losses(pred, mates, heights, fix)}

        def losses(pred, mates: set[str] = mates, heights=None, fix=None):
            """Every loss of separation in a prediction, step by step, as conflicts judges them."""
            nonlocal others_at
            me = pred[i]
            if fix is None and instr.callsign in tracks:
                fix = tracks[instr.callsign].fix or tracks[instr.callsign].left
            if self.others is not None and others_at is None:
                others_at = [self.others(self.now + (k + 1) * STEP_S) for k in range(pred.shape[1])]
                if getattr(self, "dep_band", False):  # (each departure's height now, the bottom of its band)
                    dep_now.update({o[0]: o[3] for o in self.others(self.now) if len(o) < 5})
            for k in range(pred.shape[1]):
                for o in (others_at[k] if others_at else ()):
                    cs, x, y, alt = o[:4]
                    if alt < floor:
                        continue
                    h, v = math.hypot(x - me[k, 0], y - me[k, 1]), abs(alt - me[k, 2])
                    if len(o) < 5 and cs in dep_now:  # dep_band: anywhere from where it could be stopped up
                        low = min(alt, max(dep_now[cs], DEP_STOP_FT))
                        v = 0.0 if low <= me[k, 2] <= alt else min(v, abs(low - me[k, 2]))
                    if h < H_SEP_NM and v < V_SEP_FT:
                        yield k, (o[4] if len(o) > 4 else "departure") + " " + cs, h, v
                for j, other in enumerate(names):
                    if j == i:
                        continue
                    h = math.hypot(pred[j, k, 0] - me[k, 0], pred[j, k, 1] - me[k, 1])
                    v = abs(pred[j, k, 2] - me[k, 2])
                    if other in stack or (other in mates and h < SAME_STACK_NM):
                        h = 0.0
                    if held_at and h < SAME_STACK_NM:
                        f = held_at.get(other)
                        if f is not None and math.hypot(me[k, 0] - f[0], me[k, 1] - f[1]) < self.hold_area_nm:
                            h = 0.0
                        f = held_at.get(instr.callsign)
                        if f is not None and math.hypot(pred[j, k, 0] - f[0], pred[j, k, 1] - f[1]) < self.hold_area_nm:
                            h = 0.0
                    if heights is not None and (h == 0.0 or at_one_stack(other, k, fix)):
                        h, v = 0.0, min(v, abs(heights[j, k] - heights[i, k]))
                    if h < H_SEP_NM and v < V_SEP_FT:
                        yield k, other, h, v

        def worse(new, base) -> bool:
            """Whether an instruction is to be blocked for the first loss of separation ahead with it (``new``)
            beside the first without it (``base``): it brings one where there was none, or brings it sooner."""
            return new is not None and (base is None or new[0] < base[0])

        def new_parties(pred_with, pred_without, mates_with=mates, heights_with=None, fix=None,
                        heights_without=None) -> set[str]:
            """new_party: the aircraft the instruction brings a loss of separation with that there is none with
            without it (asked only where worse() lets it through with a loss ahead both ways)."""
            if not self.new_party:
                return set()
            return parties(pred_with, mates_with, heights_with, fix) - parties(pred_without, heights=heights_without)

        without = self._model.predict(state, self._pilot)[0]
        seen_without = self._seen(without, views) if self.stack_seen else None
        base = conflicts(without, heights=seen_without)
        if instr.kind in ("direct", "hold"):
            # Told to go to a fix or to hold at it, the aircraft joins the others at or bound for that fix: flown
            # towards it, is it then nearer a loss of separation with one of them than it was on its own way?
            fx, fy = self.airport.xy(self._fix(str(instr.value)))
            me = tracks[instr.callsign]
            bearing = math.degrees(math.atan2(fx - me.x, fy - me.y)) % 360.0
            towards = self._model.predict(state, self._pilot, (i, "heading", bearing))[0]
            new = conflicts(towards, mates_of(str(instr.value)), self._seen(towards, views) if self.stack_seen else None,
                            str(instr.value))
            if worse(new, base):
                k, other, h, v = new
                return False, (f"would bring it by {instr.value} within {v:,.0f} ft of {other}, bound for it too, "
                               f"in about {(k + 1) * STEP_S} s")
            if new is not None and base is not None:
                fresh = new_parties(towards, without, mates_of(str(instr.value)),
                                    self._seen(towards, views) if self.stack_seen else None, str(instr.value),
                                    seen_without)
                if fresh:
                    self.new_party_blocks += 1
                    return False, f"would bring it by {instr.value} a loss of separation with {min(fresh)} too"
            return True, ""
        value = 0.0 if instr.kind == "expedite" else float(instr.value)
        with_it = self._model.predict(state, self._pilot, (i, instr.kind, value))[0]
        seen_with = None
        if self.stack_seen:
            seen_with = self._seen(with_it, views, i, value if instr.kind == "altitude" else None)
        new = conflicts(with_it, heights=seen_with)
        if worse(new, base):
            k, other, h, v = new
            return False, f"would bring it within {h:.1f} NM and {v:,.0f} ft of {other} in about {(k + 1) * STEP_S} s"
        if new is not None and base is not None:
            fresh = new_parties(with_it, without, heights_with=seen_with, heights_without=seen_without)
            if fresh:
                self.new_party_blocks += 1
                return False, f"would bring it a loss of separation with {min(fresh)} too, with one ahead already"
            if self.no_deeper:
                before, after = depths(without, heights=seen_without), depths(with_it, heights=seen_with)
                for other in sorted(set(before) & set(after)):
                    if after[other] < before[other] - NO_DEEPER:
                        self.deeper_blocks += 1
                        return False, (f"would bring it closer to {other} at their closest, with a loss of "
                                       f"separation between them ahead already")
        if self.level_margin_ft > 0 and instr.kind in ("altitude", "expedite"):
            if self.stack_seen:  # (the heights at the rates seen, and the pairs that could be at one stack)
                fix = (tracks[instr.callsign].fix or tracks[instr.callsign].left) if instr.callsign in tracks else None
                one = {(other, k) for other in names for k in range(with_it.shape[1]) if at_one_stack(other, k, fix)}
                without, with_it = without.copy(), with_it.copy()
                without[:, :, 2], with_it[:, :, 2] = seen_without, seen_with
            else:
                one = frozenset()
            closer = self._closer(without, with_it, i, names, stack, {cs for cs, t in tracks.items() if t.holding},
                                  mates, one)
            if closer is not None:
                k, other, h, v = closer
                return False, (f"would leave it {v:,.0f} ft from {other}, {h:.1f} NM away, in about {(k + 1) * STEP_S} s, "
                               f"closer than it would be")
        return True, ""

    def _from_step(self, t: Track, fix: str) -> int:
        """stack_seen: the step of the look-ahead from which an aircraft at or bound for ``fix`` could be at that
        stack: 0 for one holding; for another, the first by which, flying straight at the fix at its speed over the
        ground, it would be within SAME_STACK_NM of it (a step beyond the look-ahead where it could not be)."""
        if t.holding:
            return 0
        fx, fy = self.airport.xy(self._fix(fix))
        miles = math.hypot(fx - t.x, fy - t.y) - SAME_STACK_NM
        if miles <= 0.0:
            return 0
        return int(math.ceil(miles / max(t.gs_kt, 120.0) * 3600.0 / STEP_S)) - 1

    def _there(self, tracks: dict[str, Track]) -> dict[str, tuple[str, int]]:
        """stack_seen: for each aircraft at or bound for a fix, the fix and the step from which it could be at
        that stack (_from_step)."""
        out = {}
        for cs, t in tracks.items():
            if t.fix:
                try:
                    out[cs] = (t.fix, self._from_step(t, t.fix))
                except KeyError:  # (a fix the airport does not know)
                    continue
            elif t.left:
                out[cs] = (t.left, 0)  # just taken out of that hold: still among the aircraft of the stack
        return out

    @staticmethod
    def _seen(pred, views, i: int | None = None, new_level: float | None = None):
        """stack_seen: each aircraft's height at each step of a prediction, with an aircraft that is changing
        height now (SEEN_FPM or more) going on no faster than it is seen to be going: the model flies a typical
        crew, and the crew in front of the controller may be half as fast. Towards the level it has (aircraft ``i``:
        ``new_level``, the one it is being given, where that is in the same direction), and no further."""
        import numpy as np

        heights = np.array(pred[:, :, 2], dtype=float)
        t = (np.arange(heights.shape[1]) + 1.0) * STEP_S / 60.0  # minutes from now
        for j, v in enumerate(views):
            rate = float(getattr(v, "vs_fpm", 0.0))
            if abs(rate) < SEEN_FPM:
                continue
            target = float(new_level) if j == i and new_level is not None else float(v.target_alt)
            if (target - v.alt_ft) * rate <= 0.0:
                continue  # (not on its way to that level at the rate seen: the model's prediction stands)
            if rate < 0.0:
                heights[j] = np.maximum(heights[j], np.maximum(v.alt_ft + rate * t, target))
            else:
                heights[j] = np.minimum(heights[j], np.minimum(v.alt_ft + rate * t, target))
        return heights

    def _closer(self, without, with_it, i: int, names: list[str], near: set[str], holders: set[str] = frozenset(),
                mates: set[str] = frozenset(), one: frozenset = frozenset()) -> tuple[int, str, float, float] | None:
        """level_margin_ft: the first time in the look-ahead at which the instruction leaves the aircraft less than
        the vertical minimum plus the margin from another that is still changing height, within the lateral minimum
        of it, closer than without the instruction. Whether the aircraft itself is still changing height then makes
        no difference: one that has levelled off at the level another is slow to leave is as close to it as one
        still coming down. An aircraft that is level is left out: another may come to 1,000 ft from it, and does not
        go through the level it has been given. Inside the vertical minimum itself the same holds of a level
        aircraft too: an instruction that leaves this one closer to it than it would be is blocked, though a loss of
        separation was coming without it and comes no sooner with it. (In a live hour flown again, an aircraft
        already cleared down through the level of another by the same stack was given that level itself: the
        loss ahead came no sooner, and turned from passing through into staying.)

        By a stack the miles between two aircraft are not counted on: where either of the two is holding
        (``holders``), they count as within the lateral minimum for as long as they are within SAME_STACK_NM of each
        other in the look-ahead (as those of ``near``, the aircraft's own stack, do throughout). Tracks round a stack
        do not hold. On hard hours (5 December 2026) an aircraft holding at 7,000 ft was given a heading and 6,000 ft,
        and ten seconds later the one above it in the stack was given 7,000 ft: six miles apart round the racetrack
        as they came down, 2.9 NM apart 80 seconds on, the lower one, coming down at 550 ft/min, 869 ft below. And
        an arrival on its way to a stack, 13 NM from it, was given a level that an aircraft holding there was
        still coming down through: by their tracks they were to pass just over three miles apart, and passed at
        2.8 NM, 396 ft apart.

        The same goes for two aircraft at or bound for one fix (``mates``: holding there, told to hold there, or
        going direct to it), in this test and in the test of the minimum itself (_separation_model): within
        SAME_STACK_NM of each other they are separated by height or not at all. In a live hour flown again
        (1 December 2026, 06:28) one arrival going direct to TIMBA was level at FL80 and a second, told to hold there
        and ten miles away, was given FL80 too. Neither was holding yet, so both were flown straight on in the
        look-ahead; the second reached the fix and turned into the hold, and the two were 2.6 NM apart at one level."""
        me, holding = with_it[i], names[i] in holders
        for k in range(1, with_it.shape[1]):
            for j, other in enumerate(names):
                if j == i:
                    continue
                level = abs(with_it[j, k, 2] - with_it[j, k - 1, 2]) < 1.0
                h = math.hypot(with_it[j, k, 0] - me[k, 0], with_it[j, k, 1] - me[k, 1])
                if (other in near or ((holding or other in holders or other in mates) and h < SAME_STACK_NM)
                        or (other, k) in one):  # (``one``, stack_seen: the two could be at one stack by then)
                    h = 0.0
                v = abs(with_it[j, k, 2] - me[k, 2])
                if (h < H_SEP_NM and v < V_SEP_FT + (0.0 if level else self.level_margin_ft)
                        and v < abs(without[j, k, 2] - without[i, k, 2]) - 50.0):
                    return k, other, h, v
        return None
