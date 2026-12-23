"""The simulated world: BlueSky aircraft performance plus simulated pilots.

BlueSky runs headless and moves the aircraft. On top of it, each aircraft has a
simulated pilot that

* carries out instructions after a short delay (3-6 s),
* flies direct to a fix when told to, and flies the published hold at a fix
  (racetrack, 1-minute legs at or below FL140, 1.5 minutes above),
* captures the localiser and glide path once cleared for the ILS,
* slows to 160 kt by 7 NM and to its approach speed by 4 NM,
* goes around if the approach is unstable at 1,000 ft, the runway is still
  occupied, or it is too close to the aircraft ahead, and
* lands when it crosses the threshold on the glide path.

Wind (optional) comes from a real weather model (approach.data.gfs). Assigned
headings are flown as headings, so the wind makes aircraft drift, as it does in
real life; pilots correct for drift only when they fly a track themselves: on
the localiser and when flying direct to a fix.

How hard aircraft turn, how fast they descend and how fast they change speed
depend on ``pilots``:

* ``"bluesky"`` (the default, which every result before stage 2 used):
  BlueSky's own values, the same for every aircraft: 25 degrees of bank,
  1,500 ft/min, and speed changes of 2 to 3 kt a second.
* ``"measured"``: each pilot gets its own bank angle, descent rate and rates of
  slowing down and speeding up (including from 160 kt to its approach speed on
  final, which it starts at 5 NM, as real pilots do), drawn from what real
  Gatwick arrivals do
  (approach.data.response, data/real/<airport>/response.json). Real arrivals
  bank about 23 degrees in large turns and less in small ones (about 10 degrees
  for a 10-15 degree turn: autopilots bank in proportion to the heading still to
  turn, up to a limit), descend at about 900 ft/min and slow down at about
  0.6 kt a second in level flight and 0.45 descending.
"""

from __future__ import annotations

import bisect
import contextlib
import functools
import io
import json
import math
import os
import random
from dataclasses import dataclass, field
from pathlib import Path
from statistics import NormalDist
from typing import TYPE_CHECKING

from approach import wake
from approach.airports.model import Airport
from approach.geo import FT_PER_M, KT_PER_MS, bearing_xy, heading_difference

if TYPE_CHECKING:
    from approach.data.gfs import WindProfile
from approach.instructions import Instruction
from approach.sim import storms as storm_cells

_BS_READY = False

TURN_RATE_REF_DEG_S = 2.0  # BlueSky airliner turn rate at the reference speed below
TURN_RATE_REF_TAS_KT = 247.0
RUNWAY_OCCUPANCY_S = 50.0
# Gatwick's departures (stage 3; World.departures, none unless a session gives them). A departure is airborne no sooner
# than these after the last landing and the last departure, and only with the next arrival on the final at least
# DEP_ARRIVAL_CLEAR_S from the threshold, as measured from 37,176 real departures on 106 days (approach.data.
# other_traffic --releases, 7 December 2026): airborne a median 120 s after the landing before (5% of them by 96 s,
# 1% by 77 s), the next arrival then a median 2.1 NM out (5% within 0.7 NM, about 18 s at 140 kt), and a median 141 s
# after the departure before (5% within 57 s). Each waits its turn from the time it really took off.
DEP_AFTER_LANDING_S = 95.0
DEP_AFTER_DEPARTURE_S = 60.0
DEP_ARRIVAL_CLEAR_S = 20.0
# Nor while an aircraft is going around: no departure is airborne within DEP_AFTER_GO_AROUND_S of a go-around starting,
# by when the aircraft going around is climbing away on the missed approach (9 December 2026: before, a departure could
# lift off under a go-around, and in session 6 with a change of runway two did, each losing separation with it).
DEP_AFTER_GO_AROUND_S = 120.0
# (A departure lines up and rolls only when it can be airborne by these rules, so no arrival meets it on the runway:
# the landing before is long clear, and the next arrival is still at least DEP_ARRIVAL_CLEAR_S out when it lifts.)
OTHER_GAP_S = 60.0  # others: a replayed aircraft is shown only between two of its points no further apart than this
# foresight (World.foresight; on, as in every flight before 22 December 2026): the departures' and the other traffic's
# real tracks are known in advance, to the safety check and in the look-ahead's copies. Off, they are known up to now
# only, as a controller sees them on radar: ahead of that each is taken to go on straight at the speed over the ground
# it has, its climb or descent held for PREDICT_HOLD_S and level from there (World.foreseen). On 14 training days that
# is 0.3 to 0.5 NM out after a minute (the median), 1.5 to 1.8 after two and about 10 after five; of 0, 60, 120 and
# 300 s, these holds came closest in height at two minutes and beyond.
PREDICT_HOLD_S = {"traffic": 120.0, "departure": 300.0}
PREDICT_BACK_S = 15.0  # its speed and rate: between where it is and where it was this long before
PREDICT_STEP_S, PREDICT_FOR_S = 15.0, 600.0
PREDICT_LOST_S = 60.0  # an aircraft not seen for this long is no longer there
# seen (World.seen_s, 0; only without foresight): the saved tracks begin where they come near the RMAs and have gaps (on
# 16 days, 40% of the airliners are first saved within 25 NM of Gatwick between 4,000 and 14,000 ft, and one in two has a
# gap of a minute to five), where a controller's radar shows them all along. With it, an aircraft is known for this
# long before its track begins, coming straight in at the speed it then has, and through gaps of up to PREDICT_GAP_S,
# between the points either side: where it is now, never where it goes next. Nothing is scored against it there.
PREDICT_GAP_S = 300.0


# ahead (World.ahead, "straight"; only without foresight): "learnt" reads what comes next from what aircraft in the same
# place, going the same way, did on other days (approach.data.ahead), in place of going straight on. "drawn": the safety
# check the same, but each of the look-ahead's copies has them go as one such aircraft did, taken at random, so that
# trouble shows when it is only likely, and a change has to work for more than one way they may go.


def known(track: list, now: float, seen_s: float = 0.0) -> tuple[list, tuple]:
    """A track of (t, x, y, alt_ft) as it is known at ``now``: its points up to then, with where it is now if a later
    point says so (radar sees it), and its velocity (x, y and height a second). ([], ()) if it is not there now.
    ``seen_s``: known this long before it begins, and through its gaps (see PREDICT_GAP_S)."""
    if seen_s and len(track) >= 2:
        a, b = track[0], next((q for q in track[1:] if q[0] - track[0][0] >= PREDICT_BACK_S), track[-1])
        if a[0] - seen_s <= now < a[0] and OTHER_GAP_S >= b[0] - a[0] > 0:
            v = tuple((b[i] - a[i]) / (b[0] - a[0]) for i in (1, 2, 3))
            return [(now, *(a[i] - v[i - 1] * (a[0] - now) for i in (1, 2, 3)))], v
    gap = PREDICT_GAP_S if seen_s else OTHER_GAP_S
    ts = [p[0] for p in track]
    k = bisect.bisect_right(ts, now)
    if k == 0:
        return [], ()
    past = list(track[:k])

    def between(t: float):
        m = bisect.bisect_right(ts, t)
        if m == 0 or m == len(ts) or ts[m] - ts[m - 1] > gap:
            return None
        a, b = track[m - 1], track[m]
        f = (t - a[0]) / (b[0] - a[0])
        return (t, *(a[i] + (b[i] - a[i]) * f for i in (1, 2, 3)))

    here = between(now)
    if here is not None:
        if here[0] > past[-1][0]:
            past.append(here)
    elif now - past[-1][0] > PREDICT_LOST_S or k < len(ts):  # (not seen lately, or in a gap in its track)
        return [], ()
    here = past[-1]
    back = next((q for q in reversed(past[:-1]) if here[0] - q[0] >= PREDICT_BACK_S), past[0])
    if here[0] - back[0] > PREDICT_BACK_S:
        back = between(here[0] - PREDICT_BACK_S) or back
    dt = here[0] - back[0]
    return past, tuple((here[i] - back[i]) / dt if dt > 0 else 0.0 for i in (1, 2, 3))


def projected(track: list, now: float, hold_s: float, first: list = (), seen_s: float = 0.0) -> list:
    """A track as it is known at ``now`` (known), and from there on projected (foresight): through the places
    ``first`` (x, y, alt_ft), PREDICT_STEP_S apart, where given, and straight on after them. [] if it is not there
    now."""
    past, v = known(track, now, seen_s)
    if not past:
        return []
    here, (vx, vy, vz) = past[-1], v
    if len(first) >= 2:
        for n, q in enumerate(first, 1):
            past.append((here[0] + n * PREDICT_STEP_S, *(float(c) for c in q)))
        a, here = past[-2], past[-1]
        vx, vy, vz = (here[1] - a[1]) / PREDICT_STEP_S, (here[2] - a[2]) / PREDICT_STEP_S, 0.0
    for n in range(1, int((now - here[0] + PREDICT_FOR_S) / PREDICT_STEP_S) + 2):
        d = n * PREDICT_STEP_S
        past.append((here[0] + d, here[1] + vx * d, here[2] + vy * d, max(0.0, here[3] + vz * min(d, hold_s))))
    return past


# departure_control (stage 3, off): a best guess at the departure controller, who keeps a departure's climb clear of
# the arrivals. A departure flies its real track and climb, but is stopped where it is (below SID_ALT_FT, the SIDs'
# first altitude, at no higher than that) while an arrival is within DEP_CLEAR_NM of where it will be in the next
# DEP_CLEAR_LOOK_S and in the way of its climb; once clear it climbs at DEP_CLIMB_FPM back onto its real climb.
# Run against the real arrivals of the eight busiest practice hours, it would have stopped 3 of their 162 real
# departures, 4.6 minutes in all (12 with DEP_CLEAR_NM 4 NM; nearly all of them before an unstopped departure was
# let climb as fast as it really did): it rarely changes what real controllers did.
# departure_levels (off unless APPROACH_DEP_LEVELS is set to 1): it is stopped at a level, the highest whole thousand at
# least 1,000 ft below the lowest those arrivals will be in the next DEP_CLEAR_LOOK_S (coming down as they are, to the
# level they are cleared to at most), but not below SID_ALT_FT, and climbs to it; one already above that level climbs on, unless it was stopped before. Stopped "where it is" it could be stopped at
# the very height of the arrival it was to be kept clear of: all four losses of separation with a departure traced on
# hours flown without foresight (22 December 2026) were with one stopped, three of them within 1,000 ft of the arrival.
SID_ALT_FT, DEP_CLEAR_NM, DEP_CLEAR_LOOK_S, DEP_CLIMB_FPM = 4000.0, 3.0, 60.0, 2000.0
# departures_clear (off): the tower releases a departure only while no arrival that is not on this runway's
# approach is low over its climb-out: from the threshold to DEP_PATH_NM beyond it, within DEP_PATH_HALF_NM of the
# centreline, below DEP_PATH_BELOW_FT (where the departure controller could not stop the departure under it,
# SID_ALT_FT). Traced on the change hours (10 December): an aircraft on the old runway's final when the runway
# changed was vectored at 2,600 ft 6 NM out on the new climb-out, and the first departure was released a second
# after the change and climbed into it, with the rules above all met.
DEP_PATH_NM, DEP_PATH_HALF_NM, DEP_PATH_BELOW_FT = 10.0, 2.5, SID_ALT_FT + 1000.0
# Crews that go round weather by themselves (World.avoid_weather): a crew looks AVOID_AHEAD_S of flying or
# AVOID_AHEAD_NM along its way, whichever is further, for a storm cell (or AVOID_MARGIN_NM from one), and turns
# the least that clears it, in steps of AVOID_STEP_DEG up to AVOID_MOST_DEG, to the side that needs the smaller
# turn; it looks again every AVOID_EVERY_S, and turns back onto its way once that is clear AVOID_BACK times as
# far ahead. Real crews will not fly into a cell: they ask for a heading round it, or take one.
AVOID_AHEAD_S, AVOID_AHEAD_NM, AVOID_MARGIN_NM = 150.0, 8.0, 1.0
AVOID_STEP_DEG, AVOID_MOST_DEG, AVOID_EVERY_S, AVOID_BACK = 10.0, 120.0, 5, 1.5
# A crew holding leaves its hold when a cell will be within AVOID_HOLD_NM of the hold's area (storms.hold_area) in
# the next AVOID_HOLD_S (a racetrack turns it back towards the weather every minute): it flies straight away from
# the cell and says so.
AVOID_HOLD_NM, AVOID_HOLD_S = 1.0, 180.0
CUTOFF_LATE_S = 300.0  # a change of runway with a cutoff closes this long after the cutoff was reckoned to land, whatever
CLOSED_GO_AROUND_NM = 2.0  # an aircraft this near the runway while it is closed (World.closed) goes around
# The longest a turn in a hold takes before the pilot carries on regardless: half a turn at the lowest measured bank
# (15 degrees) and holding speed high up takes about 3 minutes; the turn back towards the inbound leg is a quarter turn.
HOLD_TURN_MAX_S = {"turn_out": 240.0, "turn_in": 150.0}
WIND_CEILING_FT = 45000.0  # the weather model's top-level wind is given to BlueSky up to here
MIN_FINAL_GAP_NM = 2.0  # tower sends the follower around below this
MAX_CAPTURE_TRACK_DEG = 70.0  # steepest track across the localiser the autopilot still captures


# BlueSky's time step. Its own default is 0.05 s; 0.5 s gives the same results on the stage 0 tests and the Storm
# Darragh hour, about ten times faster, and it is used for training and the benchmark alike (same physics in both).
SIM_DT_S = float(os.environ.get("APPROACH_SIM_DT", "0.5"))

PILOT_MODELS = ("bluesky", "measured", "drifting", "drifting_handover")
# How a go-around is flown. "published" (every result before 26 Nov 2026): the published missed approach, straight
# ahead to 3,000 ft, whatever height the aircraft is at, so one sent round from higher (the tower sends a follower round
# when it closes within 2 NM of the aircraft ahead anywhere on the final approach) came down to 3,000 ft towards the
# aircraft ahead of it. "no_descent": the same path, but from above 3,000 ft it levels off at the whole thousand feet
# at or above it (within 200 ft counts as at it), as a crew sent round would never go down into the aircraft ahead.
GO_AROUNDS = ("published", "no_descent")
MISSED_APPROACH_FT = 3000
# How fast a measured pilot descends. "by_height" (every result before 29 Nov 2026): at its place in the measured
# spread for its height, whatever its speed. "by_speed": that rate times how the rate goes with indicated airspeed
# in real descents (approach.data.response, descent.by_speed): across flights the rate follows the airspeed to a
# power of about 1 between 3,500 and 7,000 ft, 1.5 to 11,000 ft and 2 above, about each band's median airspeed
# (207, 227 and 259 kt). So an arrival slowed to 220 kt at 13,000 ft comes down at about 0.72 of the rate "by_height"
# gives it, and one kept at 290 kt at 1.25 of it: you can't go down and slow down. Real arrivals in one-minute
# windows of steady descent lose much the same height per mile at every speed (a median 220 to 250 ft per NM over
# the ground from under 220 kt to over 340 kt), not the same height per minute.
DESCENTS = ("by_height", "by_speed")
# The standard world for tests and live hours from 1 December 2026 (the user's decision): crews that come down and
# slow down as real ones do (below). It is what the test, practice and live commands fly unless told otherwise
# (approach.ai.lookahead, approach.ai.pupil, approach.live.shadow). The simulator's own defaults stay as the old
# world (descent rates by height alone, a slowing rate drawn for each crew), which every result before then was flown
# in, so that those can be flown again as they were (--descents by_height --slowing drawn).
STANDARD_WORLD = {"descents": "by_speed", "slowing": "needed"}
OLD_WORLD = {"descents": "by_height", "slowing": "drawn"}
SPEED_FACTOR_BOUNDS = (0.5, 1.8)
# How a measured pilot slows down on the glide path. "drawn" (every result before 29 Nov 2026): at the one rate drawn
# for it (the slowest tenth 0.32 kt/s while descending; and from 5 NM, a rate from all arrivals' slowing between 5
# and 3 NM, the slowest tenth 0.08 kt/s, though most of those had little speed left to lose). "needed": as hard as it
# needs to be within NEEDED_OVER_KT of its approach speed by STABLE_BY_NM, never slower than its drawn rate and never
# harder than its own limit, drawn from how hard real arrivals 40 kt or more over their approach speed at 5 NM slowed
# from there to 3 NM (approach.data.response, speed.final_slowing_when_fast_kt_s: a median 0.66 kt/s, the slowest
# tenth 0.44). Real crews slow as hard as they have to: of 13,972 arrivals with a 140 kt approach speed, those at 170
# to 180 kt at 7 NM slowed at a median 0.32 kt/s to 3.1 NM, those at 180 to 190 kt at 0.43, at 190 to 200 kt at 0.53
# and at 200 to 215 kt at 0.65, and 1 to 2% of each were more than 25 kt over their approach speed there.
SLOWING = ("drawn", "needed")
# How a measured pilot comes down when it is short of distance. "drawn" (every result so far): at the rate drawn for
# it, as anywhere else (times how the rate goes with its airspeed, with descents="by_speed"), or its expedited rate
# once told to expedite. "needed" (6 December 2026, a trial): a pilot that has been cleared for the approach or told
# to expedite, and whose track meets the final approach line ahead, comes down as fast as it has to so as to meet the
# glide path where it meets the line, never slower than its drawn rate and no faster than its own limit: its place
# in the spread of rates real arrivals reach when they are short of distance (approach.data.response,
# descent.pressed_by_height_ft: a median 1,207 ft/min from 7,000 ft down to 3,500 ft at 194 kt, the quickest tenth
# 1,578; 1,906 and 2,491 from 11,000 ft to 7,000 ft). On the glide path and above it, it comes back down to it as
# fast as that limit allows (it was 400 ft/min more than the path's own rate). Real crews fly about the rate their
# distance asks: on the 46 training days, from 7,000 ft to 3,500 ft, a median 716 ft/min where they had 200 to
# 250 ft of height for each NM still to fly and 1,201 where they had 350 to 400 ft, at 195 to 205 kt either way.
# A drawn rate that goes with the square of the airspeed gives a crew slowed to 190 kt about 750 ft/min however short
# of distance it is: it cannot slow down and get down at once, which a short way onto the final approach asks for.
PRESSED = ("drawn", "needed")
STACK_LEFT_S = 0.0  # off (0). At 120 it cost more than it gave on the hard hours of 6 December (the third round): an aircraft
# taken out of a hold then counts as at that stack for two minutes more (AircraftView.left), with stack_seen
PRESSED_BOUNDS = (700.0, 3000.0)  # ft/min
PRESSED_UNDER_FT = 200.0  # "needed": it aims to meet the line this much under the glide path, to take the path from below
PRESSED_BY_NM = 5.0  # only where its track meets the line this far out or further,
PRESSED_WITHIN_S = 900.0  # and within this long
NEEDED_OVER_KT = 10.0
STABLE_BY_NM = 3.3  # just before 1,000 ft above the runway on a 3 degree glide path (3.1 NM)
FINAL_CAP_BOUNDS = (0.3, 1.2)  # kt/s
# "drifting": measured pilots whose place in the spread of descent rates wanders as real crews' does. Measured from the
# height real arrivals lose over 60 s windows within their descents, on 12 training days (5,965 descents of 2 minutes
# or more; approach.data.response, 25 Nov 2026): the correlation of a crew's place (normal scores) between windows 60,
# 120, 240 and 360 s apart is 0.52, 0.24, 0.10 and 0.12, against 1 for a "measured" pilot, which keeps its place for
# the whole flight. A place that drifts back to the middle with a time constant of 50 s, plus a lasting part (7% of the
# spread) for the crew's own habit, fits all six within 0.02. So of the slowest fifth, 39% are still in the slowest
# fifth 2 minutes later, not all of them.
# "drifting_handover": drifting pilots that start where their real crews were at handover. 82% of real arrivals handed
# over at FL120 or above are already descending (a median 1,408 ft/min), and how fast tells a controller a lot: on the
# training days, 9% of those handed over level on the approach side more than 8 NM off the final approach line were
# brought straight in, against 26% at 1,000 to 1,500 ft/min and 53% faster than 2,000 (approach.data.arrivals'
# handover state, 25 Nov 2026). A simulated pilot used to start level, at a place in the spread drawn independently of
# its real crew's. This one starts at the place in the usual spread at its height that its real crew's rate puts it,
# then drifts as the others do. It still starts level, and descends once the controller clears it lower: the level the
# real crew was cleared to before handover isn't known, and starting it down to the stacks' lowest level (FL70) brought
# arrivals down into a stack's holders before the planner had given them its own level (session 33 of the 48 training
# sessions: 5 losses of separation, and the stack locked up).
DRIFT_TAU_S = 50.0
DRIFT_LASTING = 0.07
DRIFT_EVERY_S = 5.0  # how often a drifting pilot's place moves
_NORMAL = NormalDist()
FPM_TO_MS = 0.00508
REAL_DIR = Path(__file__).resolve().parents[2] / "data" / "real"
# Physical bounds on each measured quantity, for the tails beyond the 10th and 90th percentiles.
_BOUNDS = {"bank_deg": (15.0, 26.0), "descent_fpm": (400.0, 1800.0), "decel_kt_s": (0.2, 1.2),
           "decel_desc_kt_s": (0.15, 1.0), "accel_kt_s": (0.15, 1.0)}
FINAL_SLOWING_BOUNDS = (0.05, 1.2)  # kt/s
# Measured pilots descend at a rate that depends on height, as real arrivals do (approach.data.response,
# descent.by_height_ft: a median 783 ft/min between 3,500 and 7,000 ft, 1,010 between 7,000 and 11,000 and 1,287
# above, the fastest tenth near 2,000 high up). Each pilot keeps its place in the spread at every height. Before
# 16 November 2026 a pilot descended at one rate, drawn from the 3,500 to 11,000 ft measurements, at every height.
DESCENT_BY_HEIGHT_BOUNDS = (400.0, 2500.0)
HANDOVER_DESCENT_FPM = 300.0  # "drifting_handover": a real rate at handover this fast or faster is a descent
EXPEDITE_DONE_FT = 200.0  # an expedited descent ends this close above the cleared level
APPROACH_SPEED_FROM_NM = {"bluesky": 4.0, "measured": 5.0, "drifting": 5.0, "drifting_handover": 5.0}  # real pilots slow to their approach speed from about 5 NM
# Degrees of bank per degree of heading still to turn, up to the pilot's limit. Measured on a 5 s grid as the real
# turns are, simulated turns of 20, 35, 60 and 120 degrees then bank 14, 19, 22.5 and 23 degrees; real ones of
# 15-25, 25-45, 45-90 and over 90 degrees bank 13.6, 19.3, 22.4 and 23.7.
BANK_PER_DEG = 1.2
MIN_BANK_DEG = 3.0


@functools.lru_cache(maxsize=None)
def response_quantiles(airport_icao: str) -> dict[str, dict[str, float]]:
    """The measured quantiles each pilot is drawn from (approach.data.response)."""
    r = json.loads((REAL_DIR / airport_icao.lower() / "response.json").read_text())
    return {"bank_deg": r["turns"]["bank_deg"], "descent_fpm": r["descent"]["rate_fpm"],
            "decel_kt_s": r["speed"]["decel_level_kt_s"], "decel_desc_kt_s": r["speed"]["decel_descending_kt_s"],
            "accel_kt_s": r["speed"]["accel_kt_s"]}


@functools.lru_cache(maxsize=None)
def descent_by_height(airport_icao: str) -> tuple[tuple[float, dict[str, float]], ...]:
    """The measured descent rates by height band: (the band's middle in ft, its quantiles), lowest first; empty if
    the airport's measurements have none."""
    r = json.loads((REAL_DIR / airport_icao.lower() / "response.json").read_text())
    bands = []
    for key, q in r["descent"].get("by_height_ft", {}).items():
        lo, hi = (float(x) for x in key.split("-"))
        bands.append(((lo + hi) / 2.0, q))
    return tuple(sorted(bands, key=lambda b: b[0]))


# Which measure of "short of distance" an expedited descent is drawn from. "short" (every result so far): higher than
# 300 ft for every NM still to fly, wherever the aircraft is; between 3,500 and 7,000 ft most of those are already on
# the final approach, and the rates are no faster than usual. "far" (5 December 2026, a trial): higher than 320 ft for
# every NM, with 16 NM or more still to fly, each flight's rate brought to the band's usual airspeed
# (approach.data.response, short_far_by_height_ft): a median 881 ft/min between 3,500 and 7,000 ft where "short"
# gives 734, the quickest tenth 1,457 where it gives 1,088; about the same higher up. Set for the whole process by
# the environment variable APPROACH_EXPEDITES while it is a trial (the world, the safety check's model of the
# crews, the look-ahead's copies and the planner's estimate all read it here).
EXPEDITES = ("short", "far")
EXPEDITE_MEASURE = os.environ.get("APPROACH_EXPEDITES", "short")
if EXPEDITE_MEASURE not in EXPEDITES:
    raise ValueError(f"APPROACH_EXPEDITES must be one of {EXPEDITES}")


@functools.lru_cache(maxsize=None)
def expedite_by_height(airport_icao: str) -> tuple[tuple[float, dict[str, float]], ...]:
    """How fast real arrivals descend in each height band while short of distance (approach.data.response,
    short_by_height_ft, or short_far_by_height_ft with EXPEDITE_MEASURE "far"), lowest first, in the same bands as
    descent_by_height; empty if not measured."""
    r = json.loads((REAL_DIR / airport_icao.lower() / "response.json").read_text())
    bands = []
    far = EXPEDITE_MEASURE == "far"
    for key, q in r["descent"].get("short_far_by_height_ft" if far else "short_by_height_ft", {}).items():
        lo, hi = (float(x) for x in key.split("-"))
        bands.append(((lo + hi) / 2.0, q.get("at_usual_speed_fpm", q) if far else q))
    return tuple(sorted(bands, key=lambda b: b[0]))


@functools.lru_cache(maxsize=None)
def pressed_by_height(airport_icao: str) -> tuple[tuple[float, dict[str, float]], ...]:
    """pressed="needed": how fast real arrivals short of distance come down through each height band
    (approach.data.response, descent.pressed_by_height_ft), lowest first; empty if not measured."""
    r = json.loads((REAL_DIR / airport_icao.lower() / "response.json").read_text())
    bands = []
    for key, q in r["descent"].get("pressed_by_height_ft", {}).items():
        if isinstance(q, dict) and "p50" in q:
            lo, hi = (float(x) for x in key.split("-"))
            bands.append(((lo + hi) / 2.0, {k: v for k, v in q.items() if k.startswith("p")}))
    return tuple(sorted(bands, key=lambda b: b[0]))


@functools.lru_cache(maxsize=4096)
def pressed_profile(airport_icao: str, u: float) -> tuple[float, ...]:
    """pressed="needed": a pilot's limit in each of descent_by_height's bands when it has to come down: at the same
    cumulative probability u as its usual rate, from the rates real arrivals short of distance reach; never under
    its expedited rate. In a band above those measured (arrivals are handed over below 15,000 ft, so few are seen
    coming into the highest from its top): its expedited rate there, and no slower than in the band below."""
    limit, out = dict(pressed_by_height(airport_icao)), []
    for (mid, _), e in zip(descent_by_height(airport_icao), expedite_profile(airport_icao, u)):
        # (a band above those measured: no slower than in the band below it)
        out.append(max(e, draw(limit[mid], u, PRESSED_BOUNDS)) if mid in limit else max([e] + out[-1:]))
    return tuple(out)


@functools.lru_cache(maxsize=None)
def descent_by_speed(airport_icao: str) -> tuple[tuple[float, float, float], ...]:
    """How the descent rate goes with indicated airspeed in each height band (approach.data.response,
    descent.by_speed): (the band's middle in ft, its median airspeed in kt, the power), lowest first, in the same
    bands as descent_by_height; empty if not measured."""
    r = json.loads((REAL_DIR / airport_icao.lower() / "response.json").read_text())
    bands = []
    for key, q in r["descent"].get("by_speed", {}).get("by_height_ft", {}).items():
        lo, hi = (float(x) for x in key.split("-"))
        if "power" in q:
            bands.append(((lo + hi) / 2.0, float(q["cas_kt"]), float(q["power"])))
    return tuple(sorted(bands, key=lambda b: b[0]))


def speed_factor(airport_icao: str, alt_ft: float, cas_kt: float) -> float:
    """descents="by_speed": how much faster or slower than its rate for its height an aircraft descends at this
    indicated airspeed (linear between the bands' middles and level beyond them, as the rates are; within
    SPEED_FACTOR_BOUNDS). 1 where it hasn't been measured."""
    bands = descent_by_speed(airport_icao)
    if not bands or cas_kt <= 0:
        return 1.0
    fs = [(cas_kt / cas) ** power for _, cas, power in bands]
    mids = [m for m, _, _ in bands]
    f = fs[-1]
    if alt_ft <= mids[0]:
        f = fs[0]
    else:
        for k in range(len(mids) - 1):
            if alt_ft <= mids[k + 1]:
                f = fs[k] + (alt_ft - mids[k]) / (mids[k + 1] - mids[k]) * (fs[k + 1] - fs[k])
                break
    return min(max(f, SPEED_FACTOR_BOUNDS[0]), SPEED_FACTOR_BOUNDS[1])


@functools.lru_cache(maxsize=None)
def final_cap_quantiles(airport_icao: str) -> dict[str, float]:
    """slowing="needed": how hard real arrivals slow on final when they have to (approach.data.response,
    speed.final_slowing_when_fast_kt_s); empty if not measured."""
    r = json.loads((REAL_DIR / airport_icao.lower() / "response.json").read_text())
    q = r["speed"].get("final_slowing_when_fast_kt_s", {})
    return {k: v for k, v in q.items() if k.startswith("p")}


def expedite_profile(airport_icao: str, u: float) -> tuple[float, ...]:
    """A pilot's rate in each height band once told to expedite its descent: at the same cumulative probability u
    as its usual rate, from the rates real arrivals reach when short of distance, and never slower than its usual
    rate (low down, where they are slowing down too, real arrivals short of distance descend no faster)."""
    usual = descent_profile(airport_icao, u)
    short = expedite_by_height(airport_icao)
    if len(short) != len(usual):
        return usual
    return tuple(max(a, draw(q, u, DESCENT_BY_HEIGHT_BOUNDS)) for a, (_, q) in zip(usual, short))


def descent_profile(airport_icao: str, u: float) -> tuple[float, ...]:
    """A pilot's descent rate (ft/min) at the middle of each height band, at cumulative probability u in every band:
    a pilot who descends fast high up descends fast lower down too."""
    return tuple(draw(q, u, DESCENT_BY_HEIGHT_BOUNDS) for _, q in descent_by_height(airport_icao))


@functools.lru_cache(maxsize=4096)
def profiles_at(airport_icao: str, u: float) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """A pilot's usual and expedited descent profiles at cumulative probability u (cached: drifting pilots move)."""
    return descent_profile(airport_icao, u), expedite_profile(airport_icao, u)


def drift_start(u: float, rng: random.Random) -> tuple[float, float]:
    """A drifting pilot's two parts at a first place u in the spread: the lasting part (the crew's habit) and the part
    that drifts, as normal scores, drawn so that together they put it at u."""
    z = _NORMAL.inv_cdf(min(max(u, 1e-6), 1 - 1e-6))
    lasting = math.sqrt(DRIFT_LASTING) * z + math.sqrt(1.0 - DRIFT_LASTING) * rng.gauss(0.0, 1.0)
    drifting = (z - math.sqrt(DRIFT_LASTING) * lasting) / math.sqrt(1.0 - DRIFT_LASTING)
    return lasting, drifting


def place_of(airport_icao: str, rate_fpm: float, alt_ft: float) -> float:
    """The place u in the usual spread of descent rates at a height (descent_profile) of a pilot descending at
    rate_fpm there: the inverse of descent_rate_at(descent_profile(u)), clipped to [0.005, 0.995]."""
    lo, hi = 0.005, 0.995
    for _ in range(30):
        mid = (lo + hi) / 2.0
        if descent_rate_at(airport_icao, descent_profile(airport_icao, mid), alt_ft) < rate_fpm:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def drift_step(lasting: float, drifting: float, dt: float, rng: random.Random) -> tuple[float, float]:
    """The drifting part dt seconds on (back towards the middle with time constant DRIFT_TAU_S, the spread kept), and
    the pilot's place in the spread then."""
    a = math.exp(-dt / DRIFT_TAU_S)
    drifting = a * drifting + math.sqrt(1.0 - a * a) * rng.gauss(0.0, 1.0)
    return drifting, _NORMAL.cdf(math.sqrt(DRIFT_LASTING) * lasting + math.sqrt(1.0 - DRIFT_LASTING) * drifting)


def descent_rate_at(airport_icao: str, profile: tuple[float, ...], alt_ft: float) -> float:
    """The rate at a height, linear between the bands' middles and level beyond them."""
    mids = [m for m, _ in descent_by_height(airport_icao)]
    if alt_ft <= mids[0]:
        return profile[0]
    for k in range(len(mids) - 1):
        if alt_ft <= mids[k + 1]:
            f = (alt_ft - mids[k]) / (mids[k + 1] - mids[k])
            return profile[k] + f * (profile[k + 1] - profile[k])
    return profile[-1]


@functools.lru_cache(maxsize=None)
def final_slowing_quantiles(airport_icao: str) -> dict[int, dict[str, float]]:
    """How fast pilots slow to their approach speed on final, by approach speed (approach.data.response)."""
    r = json.loads((REAL_DIR / airport_icao.lower() / "response.json").read_text())
    table = r["speed"].get("final_slowing_5_to_3_nm_kt_s", {})
    return {int(k): v for k, v in table.items() if k.isdigit()}


def draw(quantiles: dict[str, float], u: float, bounds: tuple[float, float]) -> float:
    """A value at cumulative probability u from the 10th-90th percentiles, linear between them and out to the
    bounds in the tails."""
    qs = [0.1, 0.25, 0.5, 0.75, 0.9]
    vs = [quantiles[f"p{int(q * 100)}"] for q in qs]
    lo = max(bounds[0], vs[0] - (vs[1] - vs[0]) * 0.1 / 0.15)
    hi = min(bounds[1], vs[-1] + (vs[-1] - vs[-2]) * 0.1 / 0.15)
    xs, ys = [0.0] + qs + [1.0], [lo] + vs + [hi]
    for k in range(len(xs) - 1):
        if u <= xs[k + 1]:
            f = (u - xs[k]) / (xs[k + 1] - xs[k])
            return ys[k] + f * (ys[k + 1] - ys[k])
    return hi


def _bluesky(sim_dt: float = SIM_DT_S):
    """Start BlueSky once per process (headless), or reset it for a new session, with the given time step."""
    global _BS_READY
    import bluesky as bs

    with contextlib.redirect_stdout(io.StringIO()):
        if not _BS_READY:
            bs.init(mode="sim", detached=True)
            _BS_READY = True
        bs.settings.simdt = sim_dt  # reset() reads it
        bs.sim.reset()
        from bluesky.core import simtime

        simtime.setdt(sim_dt)
        bs.sim.simdt = sim_dt
    return bs


@dataclass
class AircraftView:
    """What a controller (and the safety check) can see about one aircraft."""

    cs: str
    actype: str
    wake: str
    x: float
    y: float
    alt_ft: float
    cas_kt: float
    gs_kt: float
    tas_kt: float
    hdg: float  # true
    trk: float  # true track over the ground (differs from the heading in wind)
    wind_e_kt: float  # wind at the aircraft, towards the east
    wind_n_kt: float  # wind at the aircraft, towards the north
    vs_fpm: float
    phase: str  # vectoring, established, go_around
    cleared: str | None
    along: float  # NM from the active threshold along the extended centreline
    lateral: float  # NM right (+) or left (-) of the extended centreline
    released_t: float
    target_hdg: float
    target_alt: float
    target_spd: float
    loc: bool
    gs: bool
    expedite: bool = False  # told to expedite its descent, until it reaches its cleared level
    fix: str | None = None  # the fix it is holding at, has been told to hold at, or is going direct to
    left: str | None = None  # the fix whose hold it was taken out of within the last STACK_LEFT_S
    emergency: bool = False  # squawking 7700: it has declared an emergency (World.declare_emergency)
    in_cell: bool = False  # inside a storm cell now (World.storms; approach.sim.storms)
    around: bool = False  # its crew is flying a heading of its own round weather (World.avoid_weather): target_hdg is that


@dataclass
class Pilot:
    cs: str
    actype: str
    released_t: float
    target_hdg: float
    target_alt: float
    target_spd: float
    phase: str = "vectoring"
    cleared: str | None = None
    loc: bool = False
    gs: bool = False
    direct_fix: str | None = None
    hold_fix: str | None = None
    left_fix: str | None = None  # the fix whose hold it was last taken out of, and when
    left_t: float = -1e9
    hold_state: str = ""  # to_fix, turn_out, outbound, turn_in, inbound
    hold_t: float = 0.0
    pending: list[tuple[float, Instruction]] = field(default_factory=list)
    stable_checked: bool = False
    go_around_stage: int = 0
    reason: str = ""
    # How this pilot flies ("measured" pilots only; "bluesky" pilots leave it to BlueSky)
    bank_deg: float = 25.0
    descent_fpm: float = 1500.0  # the rate now (with descent_profile, at the aircraft's height)
    descent_profile: tuple[float, ...] = ()  # its rate at the middle of each measured height band
    descent_u: float = 0.5  # where its usual rate lies in the measured spread (its expedited rate lies there too)
    expedite_profile: tuple[float, ...] = ()  # its rate in each band once told to expedite
    drift_lasting: float = 0.0  # "drifting" pilots: the lasting part of its place in the spread (normal score)
    drift_z: float = 0.0  # ... and the part that drifts
    drift_t: float = 0.0  # ... last moved at this time
    expedite: bool = False  # expediting its descent now
    expedite_told: bool = False  # told to expedite (controllers plan with it at once, as with a new level)
    emergency_t: float | None = None  # when it declared an emergency (squawk 7700), if it has
    around: float | None = None  # avoid_weather: the heading its crew is flying round weather (None: flying as told)
    around_side: float = 0.0  # ... and to which side of its way (+1 right, -1 left)
    decel_kt_s: float = 0.0
    decel_desc_kt_s: float = 0.0
    accel_kt_s: float = 0.0
    final_slowing_kt_s: float = 0.0  # from 160 kt to its approach speed, on final
    final_cap_kt_s: float = 0.0  # slowing="needed": the hardest it slows on the glide path
    spd_goal: float | None = None  # the speed it is changing to, at its own rate
    spd_set: float | None = None  # the speed currently set in the autopilot on the way there

    @property
    def wake(self) -> str:
        return wake.category(self.actype)

    @property
    def approach_speed(self) -> int:
        return wake.approach_speed(self.actype)



def _remember_last_wind(field) -> None:
    """BlueSky asks its wind field for the wind at the aircraft three times in every update, and two of the three
    are the question it has just asked, word for word (the same places and heights: the aircraft have not moved in
    between). The last question and its answer are kept, and the same question again is answered from them: the
    answers are the same to the last bit, and the look-ups, a quarter of the simulator's time, come down by about
    two thirds. Called each time the field is built (set_wind), so nothing is remembered across fields."""
    import numpy as np

    # BlueSky keeps its wind field behind a proxy that holds the field's methods as its own attributes, and reaches
    # the look-up through the proxy's: so the remembering look-up is put there, and on the field itself.
    ref = vars(field).get("_refobj", field)
    if getattr(ref, "_ask_wind", None) is None:
        ref._ask_wind = type(ref).getdata.__get__(ref)  # BlueSky's own look-up, kept the first time round
    last = [None, None]

    def getdata(lat, lon, alt=0.0):
        key = (np.asarray(lat, dtype=float).tobytes(), np.asarray(lon, dtype=float).tobytes(),
               np.asarray(alt, dtype=float).tobytes())
        if key != last[0]:
            last[0], last[1] = key, ref._ask_wind(lat, lon, alt)
        return tuple(np.array(v, copy=True) for v in last[1])  # (a copy: a caller may change what it is given)

    ref.getdata = getdata
    if ref is not field:
        vars(field)["getdata"] = getdata


class World:
    foresight = True  # (see PREDICT_HOLD_S)
    ahead = "straight"  # or "learnt" or "drawn" (see PREDICT_HOLD_S)
    seen_s = 0.0  # (see PREDICT_GAP_S)

    def __init__(self, airport: Airport, runway: str, seed: int = 1, pilot_delay_s: tuple[float, float] = (3.0, 6.0),
                 wind: "WindProfile | None" = None, sim_dt: float | None = None, pilots: str = "bluesky",
                 go_arounds: str = "published", descents: str = "by_height", slowing: str = "drawn",
                 pressed: str = "drawn"):
        if pilots not in PILOT_MODELS:
            raise ValueError(f"pilots must be one of {PILOT_MODELS}")
        if go_arounds not in GO_AROUNDS:
            raise ValueError(f"go_arounds must be one of {GO_AROUNDS}")
        if descents not in DESCENTS:
            raise ValueError(f"descents must be one of {DESCENTS}")
        if slowing not in SLOWING:
            raise ValueError(f"slowing must be one of {SLOWING}")
        if pressed not in PRESSED:
            raise ValueError(f"pressed must be one of {PRESSED}")
        self.go_arounds = go_arounds
        self.descents = descents
        self.slowing = slowing
        self.pressed = pressed
        self.closed: list[dict] = []  # spells with the runway closed (runway_closed); none unless a session sets them
        # Gatwick's departures (stage 3): each {"cs", "ready_s" (the session's second it really took off), "track"
        # [(seconds after take-off, x, y, alt_ft)], "gone_s" (when it took off here; None while it waits)}; none
        # unless a session gives them (_departures_tick)
        self.departures: list[dict] = []
        # others (stage 3, off): the other real traffic near Gatwick, replayed along its real tracks at its real
        # times (approach.data.other_traffic.others_for): each {"cs", "track": [(t, x, y, alt_ft)]}. It does not
        # answer to the controller: it is where it really was.
        self.others: list[dict] = []
        self.foresight = os.environ.get("APPROACH_FORESIGHT", "1") != "0"  # (see PREDICT_HOLD_S)
        self.ahead = os.environ.get("APPROACH_AHEAD") or "straight"
        self.seen_s = float(os.environ.get("APPROACH_SEEN_S") or 0.0)
        self.departure_levels = os.environ.get("APPROACH_DEP_LEVELS", "") == "1"  # (see SID_ALT_FT)
        self.last_departure_t = -1e9
        self.departure_control = False  # (see SID_ALT_FT)
        self.departures_clear = False  # (see DEP_PATH_NM)
        self.storms: list[dict] = []  # storm cells drifting across the sector (approach.sim.storms); none unless a session sets them
        # avoid_weather: crews turn away from a storm cell by themselves (see AVOID_AHEAD_S); off, they fly into one
        # if they are told to, or if it drifts over their way (every result before 6 December 2026, evening)
        self.avoid_weather = False
        # handover_clear (with avoid_weather; off unless set): an arrival whose way ahead runs into a storm cell when
        # it is handed over is handed over already flying the heading its crew would take round it, as if the crew
        # had been going round it before the boundary, not still turning from its handover heading. On 100 fresh
        # storm hours (17 December 2026) every cell entry was an arrival handed over under two miles from a drifting
        # cell and inside it within 32 seconds, still turning (the user's decision: hand over clear of cells).
        self.handover_clear = False
        self._clear_pending: set[str] = set()
        self.deviations = 0  # how many times a crew has turned off its way for weather
        self._wanted: dict[str, float] = {}  # avoid_weather: the heading each crew would be flying but for weather
        self._seen: dict[str, AircraftView] = {}  # ... and where each aircraft is, this second
        self._weather_said: list[dict] = []
        self.cap_rng = random.Random(seed * 15485863 + 7)  # its own, so the other draws stay as they were
        self.bs = _bluesky(sim_dt or SIM_DT_S)
        from bluesky import stack

        self.stack = stack.stack
        self.airport = airport
        self.runway = airport.runways[runway]
        self.rng = random.Random(seed)
        self.pilot_model = pilots
        self.measured = pilots in ("measured", "drifting", "drifting_handover")  # pilots who fly like real arrivals
        self.drifting = pilots in ("drifting", "drifting_handover")
        # Their own generator, so measured pilots leave the response delays exactly as they were.
        self.pilot_rng = random.Random(seed * 7919 + 17)
        self.drift_rng = random.Random(seed * 104729 + 31)  # its own too, so the other draws stay as they were
        self.pilot_delay_s = pilot_delay_s
        self.pilots: dict[str, Pilot] = {}
        # What a controller saw of each aircraft handed over descending: the place in the usual spread at its height
        # that its rate then puts it at, and when (any measured pilots; approach.ai.lookahead's known copies use it).
        self.handover_seen: dict[str, tuple[float, float]] = {}
        self._last_hdg: dict[str, float] = {}
        self.t = 0.0
        self.last_landing_t = -1e9
        self.last_go_around_t = -1e9  # (stage 3: departures wait DEP_AFTER_GO_AROUND_S after a go-around starts)
        self.steps_per_second = max(1, round(1.0 / self.bs.sim.simdt))
        self.wind = wind
        if wind is not None:
            self.set_wind(wind)

    def set_wind(self, wind: "WindProfile") -> None:
        """Give BlueSky the weather model's wind on its grid, at every height level."""
        import numpy as np

        lat, lon = np.meshgrid(np.array(wind.lats), np.array(wind.lons), indexing="ij")  # south-north, west-east
        # The weather model's top level (about 13,400 ft) again high up: BlueSky has no wind above its top level,
        # so aircraft handed over at FL150 flew in calm air and met the full wind lower down (one, turning outbound
        # in a hold in calm air, then crabbed into the wind below). Above the top the wind stays as it is there,
        # as WindProfile.uv has it.
        top = max(WIND_CEILING_FT, wind.heights_ft[-1] + 1000.0)
        veast = np.array([np.array(g).ravel() for g in wind.u_kt + wind.u_kt[-1:]]) / KT_PER_MS  # (levels, points), m/s
        vnorth = np.array([np.array(g).ravel() for g in wind.v_kt + wind.v_kt[-1:]]) / KT_PER_MS
        alt_m = np.array(list(wind.heights_ft) + [top]) / FT_PER_M
        self.bs.traf.wind.clear()
        self.bs.traf.wind.addpointvne(lat.ravel(), lon.ravel(), vnorth, veast, alt_m)
        if self.bs.traf.wind.fe is None:
            raise RuntimeError("BlueSky could not build the wind field from the weather grid")
        _remember_last_wind(self.bs.traf.wind)
        self.wind = wind

    # ---- traffic -----------------------------------------------------------------
    def spawn(self, cs: str, actype: str, lat: float, lon: float, hdg_true: float, alt_ft: float, cas_kt: float,
              vs_fpm: float | None = None) -> None:
        """A new aircraft; ``vs_fpm`` is its real vertical rate at handover, if known (used by "drifting_handover"
        pilots only)."""
        if cs in self.pilots:
            # BlueSky keeps the aircraft already flying and the new pilot would take it over (once, a holding
            # aircraft lost its hold and flew off 139 NM): two aircraft in the air need two names.
            raise ValueError(f"{cs} is already in the air")
        self.stack(f"CRE {cs} {actype} {lat:.6f} {lon:.6f} {hdg_true:.1f} {alt_ft:.0f} {cas_kt:.0f}")
        self.bs.sim.step()  # process the command so the aircraft exists
        p = Pilot(cs, actype, self.t, hdg_true, alt_ft, cas_kt)
        if self.measured:
            q = response_quantiles(self.airport.icao)
            for name in _BOUNDS:
                u = self.pilot_rng.random()
                setattr(p, name, draw(q[name], u, _BOUNDS[name]))
                if name == "descent_fpm" and descent_by_height(self.airport.icao):
                    p.descent_u = u
                    p.descent_profile = descent_profile(self.airport.icao, u)
                    p.expedite_profile = expedite_profile(self.airport.icao, u)
                    p.descent_fpm = descent_rate_at(self.airport.icao, p.descent_profile, alt_ft)
                    if vs_fpm is not None and -vs_fpm >= HANDOVER_DESCENT_FPM:
                        seen = -vs_fpm / self._speed_factor(alt_ft, cas_kt)  # its rate at the usual speed there
                        self.handover_seen[cs] = (place_of(self.airport.icao, seen, alt_ft), self.t)
                    if self.pilot_model == "drifting_handover" and cs in self.handover_seen:
                        u = self.handover_seen[cs][0]
                        p.descent_u = u
                        p.descent_profile = descent_profile(self.airport.icao, u)
                        p.expedite_profile = expedite_profile(self.airport.icao, u)
                        p.descent_fpm = descent_rate_at(self.airport.icao, p.descent_profile, alt_ft)
                    if self.drifting:
                        p.drift_lasting, p.drift_z = drift_start(p.descent_u, self.drift_rng)
                        p.drift_t = self.t
            table = final_slowing_quantiles(self.airport.icao)
            if table:
                nearest = min(table, key=lambda k: abs(k - p.approach_speed))
                p.final_slowing_kt_s = draw(table[nearest], self.pilot_rng.random(), FINAL_SLOWING_BOUNDS)
            cap = final_cap_quantiles(self.airport.icao) if self.slowing == "needed" else {}
            if cap:
                p.final_cap_kt_s = draw(cap, self.cap_rng.random(), FINAL_CAP_BOUNDS)
            i = self._idx(cs)
            if i >= 0:
                self.bs.traf.ap.bankdef[i] = math.radians(p.bank_deg)
                self.bs.traf.ap.vsdef[i] = p.descent_fpm * FPM_TO_MS
            p.spd_set = cas_kt
        self.pilots[cs] = p
        self._wanted[cs] = hdg_true % 360.0  # (avoid_weather: until it is told anything, the heading it came on)
        if self.avoid_weather and self.storms and getattr(self, "handover_clear", False):
            self._clear_pending.add(cs)  # (handover_clear: put on its way round any cell at its first look)

    CREW_FIELDS = tuple(_BOUNDS) + ("descent_u", "descent_profile", "expedite_profile", "drift_lasting", "drift_z",
                                    "final_slowing_kt_s", "final_cap_kt_s")

    def carry_on(self, p: Pilot, kept: dict) -> None:
        """A change of runway flown on with every aircraft as it was (fly change_carry), for a pilot just handed over
        again where it is: it keeps its crew (``crew``: the rates drawn for it), the time it was first handed over
        and the stack it last left (``released_t``, ``left_fix``, ``left_t``, on the new clock), and what it had been
        told (``told``: heading, altitude, speed, direct, hold with ``hold_state`` and ``hold_t``, expedite),
        carried out at once through _apply, as the instructions were. An aircraft cleared for the old runway's
        approach comes with no ``told``: it is on its track at its level, as on any handover."""
        for k, v in (kept.get("crew") or {}).items():
            setattr(p, k, v)
        i = self._idx(p.cs)
        if i >= 0 and kept.get("crew"):
            self.bs.traf.ap.bankdef[i] = math.radians(p.bank_deg)
            self.bs.traf.ap.vsdef[i] = p.descent_fpm * FPM_TO_MS
        p.released_t = float(kept.get("released_t", p.released_t))
        p.left_fix, p.left_t = kept.get("left_fix"), float(kept.get("left_t", -1e9))
        told = kept.get("told") or {}
        for kind in ("speed", "altitude", "heading", "direct", "hold"):
            value = told.get(kind)
            if value is None:
                continue
            if kind == "heading":
                p.target_hdg = float(value)
            elif kind == "altitude":
                p.target_alt = float(value)
            elif kind == "speed":
                p.target_spd = float(value)
            self._apply(p, Instruction(p.cs, kind, value))
        if told.get("hold") is not None:
            p.hold_state, p.hold_t = told.get("hold_state", "to_fix"), float(told.get("hold_t", self.t))
        if told.get("expedite") and p.expedite_profile:
            p.expedite = p.expedite_told = True

    def remove(self, cs: str) -> None:
        self.stack(f"DEL {cs}")
        self.pilots.pop(cs, None)

    def instruct(self, instr: Instruction) -> None:
        """Queue an instruction; the pilot acts on it after a short delay."""
        pilot = self.pilots.get(instr.callsign)
        if pilot is None:
            return
        delay = self.rng.uniform(*self.pilot_delay_s)
        # A pilot acts on instructions in the order they were given, so one sent with (or just after)
        # another is never carried out before it.
        due = max([self.t + delay] + [tt for tt, _ in pilot.pending])
        pilot.pending.append((due, instr))
        # Controllers and the safety check plan with the newest instruction straight away.
        if instr.kind == "heading":
            pilot.target_hdg = float(instr.value)
        elif instr.kind == "altitude":
            pilot.target_alt = float(instr.value)
        elif instr.kind == "speed":
            pilot.target_spd = float(instr.value)
        elif instr.kind == "expedite":
            pilot.expedite_told = True

    # ---- state -------------------------------------------------------------------
    def _idx(self, cs: str) -> int:
        return self.bs.traf.id2idx(cs)

    def views(self) -> list[AircraftView]:
        traf = self.bs.traf
        out = []
        for cs, p in self.pilots.items():
            i = self._idx(cs)
            if i < 0:
                continue
            x, y = self.airport.grid.to_xy(float(traf.lat[i]), float(traf.lon[i]))
            we = float(traf.windeast[i]) * KT_PER_MS if len(traf.windeast) > i else 0.0
            wn = float(traf.windnorth[i]) * KT_PER_MS if len(traf.windnorth) > i else 0.0
            along, lateral = self.airport.runway_frame(self.runway.name, x, y)
            out.append(AircraftView(
                cs=cs, actype=p.actype, wake=p.wake, x=x, y=y,
                alt_ft=float(traf.alt[i]) * FT_PER_M, cas_kt=float(traf.cas[i]) * KT_PER_MS,
                gs_kt=float(traf.gs[i]) * KT_PER_MS, tas_kt=float(traf.tas[i]) * KT_PER_MS,
                hdg=float(traf.hdg[i]) % 360.0, trk=float(traf.trk[i]) % 360.0, wind_e_kt=we, wind_n_kt=wn,
                vs_fpm=float(traf.vs[i]) * FT_PER_M * 60.0,
                phase="holding" if p.hold_fix and p.hold_state != "to_fix" else p.phase,
                cleared=p.cleared, along=along, lateral=lateral, released_t=p.released_t,
                target_hdg=p.target_hdg if p.around is None else p.around, target_alt=p.target_alt,
                target_spd=p.target_spd, loc=p.loc, gs=p.gs, around=p.around is not None,
                expedite=p.expedite_told, fix=p.hold_fix or p.direct_fix,
                left=p.left_fix if self.t - p.left_t < STACK_LEFT_S else None,
                emergency=p.emergency_t is not None,
                in_cell=bool(self.storms) and storm_cells.inside(self.storms, x, y, self.t),
            ))
        return out

    def runway_closed(self, t: float | None = None) -> bool:
        """Whether the runway is closed at ``t`` (now, if not given): inside one of the session's closures
        (``closed``: each {"from_s", "to_s"[, "told_s"]}; an inspection, something on the runway). No aircraft lands
        while it is: one that comes within CLOSED_GO_AROUND_NM goes around.

        A closure with an "after" (a change of runway with a cutoff: fly --change-cutoff) closes when that aircraft,
        the last chosen for this runway, is no longer flying (it has landed) or is going around, from its
        "decided_s" on, and at "from_s" + CUTOFF_LATE_S whatever it is doing; "from_s" is when it was reckoned to
        land, as the controllers are told."""
        t = self.t if t is None else t
        for c in self.closed:
            if t >= c["to_s"]:
                continue
            last = c.get("after")
            if last is None:
                if c["from_s"] <= t:
                    return True
                continue
            if t < c.get("decided_s", 0.0):
                continue
            p = self.pilots.get(last)
            if p is None or p.phase == "go_around" or t >= c["from_s"] + CUTOFF_LATE_S:
                return True
        return False

    def declare_emergency(self, cs: str) -> dict | None:
        """The aircraft declares an emergency (squawks 7700) now: it flies as before, and from here on every view
        of it says so. Returns the event for the session's log (None if it is not there or has declared already)."""
        p = self.pilots.get(cs)
        if p is None or p.emergency_t is not None:
            return None
        p.emergency_t = self.t
        return {"kind": "emergency", "cs": cs, "text": f"{cs} squawking 7700: an emergency, with priority to land"}

    # ---- time --------------------------------------------------------------------
    def step(self, seconds: float = 1.0) -> list[dict]:
        """Advance the world; returns events (landed, go_around, stable_check, pilot)."""
        events: list[dict] = []
        for _ in range(max(1, round(seconds))):
            for _ in range(self.steps_per_second):
                self.bs.sim.step()
            self.t += 1.0
            events += self._pilots_tick()
        return events

    def _hdg(self, cs: str, hdg: float, force: bool = False) -> None:
        """Set an autopilot heading, skipping repeats: BlueSky does a wind calculation for every heading command.
        With avoid_weather the heading set is the one the crew flies: this one, or one round a storm cell that
        lies on it (_round_weather); not for an aircraft on the localiser or going around."""
        hdg %= 360.0
        if self.avoid_weather and self.storms:
            p, v = self.pilots.get(cs), self._seen.get(cs)
            if p is not None and v is not None and not (p.loc or p.gs or p.phase == "go_around"):
                self._wanted[cs] = hdg
                hdg = self._round_weather(p, v, hdg)
            elif p is not None:
                p.around, p.around_side = None, 0.0
                self._wanted.pop(cs, None)
        last = self._last_hdg.get(cs)
        if force or last is None or abs(heading_difference(hdg, last)) >= 0.5:
            self.stack(f"HDG {cs} {hdg:.1f}")
            self._last_hdg[cs] = hdg

    def _weather_on(self, v: AircraftView, hdg: float, ahead_nm: float) -> bool:
        """Whether flying this heading from where the aircraft is, in the wind it has, takes it into a storm cell
        (or within AVOID_MARGIN_NM of one) in the next ``ahead_nm``, the cells drifting as it flies."""
        h = math.radians(hdg)
        tas = max(v.tas_kt, 120.0)
        ve, vn = tas * math.sin(h) + v.wind_e_kt, tas * math.cos(h) + v.wind_n_kt
        gs = max(math.hypot(ve, vn), 60.0)
        d = 0.5
        while d <= ahead_nm + 1e-9:
            if storm_cells.inside(self.storms, v.x + ve / gs * d, v.y + vn / gs * d, self.t + d / gs * 3600.0,
                                  AVOID_MARGIN_NM):
                return True
            d += 0.5
        return False

    def _round_weather(self, p: Pilot, v: AircraftView, want: float) -> float:
        """avoid_weather: the heading the crew flies when it would be flying ``want``: that one while its way is
        clear of weather; else the nearest heading to it that is clear, to the side that needs the smaller turn
        from the heading it has (kept to that side until it is back on its way); inside a cell or its margin, or
        with no heading clear, straight away from the nearest cell."""
        ahead = max(AVOID_AHEAD_NM, v.gs_kt * AVOID_AHEAD_S / 3600.0)
        if p.around is None:
            if not self._weather_on(v, want, ahead):
                return want
        elif not self._weather_on(v, want, ahead * AVOID_BACK):
            p.around, p.around_side = None, 0.0
            return want  # clear again: back onto its way
        fresh = p.around is None
        got = None
        if not storm_cells.inside(self.storms, v.x, v.y, self.t, AVOID_MARGIN_NM):
            sides = (p.around_side,) if p.around_side else (1.0, -1.0)
            off = AVOID_STEP_DEG
            while got is None and off <= AVOID_MOST_DEG + 1e-9:
                clear = [(abs(heading_difference((want + side * off) % 360.0, v.hdg)), side) for side in sides
                         if not self._weather_on(v, (want + side * off) % 360.0, ahead)]
                if clear:
                    side = min(clear)[1]
                    got, p.around_side = (want + side * off) % 360.0, side
                off += AVOID_STEP_DEG
        if got is None:  # in it, or hemmed in: straight away from the nearest cell
            def edge(cell):
                at = storm_cells.cell_at(cell, self.t)
                return 1e9 if at is None else math.hypot(v.x - at[0], v.y - at[1]) - at[2]

            at = storm_cells.cell_at(min(self.storms, key=edge), self.t)
            got = bearing_xy(at[0], at[1], v.x, v.y) if at is not None else want
            if not p.around_side:
                p.around_side = 1.0 if heading_difference(got, want) >= 0 else -1.0
        p.around = got
        if fresh:
            self.deviations += 1
            turn = heading_difference(got, want)
            self._weather_said.append({"kind": "pilot", "cs": p.cs,
                                       "text": f"{p.cs} turning {'right' if turn >= 0 else 'left'} "
                                               f"{abs(turn):.0f} degrees round weather"})
        return got

    def _leave_hold_for_weather(self, p: Pilot, v: AircraftView) -> None:
        """avoid_weather: a crew in a hold that a storm cell is coming to (AVOID_HOLD_NM, AVOID_HOLD_S) leaves the
        hold: it flies straight away from the nearest cell, and the view says the heading it has taken."""
        if not any(storm_cells.over_hold(self.storms, self.airport, p.hold_fix, self.t + dt, AVOID_HOLD_NM)
                   for dt in range(0, int(AVOID_HOLD_S) + 1, 60)):
            return

        def edge(cell):
            at = storm_cells.cell_at(cell, self.t)
            return 1e9 if at is None else math.hypot(v.x - at[0], v.y - at[1]) - at[2]

        at = storm_cells.cell_at(min(self.storms, key=edge), self.t)
        if at is None:
            return
        away, fix = bearing_xy(at[0], at[1], v.x, v.y), p.hold_fix
        p.left_fix, p.left_t = fix, self.t
        p.hold_fix, p.direct_fix, p.target_hdg = None, None, away
        self.deviations += 1
        self._weather_said.append({"kind": "pilot", "cs": p.cs,
                                   "text": f"{p.cs} leaving the hold at {fix} for weather, heading {away:03.0f}"})
        self._hdg(p.cs, away, force=True)

    def _apply(self, p: Pilot, instr: Instruction) -> None:
        cs = p.cs
        if instr.kind == "heading":
            p.direct_fix = None
            if p.hold_fix and p.hold_state != "to_fix":
                p.left_fix, p.left_t = p.hold_fix, self.t
            p.hold_fix = None  # a heading takes it out of the hold
            if not p.loc:
                self._hdg(cs, float(instr.value), force=True)
        elif instr.kind == "altitude":
            if not p.gs:
                self.stack(f"ALT {cs} {float(instr.value):.0f}")
        elif instr.kind == "speed":
            self._speed(p, float(instr.value))
        elif instr.kind == "direct":
            if p.hold_fix and p.hold_state != "to_fix" and p.hold_fix != str(instr.value):
                p.left_fix, p.left_t = p.hold_fix, self.t
            p.direct_fix = str(instr.value)
            p.hold_fix = None
        elif instr.kind == "hold" and str(instr.value) in self.airport.holds:
            p.direct_fix = None
            p.hold_fix, p.hold_state = str(instr.value), "to_fix"
        elif instr.kind == "cleared_ils":
            p.cleared = str(instr.value)
        elif instr.kind == "cancel_approach" and not p.loc:
            p.cleared = None  # it keeps its heading and level, and won't capture the localiser until cleared again
        elif instr.kind == "expedite" and p.expedite_profile:
            p.expedite = True  # measured pilots only: "bluesky" pilots descend at BlueSky's own rates

    def _pilots_tick(self) -> list[dict]:
        events: list[dict] = []
        views = {v.cs: v for v in self.views()}
        watch = self.avoid_weather and bool(self.storms)
        if watch:
            self._seen = views
        for cs, p in list(self.pilots.items()):
            v = views.get(cs)
            if v is None:
                continue
            due = [i for tt, i in p.pending if tt <= self.t]
            p.pending = [(tt, i) for tt, i in p.pending if tt > self.t]
            for instr in due:
                self._apply(p, instr)
            if p.spd_goal is not None:
                self._speed_tick(p, v)
            if self.measured:
                self._bank_tick(p, v)
                if p.descent_profile:
                    self._descent_tick(p, v)
            if p.hold_fix and watch and p.hold_state != "to_fix" and int(self.t) % AVOID_EVERY_S == 0:
                self._leave_hold_for_weather(p, v)
            if p.hold_fix:
                self._hold_tick(p, v)
            elif p.direct_fix and p.direct_fix in self.airport.fixes:
                fx, fy = self.airport.xy(self.airport.fixes[p.direct_fix])
                self._hdg(cs, self.heading_for_track(v, bearing_xy(v.x, v.y, fx, fy)))
            if p.phase == "go_around":
                events += self._go_around_tick(p, v)
            elif p.cleared:
                events += self._approach_tick(p, v)
            if watch and cs in getattr(self, "_clear_pending", ()):
                self._clear_pending.discard(cs)
                if cs in self._wanted and not (p.loc or p.gs or p.phase == "go_around"):
                    got = self._round_weather(p, v, self._wanted[cs])
                    i = self._idx(cs)
                    if p.around is not None and i >= 0:  # (already round it: no turn to fly first)
                        self.bs.traf.hdg[i] = got
                        self.bs.traf.ap.trk[i] = got
                        self._last_hdg.pop(cs, None)
                        self._hdg(cs, self._wanted[cs])
            elif watch and cs in self._wanted and int(self.t) % AVOID_EVERY_S == 0:
                self._hdg(cs, self._wanted[cs])  # the crew looks again: round the weather, or back onto its way

        if self._weather_said:
            events += self._weather_said
            self._weather_said = []
        if self.departures:
            events += self._departures_tick(views)
        # Tower: send a follower around if it closes within 2 NM of the aircraft ahead on final.
        finals = sorted((v for v in self.views() if self.pilots[v.cs].gs), key=lambda v: v.along)
        for lead, follow in zip(finals, finals[1:]):
            if follow.along - lead.along < MIN_FINAL_GAP_NM:
                events += self._start_go_around(self.pilots[follow.cs], follow, "too close to the aircraft ahead")
        return events

    def _may_depart(self, views: dict) -> bool:
        """Whether a departure may be airborne now: the runway open, the last landing DEP_AFTER_LANDING_S ago and
        the last departure DEP_AFTER_DEPARTURE_S ago, and no arrival on the final within DEP_ARRIVAL_CLEAR_S of the
        threshold at its speed over the ground, and no go-around started in the last DEP_AFTER_GO_AROUND_S; with
        departures_clear, no arrival low over the climb-out (DEP_PATH_NM)."""
        if self.runway_closed() or self.t - self.last_landing_t < DEP_AFTER_LANDING_S \
                or self.t - self.last_departure_t < DEP_AFTER_DEPARTURE_S \
                or self.t - getattr(self, "last_go_around_t", -1e9) < DEP_AFTER_GO_AROUND_S:
            return False
        for cs, v in views.items():
            p = self.pilots.get(cs)
            if p is None or not (p.loc or p.gs) or v.along < -0.5:
                continue
            if v.along / max(v.gs_kt, 60.0) * 3600.0 < DEP_ARRIVAL_CLEAR_S:
                return False
        if getattr(self, "departures_clear", False):
            for cs, v in views.items():
                p = self.pilots.get(cs)
                if p is None or p.loc or p.gs:
                    continue
                if -DEP_PATH_NM < v.along < 0.5 and abs(v.lateral) < DEP_PATH_HALF_NM and v.alt_ft < DEP_PATH_BELOW_FT:
                    return False
        return True

    def _departure_alt(self, d: dict, dt: float, real: float) -> float:
        """departure_control: a departure's height dt after its take-off, its real one being ``real``: where the
        departure controller has it (``alt``, at ``alt_t``), and from there on its real climb, or no faster than
        DEP_CLIMB_FPM back to it, unless it has been stopped (``stopped``)."""
        levelling = d.get("stopped") and d.get("level") is not None  # (departure_levels: up to the level it is stopped at)
        if not getattr(self, "departure_control", False) or d.get("alt") is None or (
                d.get("on_climb", True) and not levelling):
            return real
        ahead = dt - d["alt_t"]
        if ahead <= 0.0 or (d.get("stopped") and not levelling):
            return min(real, d["alt"])
        if levelling:
            return min(real, max(d["alt"], min(d["level"], d["alt"] + DEP_CLIMB_FPM * ahead / 60.0)))
        return min(real, d["alt"] + DEP_CLIMB_FPM * ahead / 60.0)

    def _departure_control_tick(self, views: dict) -> None:
        """departure_control: the departure controller at every step. A departure climbs on its real climb (or back
        to it at DEP_CLIMB_FPM) unless an arrival is within DEP_CLEAR_NM of where it will be in the next
        DEP_CLEAR_LOOK_S, at or above 500 ft below it and below 1,000 ft above the height that climb takes it to;
        then it is stopped where it is (or, below SID_ALT_FT, at no higher than that). The minutes each spends
        below its real height are kept (held_s), and the arrivals it is stopped for at each step (held_by)."""
        for d in self.departures:
            if d["gone_s"] is None or not d["track"]:
                continue
            dt, tr = self.t - d["gone_s"], d["track"]
            if dt > tr[-1][0] or dt < tr[0][0]:
                continue
            real = next((p[3] + (q[3] - p[3]) * (dt - p[0]) / (q[0] - p[0]) for p, q in zip(tr, tr[1:])
                         if p[0] <= dt <= q[0] and q[0] > p[0]), tr[-1][3])
            if d.get("alt") is None:
                d["alt"], d["alt_t"], d["real"], d["held_s"], d["on_climb"] = real, dt, real, 0.0, True
                continue
            step, alt = dt - d["alt_t"], d["alt"]
            # on its real climb it keeps to it; stopped before, it climbs back to it at its real rate or
            # DEP_CLIMB_FPM, whichever is the quicker
            new = real if d["on_climb"] else min(real, alt + max(DEP_CLIMB_FPM * step / 60.0, real - d["real"]))
            ahead = [p for p in tr if dt <= p[0] <= dt + DEP_CLEAR_LOOK_S]
            top = min(max([p[3] for p in ahead] + [real]), new + DEP_CLIMB_FPM * DEP_CLEAR_LOOK_S / 60.0)
            here = [(dt, *self._dep_xy(d, dt))] + ahead
            in_way = [v.cs for v in views.values() if alt - 500.0 <= v.alt_ft < top + 1000.0 and any(
                math.hypot(*self._ahead_of(v, p[0] - dt, p)) < DEP_CLEAR_NM for p in here)] if top > new + 50.0 else []
            if in_way and getattr(self, "departure_levels", False):
                low = min(max(min(v.alt_ft, getattr(v, "target_alt", None) or v.alt_ft),
                              v.alt_ft + min(getattr(v, "vs_fpm", 0.0) or 0.0, 0.0) * DEP_CLEAR_LOOK_S / 60.0)
                          for v in map(views.get, in_way))
                level = max(math.floor((low - 1000.0) / 1000.0) * 1000.0, SID_ALT_FT)
                if alt > level:  # already above it: kept where it is if it was stopped before, else it climbs on
                    level, in_way = alt, in_way if d.get("stopped") else []
                d["level"] = level if in_way else None
            stopped = bool(in_way)
            if stopped:
                new = min(new, d.get("level") or max(alt, SID_ALT_FT))
            if real > new + 50.0:
                d["held_s"] += step
            d["alt"], d["alt_t"], d["real"], d["stopped"] = new, dt, real, stopped
            d["held_by"] = in_way  # (the arrivals it was stopped for, at this step)
            d["on_climb"] = new >= real - 1.0

    @staticmethod
    def _ahead_of(v, tau: float, p) -> tuple[float, float]:
        """How far (east, north) a departure's point p is from where arrival v will be in tau seconds, on its track
        at its speed over the ground (where it is, if they are not known)."""
        gs, trk = getattr(v, "gs_kt", 0.0) or 0.0, math.radians(getattr(v, "trk", 0.0) or 0.0)
        return (v.x + gs * math.sin(trk) * tau / 3600.0 - p[1], v.y + gs * math.cos(trk) * tau / 3600.0 - p[2])

    @staticmethod
    def _dep_xy(d: dict, dt: float) -> tuple[float, float]:
        """Where a departure is along its real track dt after its take-off."""
        tr = d["track"]
        for p, q in zip(tr, tr[1:]):
            if p[0] <= dt <= q[0]:
                f = (dt - p[0]) / (q[0] - p[0]) if q[0] > p[0] else 0.0
                return p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f
        return tr[-1][1], tr[-1][2]

    def _departures_tick(self, views: dict) -> list[dict]:
        """Stage 3: the departure that has waited longest takes off when it may (_may_depart), one at a time."""
        if getattr(self, "departure_control", False):
            self._departure_control_tick(views)
        waiting = [d for d in self.departures if d["gone_s"] is None and d["ready_s"] <= self.t]
        if not waiting or not self._may_depart(views):
            return []
        d = min(waiting, key=lambda d: d["ready_s"])
        d["gone_s"], self.last_departure_t = self.t, self.t
        return [{"kind": "departed", "cs": d["cs"], "delay_s": round(self.t - d["ready_s"], 1),
                 "text": f"{d['cs']} departed runway {self.runway.name}"
                         + (f", {(self.t - d['ready_s']) / 60.0:.1f} min after it really took off"
                            if self.t - d["ready_s"] >= 30 else "")}]

    def departed_positions(self, t: float | None = None) -> list[tuple[str, float, float, float]]:
        """Where each departure that has taken off is (cs, x, y, alt_ft), along its real climb-out from its own
        take-off; none once its track ends."""
        t = self.t if t is None else t
        out = []
        for d in self.departures:
            if d["gone_s"] is None:
                continue
            dt, tr = t - d["gone_s"], d["track"]
            if not tr or dt < tr[0][0] or dt > tr[-1][0]:
                continue
            for a, b in zip(tr, tr[1:]):
                if a[0] <= dt <= b[0]:
                    f = (dt - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0.0
                    out.append((d["cs"], a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f,
                                self._departure_alt(d, dt, a[3] + (b[3] - a[3]) * f)))
                    break
        return out

    def other_positions(self, t: float | None = None) -> list[tuple[str, float, float, float, str]]:
        """Where each of the other traffic is (cs, x, y, alt_ft, "traffic"), between two of its real points no more
        than OTHER_GAP_S apart; none where it has no such points."""
        t = self.t if t is None else t
        out = []
        for o in self.others:
            tr = o["track"]
            ts = o.get("ts")
            if ts is None:
                ts = o["ts"] = [p[0] for p in tr]
            k = bisect.bisect_right(ts, t)
            if k == 0 or k == len(tr):
                continue
            a, b = tr[k - 1], tr[k]
            if b[0] - a[0] > OTHER_GAP_S:
                continue
            f = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0.0
            out.append((o["cs"], a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f,
                        "traffic"))
        return out

    def traffic_positions(self, t: float | None = None) -> list[tuple]:
        """The departures on their climb-outs and the other traffic (stage 3), for the safety check: (cs, x, y,
        alt_ft) for a departure, (cs, x, y, alt_ft, "traffic") for the rest. Without foresight, where they are
        projected to be at a time still to come (foreseen)."""
        if self.foresight or t is None or t <= self.t:
            return self.departed_positions(t) + self.other_positions(t)
        if getattr(self, "_foreseen", (None,))[0] != self.t:
            self._foreseen = (self.t, *self.foreseen())
        real = self.departures, self.others
        _, self.departures, self.others = self._foreseen
        try:
            return self.departed_positions(t) + self.other_positions(t)
        finally:
            self.departures, self.others = real

    def foreseen(self, draw: int | None = None) -> tuple[list[dict], list[dict]]:
        """The departures and the other traffic as they are known now (projected): what a controller could say of
        them. A departure still waiting for its take-off keeps its climb-out: its route is known. ``draw``: one way
        each may go (ahead)."""
        gone = [k for k, d in enumerate(self.departures) if d["gone_s"] is not None and d["track"]]
        deps = list(self.departures)
        for k, tr in zip(gone, self._projected([(deps[k]["track"], self.t - deps[k]["gone_s"]) for k in gone],
                                               "departure", draw)):
            deps[k] = dict(deps[k], track=tr)
        others = [{"cs": o["cs"], "track": tr} for o, tr in
                  zip(self.others, self._projected([(o["track"], self.t) for o in self.others], "traffic", draw)) if tr]
        return deps, others

    def _projected(self, tracks: list[tuple[list, float]], kind: str, draw: int | None = None) -> list[list]:
        """Each (track, now) projected (see PREDICT_HOLD_S and ahead)."""
        hold, first, seen = PREDICT_HOLD_S[kind], {}, self.seen_s if kind == "traffic" else 0.0
        if self.ahead in ("learnt", "drawn"):
            from approach.data.ahead import library

            now_at = (known(tr, now, seen) for tr, now in tracks)
            at = {k: (*past[-1][1:], *v) for k, (past, v) in enumerate(now_at) if past}
            if at:
                first = dict(zip(at, library(self.airport.icao).next(kind, list(at.values()), hold, draw)))
        return [projected(tr, now, hold, first.get(k, ()), seen) for k, (tr, now) in enumerate(tracks)]

    def height_spread(self) -> dict[str, list]:
        """How far below and above where it is projected to be each of the other traffic may be (approach.data.ahead,
        Ahead.spread: every PREDICT_STEP_S from now), and each departure in the air where no departure controller keeps
        it clear of the arrivals (departure_control: live, or without it)."""
        from approach.data.ahead import library

        gone = [] if self.departure_control else [d for d in self.departures if d["gone_s"] is not None and d["track"]]
        out = {}
        for kind, of, seen in (("departure", [(d["cs"], d["track"], self.t - d["gone_s"]) for d in gone], 0.0),
                               ("traffic", [(o["cs"], o["track"], self.t) for o in self.others], self.seen_s)):
            now = ((cs, *known(tr, t, seen)) for cs, tr, t in of)
            at = {cs: (*past[-1][1:], *v) for cs, past, v in now if past}
            if at:
                out.update(zip(at, library(self.airport.icao).spread(kind, list(at.values()))))
        return out

    def forget_ahead(self, seed: int | None = None) -> None:
        """In a look-ahead's copy, without foresight: from here on the departures and the other traffic fly as they
        are projected to, not as they really went (which nobody knew when the copy was made). ahead "drawn": each
        in one way it may go, taken at random with the copy's ``seed``."""
        if not self.foresight:
            self.departures, self.others = self.foreseen(seed if self.ahead == "drawn" else None)
            self.foresight = True  # (nothing of what really happened is left in the copy to know)

    def _speed_factor(self, alt_ft: float, cas_kt: float) -> float:
        """descents="by_speed": the descent rate's factor for the aircraft's airspeed; 1 otherwise."""
        return speed_factor(self.airport.icao, alt_ft, cas_kt) if self.descents == "by_speed" else 1.0

    def _descent_tick(self, p: Pilot, v: AircraftView) -> None:
        """The pilot's descent rate for its height (the autopilot's default rate for a change of level); faster
        while expediting, which lasts until it reaches the level it is cleared to."""
        if p.expedite_told and v.alt_ft <= p.target_alt + EXPEDITE_DONE_FT:
            p.expedite = p.expedite_told = False
        if self.drifting:
            while self.t - p.drift_t >= DRIFT_EVERY_S:
                p.drift_z, u = drift_step(p.drift_lasting, p.drift_z, DRIFT_EVERY_S, self.drift_rng)
                p.drift_t += DRIFT_EVERY_S
                if abs(u - p.descent_u) >= 0.01:
                    p.descent_u = u
                    p.descent_profile, p.expedite_profile = profiles_at(self.airport.icao, round(u, 3))
        profile = p.expedite_profile if p.expedite and p.expedite_profile else p.descent_profile
        rate = descent_rate_at(self.airport.icao, profile, v.alt_ft) * self._speed_factor(v.alt_ft, v.cas_kt)
        if (self.pressed == "needed" or p.emergency_t is not None) and (p.cleared or p.expedite) and not p.gs \
                and p.descent_profile:  # (a crew in an emergency comes down as its distance asks in any world)
            need = self._needed_fpm(p, v)
            if need > rate:  # as fast as its distance asks, up to its limit
                rate = min(need, max(rate, self._pressed_limit(p, v)))
        if abs(rate - p.descent_fpm) >= 10.0:
            p.descent_fpm = rate
            i = self._idx(p.cs)
            if i >= 0:
                self.bs.traf.ap.vsdef[i] = rate * FPM_TO_MS

    def _pressed_limit(self, p: Pilot, v: AircraftView) -> float:
        """pressed="needed": the fastest the pilot comes down at its height when it has to (pressed_profile)."""
        return descent_rate_at(self.airport.icao, pressed_profile(self.airport.icao, round(p.descent_u, 3)), v.alt_ft)

    def _needed_fpm(self, p: Pilot, v: AircraftView) -> float:
        """pressed="needed": the rate that brings the aircraft, on the track it is flying, to PRESSED_UNDER_FT under
        the glide path where it meets the final approach line; 0 where it is on the localiser already, its track
        does not meet the line ahead (PRESSED_BY_NM out or further, within PRESSED_WITHIN_S), or it is low enough."""
        if p.loc:
            return 0.0
        rwy = self.runway
        angle = heading_difference(v.trk, rwy.course_true)  # + means tracking right of the localiser course
        if not ((v.lateral < 0 < angle) or (v.lateral > 0 > angle)):
            return 0.0
        closing = v.gs_kt * abs(math.sin(math.radians(angle)))
        if closing < 30.0:
            return 0.0
        secs = abs(v.lateral) / closing * 3600.0
        meets = v.along - v.gs_kt * math.cos(math.radians(angle)) * secs / 3600.0  # NM out, where it meets the line
        if meets < PRESSED_BY_NM or secs > PRESSED_WITHIN_S:
            return 0.0
        over = v.alt_ft - (rwy.glide_path_altitude_ft(meets) - PRESSED_UNDER_FT)
        return max(over, 0.0) / max(secs / 60.0, 0.25)

    def _bank_tick(self, p: Pilot, v: AircraftView) -> None:
        """A measured pilot's autopilot banks in proportion to the heading still to turn, up to the pilot's limit."""
        target = self._last_hdg.get(p.cs)
        if target is None:
            return
        bank = max(MIN_BANK_DEG, min(p.bank_deg, BANK_PER_DEG * abs(heading_difference(target, v.hdg))))
        i = self._idx(p.cs)
        if i >= 0:
            self.bs.traf.ap.bankdef[i] = math.radians(bank)

    def _speed(self, p: Pilot, kt: float) -> None:
        """Set a new speed: at once for BlueSky's pilots, at the pilot's own rate for measured ones."""
        if self.measured:
            p.spd_goal = kt
        else:
            self.stack(f"SPD {p.cs} {kt:.0f}")

    def _speed_tick(self, p: Pilot, v: AircraftView) -> None:
        """A measured pilot moves the autopilot's speed towards the new one a little each second: real arrivals
        slow down at about 0.6 kt a second in level flight and 0.45 while descending, far slower than BlueSky."""
        goal = p.spd_goal
        now = p.spd_set if p.spd_set is not None else v.cas_kt
        if goal > now:
            rate = p.accel_kt_s
        elif p.gs and goal <= p.approach_speed and p.final_slowing_kt_s > 0:
            rate = p.final_slowing_kt_s  # gear and flaps: its own rate down to its approach speed
        else:
            rate = p.decel_desc_kt_s if v.vs_fpm < -300 else p.decel_kt_s
        if goal < now and p.gs and p.final_cap_kt_s > 0:  # slowing="needed": as hard as it has to, up to its limit
            secs = max(v.along - STABLE_BY_NM, 0.0) / max(v.gs_kt, 100.0) * 3600.0
            needed = (now - (p.approach_speed + NEEDED_OVER_KT)) / max(secs, 5.0)
            rate = max(rate, min(p.final_cap_kt_s, needed))
        step = max(-rate, min(rate, goal - now))
        p.spd_set = goal if abs(goal - now) <= rate else now + step
        if p.spd_set == goal:
            p.spd_goal = None
        self.stack(f"SPD {p.cs} {p.spd_set:.1f}")

    def _hold_tick(self, p: Pilot, v: AircraftView) -> None:
        """Fly the published racetrack: to the fix, turn outbound, a timed leg, turn back, inbound to the fix.

        A turn is finished when the heading or the track is near the one wanted: BlueSky's autopilot keeps the
        track a heading command gave in the wind at that moment, so an aircraft that descends into wind after its
        turn crabs, and its heading can stay several degrees off for good. Waiting for the heading alone left a
        pilot on its outbound turn for 18 minutes, 85 NM from the fix. HOLD_TURN_MAX_S ends a turn that still
        hasn't finished."""
        hold = self.airport.holds[p.hold_fix]
        fx, fy = self.airport.xy(hold.position)
        inbound = self.airport.magnetic_to_true(hold.inbound_course_mag)
        outbound = (inbound + 180.0) % 360.0
        side = 1.0 if hold.turn == "right" else -1.0
        leg_s = 60.0 if v.alt_ft <= 14000 else 90.0
        dist = math.hypot(fx - v.x, fy - v.y)

        def near(course: float, tolerance: float) -> bool:
            return min(abs(heading_difference(v.hdg, course)), abs(heading_difference(v.trk, course))) < tolerance

        if p.hold_state in ("to_fix", "inbound"):
            self._hdg(p.cs, self.heading_for_track(v, bearing_xy(v.x, v.y, fx, fy)))
            if dist < 0.7:
                p.hold_state, p.hold_t = "turn_out", self.t
                self._hdg(p.cs, (inbound + 90.0 * side) % 360)  # turn the published way
        elif p.hold_state == "turn_out":
            mid = (inbound + 90.0 * side) % 360
            late = self.t - p.hold_t >= HOLD_TURN_MAX_S["turn_out"]
            if near(mid, 15) or late:
                self._hdg(p.cs, outbound)
            if near(outbound, 5) or late:
                p.hold_state, p.hold_t = "outbound", self.t
        elif p.hold_state == "outbound":
            if self.t - p.hold_t >= leg_s:
                p.hold_state, p.hold_t = "turn_in", self.t
                self._hdg(p.cs, (outbound + 90.0 * side) % 360)
        elif p.hold_state == "turn_in":
            mid = (outbound + 90.0 * side) % 360
            if near(mid, 15) or self.t - p.hold_t >= HOLD_TURN_MAX_S["turn_in"]:
                p.hold_state = "inbound"

    @staticmethod
    def heading_for_track(v: AircraftView, track: float) -> float:
        """The heading that makes good the given track in the wind at the aircraft."""
        tr = math.radians(track)
        cross = v.wind_e_kt * math.cos(tr) - v.wind_n_kt * math.sin(tr)  # wind component to the right of the track
        ratio = max(-0.9, min(0.9, cross / max(v.tas_kt, 100.0)))
        return (track - math.degrees(math.asin(ratio))) % 360.0

    def _turn_radius_nm(self, tas_kt: float, p: Pilot | None = None) -> float:
        if self.measured and p is not None:  # radius = V^2 / (g tan(bank))
            v_ms = max(tas_kt, 100.0) * 0.514444
            return v_ms ** 2 / (9.80665 * math.tan(math.radians(p.bank_deg))) / 1852.0
        ref_radius = (TURN_RATE_REF_TAS_KT / 3600.0) / math.radians(TURN_RATE_REF_DEG_S)
        return ref_radius * (max(tas_kt, 100.0) / TURN_RATE_REF_TAS_KT) ** 2

    def _approach_tick(self, p: Pilot, v: AircraftView) -> list[dict]:
        rwy = self.runway
        c = rwy.course_true
        angle = heading_difference(v.trk, c)  # + means tracking right of the localiser course
        events: list[dict] = []
        if not p.loc:
            converging = (v.lateral < 0 < angle) or (v.lateral > 0 > angle) or abs(v.lateral) < 0.05
            lead = self._turn_radius_nm(max(v.tas_kt, v.gs_kt), p) * (1 - math.cos(math.radians(abs(angle)))) + 0.05
            # Autopilots capture at steep intercepts too (the wind can make a 30 degree intercept heading a much
            # steeper track); they just overshoot more.
            if converging and abs(angle) <= MAX_CAPTURE_TRACK_DEG and abs(v.lateral) <= lead and v.along > 1.0:
                p.loc = True
                events.append({"kind": "pilot", "cs": p.cs, "text": f"{p.cs} localiser captured {v.along:.1f} NM out"})
        if p.loc:
            correction = max(-30.0, min(30.0, v.lateral * 60.0))
            self._hdg(p.cs, self.heading_for_track(v, (c - correction) % 360))
            if p.phase == "vectoring" and abs(v.lateral) < 0.15 and abs(angle) < 10:
                p.phase = "established"
            gp = rwy.glide_path_altitude_ft(max(v.along, 0.0))
            if not p.gs and v.alt_ft >= gp - 30:
                p.gs = True
                self.stack(f"ALT {p.cs} {rwy.elevation_ft:.0f}")
                events.append({"kind": "pilot", "cs": p.cs, "text": f"{p.cs} glide path captured {v.along:.1f} NM out"})
            if p.gs:
                nominal = -v.gs_kt * 6076.12 / 60.0 * math.tan(math.radians(rwy.glide_slope_deg))
                most = 400.0  # how much faster than the path's own rate it comes back down to it from above
                if (self.pressed == "needed" or p.emergency_t is not None) and p.descent_profile:
                    most = max(most, self._pressed_limit(p, v) + nominal)  # (nominal is negative)
                vs = nominal + max(-most, min(400.0, (gp - v.alt_ft) * 3.0))
                self.stack(f"VS {p.cs} {vs:.0f}")
            # Pilot speed management on final
            if v.along < 7.0 and p.target_spd > 160:
                p.target_spd = 160
                self._speed(p, 160)
            if v.along < APPROACH_SPEED_FROM_NM[self.pilot_model] and p.target_spd > p.approach_speed:
                p.target_spd = p.approach_speed
                self._speed(p, p.approach_speed)
            # Stability check at 1,000 ft above the aerodrome
            if not p.stable_checked and v.alt_ft <= rwy.elevation_ft + 1000:
                p.stable_checked = True
                on_path = p.gs and abs(v.alt_ft - gp) < 200
                stable = p.phase == "established" and abs(v.lateral) < 0.15 and on_path and v.cas_kt <= p.approach_speed + 25
                events.append({"kind": "stable_check", "cs": p.cs, "stable": stable,
                               "text": f"{p.cs} {'stable' if stable else 'unstable'} at 1,000 ft ({v.cas_kt:.0f} kt)"})
                if not stable:
                    return events + self._start_go_around(p, v, "unstable at 1,000 ft")
            if v.along < CLOSED_GO_AROUND_NM and self.runway_closed():
                return events + self._start_go_around(p, v, "runway closed")
            if v.along < 0.6 and self.t - self.last_landing_t < RUNWAY_OCCUPANCY_S:
                return events + self._start_go_around(p, v, "runway still occupied")
            if p.gs and v.along <= 0.0 and v.alt_ft <= rwy.elevation_ft + 150:
                self.last_landing_t = self.t
                events.append({"kind": "landed", "cs": p.cs, "actype": p.actype,
                               "text": f"{p.cs} landed runway {rwy.name}"})
                self.remove(p.cs)
                return events
        if v.along < -0.5:
            return events + self._start_go_around(p, v, "passed the threshold without landing")
        return events

    def _start_go_around(self, p: Pilot, v: AircraftView, reason: str) -> list[dict]:
        if p.phase == "go_around" or p.cs not in self.pilots:
            return []
        p.phase, p.reason, p.cleared, p.loc, p.gs, p.go_around_stage = "go_around", reason, None, False, False, 1
        self.last_go_around_t = self.t
        p.pending.clear()
        level = self.go_around_level(v.alt_ft)
        p.target_hdg, p.target_alt, p.target_spd = self.runway.course_true, level, 200
        self._hdg(p.cs, self.runway.course_true)
        self.stack(f"VS {p.cs} 2000")
        self.stack(f"ALT {p.cs} {level}")
        self._speed(p, 200)
        return [{"kind": "go_around", "cs": p.cs, "reason": reason, "text": f"{p.cs} going around: {reason}"}]

    def go_around_level(self, alt_ft: float) -> int:
        """The level a go-around from this height climbs (or, with go_arounds="published", comes down) to."""
        if self.go_arounds == "published" or alt_ft <= MISSED_APPROACH_FT:
            return MISSED_APPROACH_FT
        return max(MISSED_APPROACH_FT, 1000 * math.ceil((alt_ft - 200.0) / 1000.0))

    def _go_around_tick(self, p: Pilot, v: AircraftView) -> list[dict]:
        # Published missed approach: straight ahead to 3,000 ft, then heading 178 (magnetic)
        # after passing 2,000 ft or 1 DME, whichever is later.
        if p.go_around_stage == 1 and v.alt_ft >= 2000 and v.along < 1.0:
            p.go_around_stage = 2
            p.target_hdg = self.airport.magnetic_to_true(178)
            self._hdg(p.cs, p.target_hdg)
        if p.go_around_stage == 2 and v.alt_ft >= 2800:
            p.phase, p.go_around_stage = "vectoring", 0
            p.stable_checked = False
            return [{"kind": "pilot", "cs": p.cs, "text": f"{p.cs} back with the final director at 3,000 ft"}]
        return []
