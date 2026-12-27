"""The training stage: a network (the pupil) that gives every instruction itself, taught by the planner.

Until now a hand-written planner gave the instructions and the AI adjusted them. Here a network gives them all:
headings, levels, speeds, direct to a stack, hold, cleared for the approach, expedite. It learns from the planner
(the teacher), which is not the end of it: the plan is to copy first, learn to put its own slips right next, and
then practise against the scores (docs/project-plan.md, "The training stage").

What the pupil learns is each aircraft's STANDING INSTRUCTIONS: what the teacher has it doing after each 10 s step
(on a heading, direct to a stack, holding, cleared for the approach; its cleared level; its speed), not only the
moments an instruction is given. Flying, it speaks whenever what it wants an aircraft to be doing differs from what
that aircraft has been told. So a turn it gives one step late is still the right answer one step later.

What it sees: one row for each aircraft a controller can see (place relative to the runway and the two stacks,
height, speeds, what it has been told, flags) and seventeen cues worked out from the rows (cues: distance to go, how
many have less, the gaps ahead and behind, a landing time and wait as an arrival manager would reckon them, the
levels in use in its stack, its room to spare behind the aircraft ahead and how fast it is closing, and the levels
of its stack as they have been given out), with attention between the rows. Nothing of the teacher's plan.

It speaks to one aircraft at a time, as a controller does: twice through the aircraft in the order of their miles
to go, first for what each is to be doing (and an aircraft whose answer to that changes is told everything there
and then), then for the others' headings, levels and speeds; the picture is retold after each instruction, so each
is made knowing those just given (Flight._one_at_a_time), and each answer is learnt from the picture as it stood
when its turn came (in_turn). A pupil answering for every aircraft at once gave one stack level to two or three of
them in the same breath; and the teacher's own answers follow from one another (it releases an aircraft from a
stack, then brings the next one down), which a picture of the moment before does not show. Flying alone it also
leaves a standing level, and a heading within 15 degrees of the standing one, alone until the new one is twice as
likely, and gives a faster speed only then (Flight._pick, fly --steady): a pupil that changed whenever another
answer was the likeliest gave half as many instructions again as its teacher, and had more losses of separation and
go-arounds for it. A change of what an aircraft is doing, a real turn and a slower speed never wait. And it can be
shown each gap behind the aircraft ahead as a little smaller than it is (fly --caution), which leaves more room at
the runway and takes longer.

A copy drifts: a small slip takes it somewhere the teacher never showed it. Two ways to show it more were built:

* disturbed teacher flights (teach --noise): the teacher flies, and now and then its next heading, level or speed
  for an aircraft is kept back for up to 40 s, half the time with a wrong one given first; and the steps that
  can't be taken back (leaving a stack, a turn of 45 degrees or more) are sometimes given 10 to 30 s late. The
  teacher asks again at every look until the aircraft has what it wants, so the marks show it putting things right,
  and its plan stays its own. With a pupil aboard (--pupil) the disturbances are the pupil's own: where it wants
  an aircraft doing something else than it has been told, that is given for 10 to 40 s, so what the teacher is seen
  putting right is the pupil's kind of slip. With --drill, now and then an aircraft established on the final
  approach is made to go around, for the teacher to be seen bringing it back round (it has few go-arounds of its
  own to show);
* the pupil flying with the teacher marking (fly). The marks there are the teacher's answer to how things stand
  (Flight._answer), which is sound for headings, levels and speeds while the pupil's order of aircraft is still the
  teacher's, and not once it isn't: the teacher wants an aircraft the pupil has already brought in back in its
  stack. Learning from those marks made the pupil worse, so they are measured, not learnt from.

    PYTHONPATH=. python -m approach.ai.pupil teach --sessions 100 --seed 3001 --out runs/pupil/teacher.npz
    PYTHONPATH=. python -m approach.ai.pupil teach --sessions 100 --seed 6001 --noise 0.05 --out runs/pupil/t1.npz
    PYTHONPATH=. python -m approach.ai.pupil fit --data runs/pupil/teacher.npz runs/pupil/t1.npz --out runs/pupil/d1.pt
    PYTHONPATH=. python -m approach.ai.pupil fly --model runs/pupil/d1.pt --sessions 48 --out runs/pupil/d1_practice
    PYTHONPATH=. python -m approach.ai.pupil teach --sessions 60 --seed 6002 --noise 0.08 --pupil runs/pupil/d1.pt \
        --out runs/pupil/t2.npz        # and fit again (--start runs/pupil/d1.pt), fly again, and so on
    PYTHONPATH=. python -m approach.ai.pupil teach --sessions 60 --seed 6004 --noise 0.08 --pupil runs/pupil/i3.pt \
        --busy 20 --drill 0.008 --out runs/pupil/t4.npz    # busy hours only, with go-arounds called for practice

Practice against the scores comes after the copying, and needs no teacher: the pupil flies the same training
sessions several times, now and then drawing an answer from those it thinks likely instead of taking the likeliest,
and learns from what it did in the best flight of each session (best_of). One round took it from 62 losses of
separation on the practice sessions to 43.

    for k in 1 2 3 4; do PYTHONPATH=. python -m approach.ai.pupil fly --model runs/pupil/i4.pt --sessions 48 \
        --seed 7001 --busy 13 --explore 0.03 --try $k --out runs/pupil/try1_$k; done
    PYTHONPATH=. python -m approach.ai.pupil best --tries runs/pupil/try1_{1,2,3,4} --out runs/pupil/best1.npz
    PYTHONPATH=. python -m approach.ai.pupil fit --data runs/pupil/teacher.npz ... runs/pupil/best1.npz \
        runs/pupil/best1.npz --start runs/pupil/i4.pt --epochs 6 --out runs/pupil/p1.pt

Scored as the planner alone is scored. Sessions are training hours only: seed 2028's first 48 are the practice
sessions every controller is compared on, and are never learnt from.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import json
import math
import os
import random
import time
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from torch import nn

from approach import scoring, wake
from approach.airports import egkk
from approach.geo import heading_difference
from approach.instructions import Instruction

FIXES = ("WILLO", "TIMBA")  # the two stacks
N_MAX = 24  # aircraft the pupil can see and instruct at once
MODES = ("none", "heading", "direct WILLO", "direct TIMBA", "hold WILLO", "hold TIMBA", "ils")
N_MODE, N_HDG, N_ALT, N_SPD = len(MODES), 73, 15, 11  # class 0 everywhere: nothing told yet
HEADS = (("mode", N_MODE), ("hdg", N_HDG), ("alt", N_ALT), ("spd", N_SPD))
STAGES = (None, "inbound", "downwind", "base", "cleared")  # the teacher's stage for an aircraft: an extra thing to predict
N_SEEN = 34
DAY = N_SEEN + N_MODE + 6  # where the day's columns start: after what is seen of the aircraft and what it has been told
N_DAY = 16  # the day's columns (features): what is out of the ordinary just now (5 until the weather's 8 were added;
#             13 until the departures' 3, 7 December 2026)
WX = DAY + 5  # where the weather's columns start among them
DEP = DAY + 13  # where the departures' columns start (stage 3)
DEP_SHOWN_S = 600.0  # departures: how far ahead the next to be ready is shown, and the longest wait shown
N_FEATURES = DAY + N_DAY
PRACTICE_SEED = 2028
STEADY = 2.0  # flying alone: how many times as likely a small change must be as what stands (Flight._pick)
_AIRPORT = None


def airport():
    global _AIRPORT
    if _AIRPORT is None:
        _AIRPORT = egkk.load()
    return _AIRPORT


def geometry(runway: str) -> dict:
    """What the rows are measured against: the runway's course and the stacks' places along and beside it."""
    ap = airport()
    course = ap.runways[runway].course_true
    return {"runway": runway, "course": course, "is_08": float(runway.startswith("08")),
            "fixes": [ap.runway_frame(runway, *ap.xy(ap.holds[f].position)) for f in FIXES],
            "c5": round(ap.true_to_magnetic(course) / 5.0) * 5.0}


# ---- instructions as classes ---------------------------------------------------------------------------------
def hdg_class(value: float, geo: dict) -> int:
    """A heading (degrees true, on the 5 degree magnetic grid controllers use): steps of 5 round from the runway's."""
    return 1 + int(round((airport().true_to_magnetic(float(value)) - geo["c5"]) / 5.0)) % 72


def hdg_value(k: int, geo: dict) -> float:
    return airport().magnetic_to_true((geo["c5"] + (k - 1) * 5.0) % 360.0)


def alt_class(value: float) -> int:
    """A level: 2,000 ft (class 1) to 15,000 ft, in thousands."""
    return 1 + min(max(int(round(float(value) / 1000.0)) - 2, 0), N_ALT - 2)


def spd_class(value: float) -> int:
    """A speed: 160 kt (class 1) to 250 kt, in tens."""
    return 1 + min(max(int(round((float(value) - 160.0) / 10.0)), 0), N_SPD - 2)


class Standing:
    """What each aircraft has been told: [mode, heading, level, speed] as class numbers (0: nothing yet)."""

    def __init__(self, geo: dict):
        self.geo, self.of = geo, {}

    def get(self, cs: str) -> list[int]:
        return self.of.setdefault(cs, [0, 0, 0, 0])

    def apply(self, cs: str, kind: str, value) -> tuple[list[int], list[int]]:
        """Take an instruction in; what the aircraft had been told before and after it (for take_back)."""
        s = self.get(cs)
        before = list(s)
        if kind == "heading":
            s[0], s[1] = 1, hdg_class(value, self.geo)
        elif kind == "direct" and value in FIXES:
            s[0] = 2 + FIXES.index(value)
        elif kind == "hold" and value in FIXES:
            s[0] = 4 + FIXES.index(value)
        elif kind == "cleared_ils":
            s[0] = 6
        elif kind == "cancel_approach":
            s[0] = 1
        elif kind == "altitude":
            s[2] = alt_class(value)
        elif kind == "speed":
            s[3] = spd_class(value)
        return before, list(s)

    def take_back(self, cs: str, change: tuple[list[int], list[int]]) -> None:
        """An instruction was not passed on: what it changed goes back, unless a later one has changed it again."""
        s, (before, after) = self.get(cs), change
        for j in range(4):
            if before[j] != after[j] and s[j] == after[j]:
                s[j] = before[j]

    def seen(self, cs: str, phase: str) -> None:
        """A go-around ends the approach clearance: nothing standing until the aircraft is told something."""
        s = self.get(cs)
        if phase == "go_around" and s[0] == 6:
            s[0] = 0


def instructions(want: list[int], expedite: bool, s: list[int], v, geo: dict) -> list[tuple[str, object]]:
    """The instructions that take an aircraft from what it has been told (``s``) to what is wanted of it (``want``:
    mode, heading, level, speed; 0 anywhere: as it is)."""
    m, h, a, sp = (w or cur for w, cur in zip(want, s))
    out = []
    if m in (2, 3) and s[0] != m:
        out.append(("direct", FIXES[m - 2]))
    elif m in (4, 5) and s[0] != m:
        out.append(("hold", FIXES[m - 4]))
    elif m == 1 and h:
        if s[0] == 6 and v.cleared is not None:
            out.append(("cancel_approach", geo["runway"]))
        if s[0] != 1 or h != s[1]:
            out.append(("heading", hdg_value(h, geo)))
    elif m == 6:
        if h and h != s[1]:
            out.append(("heading", hdg_value(h, geo)))
        if s[0] != 6 and v.cleared is None:
            out.append(("cleared_ils", geo["runway"]))
    if a and a != s[2]:
        out.append(("altitude", (a + 1) * 1000))
    if sp and sp != s[3]:
        out.append(("speed", 150 + 10 * sp))
    if expedite and not v.expedite:
        out.append(("expedite", None))
    return out


CLOSURE_SHOWN_S = 1800.0  # a closure's opening is shown no further ahead than this (features)


def slot_of(seconds) -> float:
    """The time to an aircraft's landing slot in the teacher's plan, as the pupil is asked to guess it: in tens of
    minutes, up to 30 minutes; -1 where it is not known."""
    return -1.0 if seconds is None else min(max(float(seconds), 0.0), 1800.0) / 600.0


# ---- what the pupil sees -------------------------------------------------------------------------------------
def day_of(world, t: float) -> dict:
    """What is out of the ordinary just now, as the controllers have been told it: the spacing every pair on the
    final approach needs for the time being (approach.wake.RATE_NM: a lower landing rate), and the next closure
    of the runway they have been told of (World.closed): the seconds until it closes (0: it is closed) and until
    it opens again. A closure marked ``unseen`` is left out: the world has it, the controllers' picture does not
    (the old runway's end at a change of runway, where it is asked for: fly --change-unseen)."""
    told = [c for c in getattr(world, "closed", None) or ()
            if c.get("told_s", c["from_s"]) <= t < c["to_s"] and not c.get("unseen")]
    c = min(told, key=lambda c: c["from_s"]) if told else None
    out = {"rate_nm": wake.RATE_NM, "closes_s": None if c is None else max(c["from_s"] - t, 0.0),
           "opens_s": None if c is None else c["to_s"] - t}
    cells = getattr(world, "storms", None)
    if cells:  # the weather: the cells, the runway's course, and the shortest final whose base leg is clear of them
        from approach.sim import storms

        ap, rwy = world.airport, world.runway.name
        south = -1.0 if ap.centreline_point(rwy, 10.0, -1.0)[1] < ap.centreline_point(rwy, 10.0, 1.0)[1] else 1.0
        out.update(storms=cells, course=world.runway.course_true,
                   dry_join=storms.shortest_dry_join(cells, ap, rwy, south, t))
    deps = [d for d in getattr(world, "departures", None) or () if d.get("gone_s") is None]
    if deps:  # stage 3: the departures still to go: how many wait now, how soon the next is ready, the longest wait
        waiting = [t - d["ready_s"] for d in deps if d["ready_s"] <= t]
        out.update(departures_waiting=len(waiting), departure_wait_s=max(waiting, default=0.0),
                   departure_next_s=0.0 if waiting else min(d["ready_s"] for d in deps) - t)
    return out


def features(a: dict, t: float, geo: dict, s: list[int], day: dict | None = None) -> list[float]:
    """One aircraft's row. ``a``: what a controller sees of it (AircraftView's fields, and ``holding``: whether its
    crew is flying a hold); ``s``: what it has been told; ``day`` (day_of; None: an ordinary day): what is out of
    the ordinary just now, which fills the row's last N_DAY columns:

    - whether this aircraft has declared an emergency;
    - the spacing every pair on the final approach needs for the time being, where a lower landing rate has been
      told: the miles above the radar minimum, up to 5, in fifths (the same in every row);
    - whether a closure of the runway has been told (or it is closed), and the time until it closes (0: closed)
      and until it opens again, in tens of minutes up to 30 (the same in every row);
    - the weather, where there are storm cells (approach.sim.storms), for an aircraft not on the localiser: how
      soon the heading it is flying takes it into a cell (1: now; 0: not in ten minutes); the smallest turn that
      clears the next two and a half minutes by a mile, in right angles, right positive (what its crew would
      take if left to it; 1.5 either way: none does); whether its crew is flying a heading of its own round
      weather now; how near the nearest cell's edge is (1: at it; 0: 20 NM or more) and the sine and cosine of
      the bearing to that cell from the runway's course; and, the same in every row, the shortest final whose
      base leg is clear of weather (0: the usual 11 NM; 1: 21 NM or more) and whether none is;
    - the departures (stage 3; the same in every row), where the world has them: how many wait to go now, in
      fifths up to 5; how soon the next is ready (1: one waits now; 0: none in DEP_SHOWN_S); and how long the one
      that has waited longest has waited (1: DEP_SHOWN_S or more).

    All are 0 on an ordinary day, and a network saved before they were added takes them as that (load_model)."""
    c = math.radians(geo["course"])
    rel = lambda h: math.radians(h) - c  # noqa: E731
    wa = a["wind_e_kt"] * math.sin(c) + a["wind_n_kt"] * math.cos(c)  # along the runway's course
    wx = a["wind_e_kt"] * math.cos(c) - a["wind_n_kt"] * math.sin(c)
    out = [a["along"] / 40.0, a["lateral"] / 40.0, a["alt_ft"] / 15000.0, a["vs_fpm"] / 3000.0, a["cas_kt"] / 300.0,
           a["gs_kt"] / 400.0, math.sin(rel(a["hdg"])), math.cos(rel(a["hdg"])), math.sin(rel(a["trk"])),
           math.cos(rel(a["trk"])), math.sin(rel(a["target_hdg"])), math.cos(rel(a["target_hdg"])),
           a["target_alt"] / 15000.0, a["target_spd"] / 300.0, (a["alt_ft"] - a["target_alt"]) / 5000.0,
           float(a["cleared"] is not None), float(a["loc"]), float(a["gs"]), float(a["expedite"]),
           float(bool(a.get("holding"))), float(a["phase"] == "go_around"), float(a["phase"] == "established")]
    for fa, fl in geo["fixes"]:
        out += [(a["along"] - fa) / 40.0, (a["lateral"] - fl) / 40.0,
                math.hypot(a["along"] - fa, a["lateral"] - fl) / 40.0]
    out += [min((t - a["released_t"]) / 1200.0, 3.0), wa / 50.0, wx / 50.0, wake.approach_speed(a["actype"]) / 150.0,
            geo["is_08"], float(a["wake"] in ("H", "J"))]
    mode = [0.0] * N_MODE
    mode[s[0]] = 1.0
    h = math.radians((s[1] - 1) * 5.0) if s[1] else 0.0
    out += mode + [math.sin(h) if s[1] else 0.0, math.cos(h) if s[1] else 0.0, float(s[2] > 0),
                   (s[2] + 1) * 1000.0 / 15000.0 if s[2] else 0.0, float(s[3] > 0),
                   (150.0 + 10.0 * s[3]) / 300.0 if s[3] else 0.0]
    day = day or {}
    rate = max(0.0, day.get("rate_nm", 0.0) - wake.RADAR_MINIMUM_NM)
    closes, opens = day.get("closes_s"), day.get("opens_s")
    out += [float(bool(a.get("emergency"))), min(rate, 5.0) / 5.0, float(opens is not None),
            min(closes or 0.0, 1800.0) / 600.0 if opens is not None else 0.0,
            min(opens, CLOSURE_SHOWN_S) / 600.0 if opens is not None else 0.0]
    wx = [0.0] * 8
    cells = day.get("storms")
    if cells:
        from approach.sim import storms

        if not a["loc"]:
            here = (cells, a["x"], a["y"], a["hdg"], a["tas_kt"], a["wind_e_kt"], a["wind_n_kt"], t)
            soon = storms.enters_in(*here, 600.0)
            turn = storms.turn_round(*here)
            near = storms.nearest(cells, a["x"], a["y"], t)
            wx[0] = 0.0 if soon is None else 1.0 - soon / 600.0
            wx[1] = (1.5 if turn is None else turn / 90.0)
            wx[2] = float(bool(a.get("around")))
            if near is not None and near[0] < 20.0:
                b = math.radians(near[1] - day.get("course", geo["course"]))
                wx[3], wx[4], wx[5] = 1.0 - max(near[0], 0.0) / 20.0, math.sin(b), math.cos(b)
        dry = day.get("dry_join")
        wx[6] = 1.0 if dry is None else min(max(dry - 11.0, 0.0), 10.0) / 10.0
        wx[7] = float(dry is None)
    dep = [0.0] * 3
    if day.get("departure_next_s") is not None:
        dep = [min(day["departures_waiting"], 5) / 5.0, 1.0 - min(day["departure_next_s"], DEP_SHOWN_S) / DEP_SHOWN_S,
               min(day["departure_wait_s"], DEP_SHOWN_S) / DEP_SHOWN_S]
    return out + wx + dep


TURNS_FROM = 17  # a pupil with this many cues or more speaks to one aircraft at a time
N_CUES = 17  # the cues added inside the network (see cues); 4, 6, 11 and 13 in earlier pupils


def cues(x: torch.Tensor, mask: torch.Tensor, n: int = N_CUES, caution: float = 0.0,
         nearer: torch.Tensor | None = None) -> torch.Tensor:
    """More numbers for each aircraft, worked out from the rows alone (nothing of the teacher's plan): its distance
    to go to the runway by the usual way round (along the final if it is on it; else to the end of a downwind 6 NM
    out on its side, the base leg and an 11 NM final, or straight to the base leg from beyond it); how many aircraft
    have less to go; and the gap in miles to go to the one ahead of it and to the one behind.

    With ``n`` 6, a landing time for each too, as a controller's arrival manager would reckon it: the aircraft
    taken in the order of their distance to go, each landing no sooner than it can fly there (18 s a mile, 23 on the
    final) and no sooner than 84 s behind the one before (124 behind a heavy): how long it will have to wait, and
    how long until it lands. With ``n`` 11, its stack too: how many aircraft are in it, the highest level in use
    there, the height to the nearest of them below and above it, and whether one of them is at its own level. With
    ``n`` 13, the aircraft just ahead of it too: the room to spare behind it and how fast it is closing. With ``n``
    17, the levels of its stack as they have been given out (see below).

    ``caution`` (flying only, never while learning): each gap behind the aircraft ahead is shown this many miles less
    than it is, and landings as needing that much longer apart. A copy is less exact than its teacher, and the
    teacher plans its landings only half a mile outside the minimum.

    The day's columns of the rows (features) are allowed for: with a lower landing rate told, each gap behind the
    aircraft ahead is shown smaller by the miles the rate asks above the radar minimum and landings as needing
    that much longer apart (as ``caution`` does, and on top of it), so that room to spare means room beyond what
    the rate asks; with a closure of the runway told, no landing is reckoned between its closing and its opening
    again: an aircraft that would land then is reckoned to land as it opens, and those behind it after it, which
    is waiting the pupil is shown as any other; and an aircraft in an emergency is reckoned to land as soon as
    it can fly there, any other aircraft that would land within a gap of that landing a gap after it instead:
    the others' waiting then allows for it, as an arrival manager's would with a priority landing put in.

    ``nearer`` (flying only; miles for each aircraft, 0 for most): an aircraft is taken, for the order of the queue
    and the landing times, as having that much less to go than it has: its place in the queue, the gaps to it and the
    times reckoned for it and for those behind it are as if it were that much nearer the runway, while its own
    distance to go is shown as it is. How an aircraft in an emergency is given the next place (Flight._urgent)."""
    along, lat, on_loc = x[..., 0] * 40.0, x[..., 1] * 40.0, x[..., 16] > 0.5
    shut = urgent = None
    if x.shape[-1] > DAY:  # the day's columns: the same in every row of a picture (rows not there are 0)
        caution = caution + x[..., DAY + 1].amax(-1, keepdim=True) * 5.0
        shut = x[..., DAY + 2].amax(-1) > 0.5
        closes, opens = x[..., DAY + 3].amax(-1) * 600.0, x[..., DAY + 4].amax(-1) * 600.0
        if bool((x[..., DAY] > 0.5).any()):
            urgent = (x[..., DAY] > 0.5) & mask & ~on_loc  # in an emergency, and not yet on the final approach
    side = torch.where(lat >= 0, 1.0, -1.0)
    via_d = torch.hypot(along - 14.6, lat - 6.0 * side) + 4.61 + 14.0
    via_b = torch.hypot(along - 13.6, lat - 1.5 * side) + 14.0
    togo = torch.where(along >= 13.6, torch.minimum(via_d, via_b), via_d)
    togo = torch.where(on_loc, along.clamp(min=0.0), togo)
    if n >= 6:  # nearly on the final and pointing along it (about to catch it): the miles along it
        closing = (x[..., 7] > 0.5) & (lat.abs() < 3.0) & (along > 0.0) & (along < 20.0) & ~on_loc
        togo = torch.where(closing, along + lat.abs(), togo)
    big = torch.full_like(togo, 1e6)
    queue = togo if nearer is None else (togo - nearer).clamp(min=0.0)  # (where it stands in the queue)
    t = torch.where(mask, queue, big)
    diff = t.unsqueeze(-1) - t.unsqueeze(-2)  # [.., i, j]: how much further i has to go than j
    valid = mask.unsqueeze(-1) & mask.unsqueeze(-2)
    ahead = (diff > 0) & valid
    rank = ahead.sum(-1).float()
    gap_ahead = torch.where(ahead, diff, big.unsqueeze(-1).expand_as(diff)).amin(-1).clamp(max=20.0)
    behind = (diff < 0) & valid
    gap_behind = torch.where(behind, -diff, big.unsqueeze(-1).expand_as(diff)).amin(-1).clamp(max=20.0)
    if torch.is_tensor(caution) or caution:
        gap_ahead = torch.where(ahead.any(-1), (gap_ahead - caution).clamp(min=0.0), gap_ahead)
    out = [togo / 50.0, rank / 10.0, gap_ahead / 10.0, gap_behind / 10.0]
    if n >= 6:
        eta = torch.where(on_loc, 23.0, 18.0) * queue  # seconds to fly there
        heavy = x[..., N_SEEN - 1] > 0.5
        order = torch.argsort(t, dim=-1)  # nearest first; those not there last
        eta_s, heavy_s, mask_s = eta.gather(-1, order), heavy.gather(-1, order), mask.gather(-1, order)
        slots = []
        last = torch.full_like(eta_s[..., 0], -1e6)
        longer = 24.0 * (caution.squeeze(-1) if torch.is_tensor(caution) else caution)
        if urgent is not None:  # the nearest aircraft in an emergency: when it could be there (1e6: there is none)
            urgent_s = urgent.gather(-1, order)
            first = torch.where(urgent & mask, eta, big).amin(-1)
            room = 84.0 + longer
        for k in range(eta_s.shape[-1]):
            slot_k = torch.maximum(eta_s[..., k], last)
            if shut is not None:  # no landing while the runway is closed: as it opens again
                slot_k = torch.where(shut & (slot_k >= closes) & (slot_k < opens), opens, slot_k)
            if urgent is not None:
                # An aircraft in an emergency lands when it can fly there; any other whose landing would fall
                # within a gap of that lands a gap after it instead, and those behind it follow.
                clash = ~urgent_s[..., k] & (slot_k > first - room) & (slot_k < first + room)
                slot_k = torch.where(clash, first + room, slot_k)
                slot_k = torch.where(urgent_s[..., k], eta_s[..., k], slot_k)
            slots.append(slot_k)
            apart = torch.where(heavy_s[..., k], 124.0, 84.0) + longer
            if urgent is not None:
                last = torch.where(mask_s[..., k], torch.maximum(slot_k + apart, last), last)
            else:
                last = torch.where(mask_s[..., k], slot_k + apart, last)
        slot_s = torch.stack(slots, -1)
        slot = torch.zeros_like(eta).scatter(-1, order, slot_s)
        out += [((slot - eta) / 300.0).clamp(max=4.0), (slot / 600.0).clamp(max=4.0)]
    if n >= 11:
        # Its stack (the nearer of the two): how many aircraft are in it (within 8 NM of the fix, at 6,500 ft or
        # above), the highest level in use there, and the height to the nearest of them below it and above it. The
        # levels in a stack are what keeps the aircraft in it apart; a pupil without these put two at one level.
        alt = x[..., 2] * 15000.0
        d1, d2 = x[..., N_SEEN - 10] * 40.0, x[..., N_SEEN - 7] * 40.0
        fix = (d2 < d1).long()  # which stack is its own
        near = torch.minimum(d1, d2)
        zone = mask & (near < 8.0) & (alt >= 6500.0) & ~on_loc
        same = (fix.unsqueeze(-1) == fix.unsqueeze(-2)) & zone.unsqueeze(-2)  # [.., i, j]: j is in i's stack
        not_me = ~torch.eye(x.shape[-2], dtype=torch.bool, device=x.device)
        same = same & not_me
        count = same.sum(-1).float()
        top = torch.where(same, alt.unsqueeze(-2).expand_as(diff), torch.zeros_like(diff)).amax(-1)
        dz = alt.unsqueeze(-1) - alt.unsqueeze(-2)  # how much higher i is than j
        far_ft = torch.full_like(dz, 9000.0)
        below = torch.where(same & (dz > 300.0), dz, far_ft).amin(-1).clamp(max=5000.0)
        above = torch.where(same & (dz < -300.0), -dz, far_ft).amin(-1).clamp(max=5000.0)
        shared = (same & (dz.abs() <= 300.0)).any(-1).float()  # another aircraft of its stack at its own level
        out += [count / 5.0, top / 15000.0, below / 5000.0, above / 5000.0, shared]
    if n >= 13:
        # The aircraft just ahead of it in miles to go: the room it has to spare behind it (the gap less the spacing
        # it needs: 3 NM, 5 behind a heavy if it is not one itself, 4 if it is; and half a mile) and how fast it is
        # closing on it (its ground speed less the other's). On the final that is the spacing itself; a pupil without
        # these lost most of what it still lost between two aircraft on the final or one being turned onto it.
        lead = torch.where(ahead, diff, big.unsqueeze(-1).expand_as(diff)).argmin(-1)  # the one just ahead
        has = ahead.any(-1)
        heavy = x[..., N_SEEN - 1] > 0.5
        lead_heavy = heavy.gather(-1, lead)
        need = 3.5 + torch.where(lead_heavy, torch.where(heavy, 1.0, 2.0), torch.zeros_like(togo))
        gs = x[..., 5] * 400.0
        spare = torch.where(has, (gap_ahead - need).clamp(-10.0, 10.0), torch.full_like(togo, 10.0))
        closing_kt = torch.where(has, (gs - gs.gather(-1, lead)).clamp(-200.0, 200.0), torch.zeros_like(togo))
        out += [spare / 10.0, closing_kt / 100.0]
    if n >= 17:
        # The levels of its stack as they have been given out, for an aircraft sent to a stack or not yet told
        # anything. The stack cues above go by where the aircraft are, and a level is taken from the moment it is
        # given: a pupil without these gave one level to two aircraft of a full stack. Its place in the stack's queue
        # (how many aircraft of the stack are cleared to a level below its own; all that have a level, if it has none
        # yet); the lowest level from that place up that is free for it (every aircraft
        # below it within 6 NM has left it by 950 ft, and so has every level a lower aircraft holding there is cleared
        # to); how far down from its cleared level that is; and whether another aircraft of its stack is cleared to
        # its own level.
        tgt = x[..., 12] * 15000.0
        to_w = (x[..., N_SEEN + 2] > 0.5) | (x[..., N_SEEN + 4] > 0.5)
        to_t = (x[..., N_SEEN + 3] > 0.5) | (x[..., N_SEEN + 5] > 0.5)
        of_stack = mask & (to_w | to_t | (x[..., N_SEEN] > 0.5)) & ~on_loc
        own = torch.where(to_w, torch.zeros_like(fix), torch.where(to_t, torch.ones_like(fix), fix))
        has_level = x[..., N_SEEN + N_MODE + 2] > 0.5  # it has been given a level
        member = of_stack & has_level & (tgt >= 6500.0)
        mine = (own.unsqueeze(-1) == own.unsqueeze(-2)) & member.unsqueeze(-2) & not_me  # [.., i, j]: j is of i's stack
        tgt_i, tgt_j, alt_i, alt_j = tgt.unsqueeze(-1), tgt.unsqueeze(-2), alt.unsqueeze(-1), alt.unsqueeze(-2)
        idx = torch.arange(x.shape[-2], device=x.device)
        first = idx.unsqueeze(-1) > idx.unsqueeze(-2)  # j comes before i in the rows: what settles a tie
        level_tie = (tgt_j - tgt_i).abs() <= 500.0
        alt_tie = (alt_j - alt_i).abs() <= 100.0
        lower = (tgt_j < tgt_i - 500.0) | (level_tie & ((alt_j < alt_i - 100.0) | (alt_tie & first)))
        before = mine & (lower | ~has_level.unsqueeze(-1))
        place = 7000.0 + 1000.0 * before.sum(-1).float()
        dist = torch.hypot(along.unsqueeze(-1) - along.unsqueeze(-2), lat.unsqueeze(-1) - lat.unsqueeze(-2))
        others = valid & not_me
        near_below = others & (dist < 6.0) & (alt_j < alt_i - 50.0)
        to_my_fix = torch.where(own.unsqueeze(-1) == 0, d1.unsqueeze(-2), d2.unsqueeze(-2))  # j's distance from i's fix
        held_below = others & (x[..., 19] > 0.5).unsqueeze(-2) & (to_my_fix < 10.0) & (tgt_j < alt_i - 50.0)
        zero = torch.zeros_like(dist)
        need = torch.maximum(torch.where(near_below, alt_j + 950.0, zero).amax(-1),
                             torch.where(held_below, tgt_j + 950.0, zero).amax(-1))
        free = torch.maximum(place, torch.ceil(need / 1000.0) * 1000.0)
        free = torch.minimum(free, torch.maximum(tgt, place))
        taken = (mine & ((tgt_j - tgt_i).abs() < 900.0)).any(-1).float()
        on = of_stack.float()
        out += [on * ((tgt - free) / 5000.0).clamp(-1.0, 1.0), on * free / 15000.0, on * (place - 7000.0) / 5000.0,
                on * taken]
    out = torch.stack(out, -1)
    return torch.where(mask.unsqueeze(-1), out, torch.zeros_like(out))


def heading_offsets() -> tuple[float, float]:
    """For 26L and 08R: how far the first heading class (the runway's course on the 5 degree magnetic grid) is from
    the runway's course itself, in degrees."""
    ap = airport()
    return tuple(geometry(r)["c5"] - ap.true_to_magnetic(ap.runways[r].course_true) for r in ("26L", "08R"))


def retold(row: np.ndarray, old, new, offsets: tuple[float, float]) -> None:
    """One aircraft's row straight after an instruction, before it has moved: what it has been told (``new``; it was
    ``old``) and what it is now cleared to. The pupil speaks to one aircraft at a time, and each instruction is made
    knowing those just given."""
    k = N_SEEN
    row[k:k + N_MODE] = 0.0
    row[k + new[0]] = 1.0
    h = math.radians((new[1] - 1) * 5.0)
    row[k + N_MODE:k + N_MODE + 6] = [math.sin(h) if new[1] else 0.0, math.cos(h) if new[1] else 0.0,
                                      float(new[2] > 0), (new[2] + 1) * 1000.0 / 15000.0 if new[2] else 0.0,
                                      float(new[3] > 0), (150.0 + 10.0 * new[3]) / 300.0 if new[3] else 0.0]
    if new[2] and new[2] != old[2]:
        level = (new[2] + 1) * 1000.0
        row[12], row[14] = level / 15000.0, (row[2] * 15000.0 - level) / 5000.0
    if new[3] and new[3] != old[3]:
        row[13] = (150.0 + 10.0 * new[3]) / 300.0
    if new[0] == 1 and new[1] and (new[1] != old[1] or old[0] != 1):
        rel = math.radians((new[1] - 1) * 5.0 + offsets[int(row[32] > 0.5)])
        row[10], row[11] = math.sin(rel), math.cos(rel)
    if new[0] != old[0]:
        row[19] = float(new[0] in (4, 5))  # flying a hold
        row[15] = float(new[0] == 6)  # cleared for the approach


AHEAD_S, STEP_S = 300.0, 10.0  # trouble ahead: how far ahead is looked for it, and the seconds between two steps


def trouble_ahead(d: dict, horizon_s: float = AHEAD_S) -> np.ndarray:
    """For each aircraft at each step of a recording: is it in a loss of separation, and is it going around, at
    some moment in the next ``horizon_s`` seconds of the same flight? Worked out from the recording alone: the
    places and heights in the later steps' rows say when two aircraft were inside the minimum (as the training
    world counts it: 3 NM and 1,000 ft, 2.5 NM for two on the localiser inside 10 NM, not the runway's own rules
    inside 2 NM), and an aircraft is followed from one step to the next by where it is. A recording is flown, so
    nothing has to be flown again to know how each picture turned out: this is what a judge of trouble ahead can
    be taught from. Returns [steps, aircraft, 2] (loss of separation ahead, go-around ahead), 0 or 1."""
    x, m, sid = d["x"], d["m"], d["sid"]
    S, N = m.shape
    along, lateral, alt = x[..., 0] * 40.0, x[..., 1] * 40.0, x[..., 2] * 15000.0
    loc, around = x[..., 16] > 0.5, x[..., 20] > 0.5
    now = np.zeros((S, N), dtype=bool)
    for i in range(0, S, 4096):
        s = slice(i, i + 4096)
        dist = np.hypot(along[s, :, None] - along[s, None, :], lateral[s, :, None] - lateral[s, None, :])
        both = m[s, :, None] & m[s, None, :] & ~np.eye(N, dtype=bool)
        on_final = loc[s, :, None] & loc[s, None, :]
        near = np.maximum(along[s, :, None], along[s, None, :])
        need = np.where(on_final & (near < 10.0), 2.5, 3.0) - 0.1
        lost = both & (np.abs(alt[s, :, None] - alt[s, None, :]) < 900.0) & ~(on_final & (near < 2.0)) & (dist < need)
        now[s] = lost.any(-1)
    steps = int(round(horizon_s / STEP_S))
    far = steps + 1
    to = np.full((S, N, 2), far, dtype=np.int32)  # steps until its next loss of separation, and its next go-around
    for k in range(S - 1, -1, -1):
        if k + 1 < S and sid[k + 1] == sid[k]:
            # the same aircraft in the next step: the nearest row there, if it is near enough to be it
            gap = np.hypot(along[k, :, None] - along[k + 1, None, :], lateral[k, :, None] - lateral[k + 1, None, :])
            gap = np.where(m[k + 1][None, :] & (np.abs(alt[k, :, None] - alt[k + 1, None, :]) < 700.0), gap, 1e9)
            j = gap.argmin(-1)
            same = m[k] & (gap[np.arange(N), j] < 1.5)
            to[k] = np.where(same[:, None], np.minimum(to[k + 1][j] + 1, far), far)
        to[k, now[k] & m[k], 0] = 0
        to[k, around[k] & m[k], 1] = 0
    return ((to <= steps) & m[..., None]).astype(np.float32)


def landing_order(x: np.ndarray, m: np.ndarray) -> np.ndarray:
    """The aircraft of each step in the order of their miles to go (those not there last): the order the pupil speaks
    to them in."""
    out = []
    for i in range(0, len(x), 4096):
        xs, ms = torch.from_numpy(x[i:i + 4096]), torch.from_numpy(m[i:i + 4096])
        togo = cues(xs, ms, 6)[..., 0].numpy()
        out.append(np.argsort(np.where(m[i:i + 4096], togo, 1e9), axis=1, kind="stable"))
    return np.concatenate(out)


def in_turn(d: dict) -> dict:
    """Recorded steps as the pupil meets them speaking to one aircraft at a time. It goes through the aircraft twice,
    each time in the order of their miles to go: first for what each is to be doing (on its way to a stack, holding,
    on a heading, cleared for the approach), and an aircraft whose answer to that changes is told everything there
    and then; then through the others for their headings, levels and speeds. Each answer is learnt from the picture
    as it stands once those before it have had theirs (their rows retold), as the teacher's own are made: it releases
    an aircraft from a stack, then brings the next one down. A step where k aircraft are told something becomes up to
    k + 1 pictures; ``wm`` marks the aircraft whose first answer is learnt from a picture, ``w`` those whose others
    are."""
    x, m, y, prev = d["x"], d["m"], d["y"], d["prev"]
    order = landing_order(x, m)
    chg = (y != prev).any(-1) & m
    offsets = heading_offsets()
    w, wm = m.copy(), m.copy()
    more = {k: [] for k in (*d, "w", "wm")}
    n_ac = m.shape[1]

    def tell(pics, b, i):  # the next picture: aircraft i has its answer
        rows, pv = pics[-1][0].copy(), pics[-1][1].copy()
        retold(rows[i], pv[i], y[b, i], offsets)
        pv[i] = y[b, i]
        pics.append([rows, pv, np.zeros(n_ac, dtype=bool), np.zeros(n_ac, dtype=bool)])

    for b in np.nonzero(chg.any(1))[0]:
        seq = [i for i in order[b] if m[b, i]]
        pics = [[x[b], prev[b], np.zeros(n_ac, dtype=bool), np.zeros(n_ac, dtype=bool)]]  # rows, told, wm, w
        for i in seq:
            pics[-1][2][i] = True
            if y[b, i, 0] != prev[b, i, 0]:
                pics[-1][3][i] = True
                tell(pics, b, i)
        for i in seq:
            if y[b, i, 0] != prev[b, i, 0]:
                continue
            pics[-1][3][i] = True
            if chg[b, i]:
                tell(pics, b, i)
        wm[b], w[b] = pics[0][2], pics[0][3]
        for rows, pv, a_m, a_w in pics[1:]:
            if a_m.any() or a_w.any():
                for k in d:
                    more[k].append(rows if k == "x" else pv if k == "prev" else d[k][b])
                more["w"].append(a_w)
                more["wm"].append(a_m)
    out = {**d, "w": w, "wm": wm}
    if more["x"]:
        out = {k: np.concatenate([out[k], np.stack(more[k])]) for k in out}
    return out


class Pupil(nn.Module):
    """A row for each aircraft in (and the order cues worked out from them), attention between the rows, and for
    each aircraft out: what it should be doing (mode, heading, level, speed), whether to expedite, and (to help it
    learn: neither is used when it flies) the teacher's stage for it and the time to its landing slot in the
    teacher's plan."""

    def __init__(self, d: int = 128, layers: int = 3, heads: int = 4, n_cues: int = N_CUES, n_eyes: int = 0):
        super().__init__()
        self.seq = n_cues  # how many order cues
        self.register_buffer("n_day", torch.tensor(N_DAY))  # the day's columns it has (saved with it: load_model)
        self.caution = 0.0  # flying alone: see cues
        self.inp = nn.Sequential(nn.Linear(N_FEATURES + self.seq, d), nn.ReLU(), nn.Linear(d, d))
        layer = nn.TransformerEncoderLayer(d, heads, 2 * d, dropout=0.0, batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.out = nn.ModuleDict({k: nn.Linear(d, n) for k, n in HEADS})
        self.exp = nn.Linear(d, 1)
        self.stage = nn.Linear(d, len(STAGES))
        self.slot = nn.Linear(d, 1)  # the time to its landing slot in the teacher's plan: something more to learn from
        # A judge of trouble ahead (trouble_ahead): for each aircraft, a loss of separation and a go-around in the
        # next five minutes. Not used when it flies; learnt beside its answers where fit is asked to (risk_weight).
        self.risk = nn.Linear(d, 2)
        # Eyes for the departures in the air, the other traffic and pairs of arrivals (approach.ai.traffic.columns, after
        # the row's own columns): until it had them (22 December 2026) the network had never been shown an aircraft it
        # does not control. What they add to its answers starts at nothing (open_eyes), and is nothing for an aircraft
        # they show nothing for: taught alone, with the rest of the network left as it is (learn4 --eyes-only), they
        # cannot spoil its ordinary flying. (The first network with eyes, taught all through, had drifted 25 times as
        # far from it as round 3's had, and flew eight hours with 15 go-arounds against 2.)
        self.n_eyes = n_eyes
        if n_eyes:
            self.eyes = nn.Sequential(nn.Linear(d + n_eyes, 256), nn.ReLU(), nn.Linear(256, 256), nn.ReLU(),
                                      nn.Linear(256, sum(n for _, n in HEADS) + 1))
            nn.init.zeros_(self.eyes[-1].weight)
            nn.init.zeros_(self.eyes[-1].bias)

    def forward(self, x: torch.Tensor, mask: torch.Tensor):
        x, seen = x[..., :N_FEATURES], x[..., N_FEATURES:]
        if self.seq:
            x = torch.cat([x, cues(x, mask, self.seq, self.caution, getattr(self, "nearer", None))], -1)
        h = self.enc(self.inp(x), src_key_padding_mask=~mask)
        out = {k: head(h) for k, head in self.out.items()}
        exp = self.exp(h).squeeze(-1)
        if self.n_eyes:
            more = self.eyes(torch.cat([h, seen], -1)) * (seen != 0).any(-1, keepdim=True)
            *parts, hurry = more.split([n for _, n in HEADS] + [1], -1)
            out = {k: out[k] + part for (k, _), part in zip(HEADS, parts)}
            exp = exp + hurry.squeeze(-1)
        out["slot"] = self.slot(h).squeeze(-1)
        out["risk"] = self.risk(h)
        return out, exp, self.stage(h)


# ---- flying --------------------------------------------------------------------------------------------------
class Pair(nn.Module):
    """Two pupils flown as one. ``ordinary`` answers every picture in which nothing is out of the ordinary;
    ``surprise`` answers every picture in which some aircraft's row says otherwise: an emergency declared, a landing
    rate told, a closure told (the day's first five columns; the weather's are not looked at). So ordinary traffic is
    flown exactly as ``ordinary`` flies it alone, and what ``surprise`` was taught is used only while it applies:
    a network taught the surprises flew them better and ordinary busy hours a little worse than the network it was
    taught from (7 December).

    ``emergencies`` False: an emergency is not one of them (the first of the five columns is not looked at), so
    ``ordinary`` answers through it. With an emergency in every session, ``ordinary`` with trying's look for one had
    no loss of separation in eight busy hours, and the pair one, with ten minutes an arrival more in session 6 where
    ``surprise`` told two aircraft of one stack to swap levels (7 December)."""

    def __init__(self, ordinary: nn.Module, surprise: nn.Module, emergencies: bool = True, changes: bool = True):
        super().__init__()
        self.ordinary, self.surprise = ordinary, surprise
        self.first = DAY if emergencies else DAY + 1  # the first of the day's columns looked at
        # changes False: a closure that does not open again within the half hour the row shows (the old runway's end
        # at a change of runway) is not one of them either, so ``ordinary`` answers through a change and still sees
        # it: its order cues reckon no landing on the closed runway. Shown nothing (--change-unseen), the network
        # kept had 21 losses of separation flying session 35 alone with a change, against 12 shown it; with trying,
        # 2 losses and 7 go-arounds against none and 2 (7 December).
        self.changes = changes
        self.seq, self.judges = ordinary.seq, False
        self.n_eyes = max(getattr(ordinary, "n_eyes", 0), getattr(surprise, "n_eyes", 0))
        self.eval()

    @property
    def nearer(self):
        return self.ordinary.nearer

    @nearer.setter
    def nearer(self, value) -> None:
        self.ordinary.nearer = self.surprise.nearer = value

    def out_of_the_ordinary(self, x: torch.Tensor, mask: torch.Tensor) -> bool:
        cols = x[..., getattr(self, "first", DAY):DAY + 5].abs()
        if not getattr(self, "changes", True):  # (a closure that never opens again in the row's half hour: a change)
            lasting = (x[..., DAY + 4] >= CLOSURE_SHOWN_S / 600.0 - 1e-6).unsqueeze(-1)
            keep = torch.ones_like(cols)
            keep[..., DAY + 2 - getattr(self, "first", DAY):] = 0.0
            cols = torch.where(lasting, cols * keep, cols)
        return bool((cols.sum(-1) * mask).sum() > 0)

    def forward(self, x: torch.Tensor, mask: torch.Tensor):
        return (self.surprise if self.out_of_the_ordinary(x, mask) else self.ordinary)(x, mask)


class Blend(nn.Module):
    """Several pupils fitted alike (the same lessons, other seeds: fit --seed) flown as one: for each aircraft, each
    answer's logits are the average of theirs. Teaching round 2 (19 December) found that the seed of a fit alone,
    the lessons the same, changed a great deal on the changes of runway (none of the 32 hours' losses of separation
    with one seed against 7 with another, over 29 of them); a blend is the usual way to make a network less erratic
    in pictures it rarely saw. It answers more slowly, once for each of them."""

    def __init__(self, members: list[nn.Module]):
        super().__init__()
        self.members = nn.ModuleList(members)
        self.seq, self.judges = members[0].seq, False
        self.n_eyes = max(getattr(m, "n_eyes", 0) for m in members)
        self.eval()

    @property
    def nearer(self):
        return getattr(self.members[0], "nearer", None)

    @nearer.setter
    def nearer(self, value) -> None:
        for m in self.members:
            m.nearer = value

    @property
    def caution(self) -> float:
        return self.members[0].caution

    @caution.setter
    def caution(self, value: float) -> None:
        for m in self.members:
            m.caution = value

    def forward(self, x: torch.Tensor, mask: torch.Tensor):
        each = [m(x, mask) for m in self.members]
        out = {k: torch.stack([e[0][k] for e in each]).mean(0) for k in each[0][0]}
        return out, torch.stack([e[1] for e in each]).mean(0), torch.stack([e[2] for e in each]).mean(0)


class Flight:
    """The session's controller: the pupil's instructions for its aircraft, the teacher's for the rest, and for every
    aircraft at every step the mark: what the teacher would have it doing. ``model`` None: the teacher controls every
    aircraft. ``noise``: the chance, for each aircraft on a heading at each step, of a disturbance: its next heading,
    level or speed from the teacher kept back for up to 40 s, half the time with a wrong one given first; the marks
    then show the teacher putting it right."""
    name = "pupil"

    def __init__(self, model, teacher, runway: str, session, share: float, rng: random.Random, noise: float = 0.0,
                 drill: float = 0.0, steady: float = 1.0, caution: float = 0.0, explore: float = 0.0,
                 turn_in: str = "heading", no_climbs: bool = False):
        self.model, self.teacher, self.session, self.rng, self.noise = model, teacher, session, rng, noise
        # no_climbs: the pupil does not tell an arrival to climb (_no_climb), and Trying does not try a climb
        # (Trying.alternatives). Real controllers all but never do: on the 46 training days 12 of 16,000 arrivals
        # climbed 800 ft or more from 2,500 ft or above, at about 850 ft/min, where the pupil trying before it
        # speaks climbs about one arrival in six of a hard hour, and several losses of separation traced had a
        # climb in them (an aircraft climbing slowly through the level of one coming down).
        self.no_climbs = no_climbs
        # turn_in "track" (the pupil flying, one aircraft at a time): the heading it gives an aircraft cleared for
        # the approach is taken as the track it wants over the ground, and the heading that makes that track in the
        # wind at the aircraft is what is said (on the 5 degree grid), as a controller allows for drift on a closing
        # heading. What the aircraft "has been told" stays the pupil's own answer, so its picture is as it learnt it.
        # The pupil learnt from a teacher that turned every aircraft onto the same heading whatever the wind; taught
        # the headings the teacher gives now (the same recordings, each turn-in put as the planner's
        # intercept="track" gives it) it flew a storm evening without a go-around where it had 12, and the 48
        # practice sessions with 56 against 34: it had never been shown an aircraft flying a corrected heading.
        self.turn_in = turn_in
        self.nominal: dict[int, float] = {}  # a turn-in instruction sent this look -> the heading the pupil answered
        self.share = 1.0 if model is None or noise else share  # (disturbed flights are the teacher's)
        self.geo = geometry(runway)
        self.done, self.want = Standing(self.geo), Standing(self.geo)  # as told; as the teacher has said
        self.owner: dict[str, str] = {}
        self.forced: dict[str, dict[int, tuple[int, float]]] = {}  # Trying: cs -> kind of answer -> (answer, until)
        self.off_stack: dict[str, float] = {}  # Trying's look for an idle runway: cs -> kept off its stack until
        self.on_way: dict[str, float] = {}  # Trying's look for a way straight in: cs -> on its way in until
        self.closing: dict[str, list] = {}  # Trying's look for a shorter final: cs -> [heading, until, side of the line]
        self.hurry: dict[str, float] = {}  # Trying's way straight in: cs -> told to expedite its descent until
        self.way_plan: dict[str, float] = {}  # Trying's slowed way straight in: cs -> slowed towards the line until
        self.waits: dict[str, tuple[str, float]] = {}  # Trying's room for a way in: cs -> (the aircraft it waits for, until)
        self.expediting: dict[str, bool] = {}
        self.marked: dict[int, tuple] = {}  # an instruction of the teacher's this look -> what it changed in its marks
        self.undo: dict[int, tuple] = {}  # instruction sent this look -> what its aircraft had been told before
        self.mine: set[int] = set()
        self.open = None  # the step whose marks are still to be set
        self.said: dict[str, dict] = {}  # the teacher's headings, levels and speeds this step, passed on or not
        self.withheld: dict[tuple, float] = {}  # (aircraft, kind) -> until when the teacher's are kept back (noise)
        self.noisy: dict[int, tuple] = {}  # a disturbance sent this look -> (aircraft, kind)
        self.samples: list[dict] = []
        self.judged: dict[str, float] = {}  # the judge's mark for each aircraft at the last step (a network with one)
        self.orders: list[list[str]] = []  # the aircraft of each step, in the order of its rows
        self.blocked = self.spoken = self.disturbed = 0
        self.real_floors = float(os.environ.get("APPROACH_REAL_FLOORS") or 0.0)  # (see _above_real)
        self.floored = 0  # how many times a level wanted was raised for it, or left out
        self.guide = os.environ.get("APPROACH_TRAFFIC_GUIDE", "")  # (see _clear_of_traffic) "known", "real" or off
        # APPROACH_GUIDE_PAIRS_S (off): a loss of separation with another arrival this soon is the guide's business too
        self.guide_pairs_s = float(os.environ.get("APPROACH_GUIDE_PAIRS_S") or 0.0)
        # APPROACH_GUIDE_MILES (0): what a mile more to go counts as when it picks a turn (approach.ai.traffic.guide)
        self.guide_miles = float(os.environ.get("APPROACH_GUIDE_MILES") or 0.0)
        # APPROACH_GUIDE_SPREAD_S (GUIDE_SPREAD_S): for this long ahead the traffic may be at any height aircraft like it had by then
        self.guide_spread_s = float(os.environ.get("APPROACH_GUIDE_SPREAD_S") or 0.0)
        # APPROACH_GUIDE_YIELDS=1 (off): it leaves alone an aircraft the look-ahead has just told something of its own
        self.guide_yields = os.environ.get("APPROACH_GUIDE_YIELDS", "") == "1"
        # APPROACH_GUIDE_STEPS_IN_S (GUIDE_STEPS_IN_S): but not where a loss of separation with the traffic is foreseen this soon: the
        # look-ahead flew its copies with the likeliest guess of the traffic, and what it said stands for up to five minutes
        self.guide_steps_in_s = float(os.environ.get("APPROACH_GUIDE_STEPS_IN_S") or 0.0)
        # APPROACH_GUIDE_STICKS_S (off): what it has said stands so long, unless that leads into something itself
        self.guide_sticks_s = float(os.environ.get("APPROACH_GUIDE_STICKS_S") or 0.0)
        self.guide_said: dict[str, tuple] = {}  # cs -> (what the aircraft is doing, heading and level it said, until when)
        # APPROACH_GUIDE_ROOM_NM (GUIDE_ROOM_NM): so much more room from the traffic, a minute ahead and further (traffic.Ahead)
        self.guide_room_nm = float(os.environ.get("APPROACH_GUIDE_ROOM_NM") or 0.0)
        self.held_lapses = bool(os.environ.get("APPROACH_HELD_LAPSES"))  # (see _answers_held)
        self.guided = 0  # how many answers it changed
        self.guide_says: list[dict] = []  # and which: what was wanted, what it made of it (classes: doing, heading, level)
        self.stepped_in = 0  # and how many of the look-ahead's among them
        # APPROACH_FINAL_ROOM_NM (off): on the final, no faster than lands it its minimum and this behind the one ahead
        room = os.environ.get("APPROACH_FINAL_ROOM_NM", "")
        self.final_room_nm = float(room) if room else None  # (approach.ai.traffic.final_speed)
        self.slowed = 0
        # eyes for the traffic (Pupil.eyes): how many columns the network has, or APPROACH_EYES=1 to note them for lessons
        self.n_eyes = getattr(model, "n_eyes", 0)
        self.note_eyes = bool(self.n_eyes) or os.environ.get("APPROACH_EYES", "") == "1"
        # a pupil with the stack levels among its cues learnt speaking to one aircraft at a time, and flies so
        self.one = model is not None and model.seq >= TURNS_FROM
        self.offsets = heading_offsets()
        # steady: a standing level, a faster speed, or a heading by 15 degrees or less, is given only when it is
        # this many times as likely as the one standing (1: whenever it is the likeliest)
        self.steady = steady
        # explore (the pupil alone, practising): the chance, an aircraft a look, that one of its answers is drawn from
        # the answers the pupil thinks likely instead of being the likeliest. Flights of the same session then differ,
        # and the ones that score best can be learnt from.
        self.explore = explore if not noise else 0.0
        self.sid = -1  # the session's number, kept with every step
        self.torch_rng = torch.Generator().manual_seed(rng.randrange(1 << 30)) if self.explore else None
        # caution (the pupil flying alone): it is shown each gap behind the aircraft ahead as this many miles less
        # than it is (see cues)
        if model is not None and not noise:
            model.caution = caution
        # (A landing rate told, approach.wake.RATE_NM, is among the day's columns of every row, and the cues show
        # each gap smaller by what it asks beyond the radar minimum, on top of ``caution``: see cues.)
        self.late = 0.3 if noise else 0.0  # noise: the chance that a step that can't be taken back is given late
        self.late_done: set[str] = set()
        self.pupil_want: dict[str, list[int]] = {}  # what the pupil wants each aircraft doing, this step
        self.restore: dict[str, float] = {}  # aircraft the pupil has had a turn with -> when the teacher takes it back
        self.pupil_disturbed = 0
        # drill (disturbed flights): the chance, an aircraft a step, that one established on the final approach is
        # made to go around, for the teacher to be seen bringing it back round. A pupil that had seldom seen it
        # flew go-arounds in circles over the runway.
        self.drill = drill if noise else 0.0
        self.drilled: set[str] = set()
        # stall_s (fly --stall-guard, off: 0): an aircraft of the pupil's that has held for this long, the lowest
        # holding, with the runway open and no aircraft that is not holding nearer the runway than it, is the
        # teacher's from then on, and the teacher brings it in (test session 41 of 9 December 2026: the trial-world
        # network left the last aircraft of a quiet hour holding at TIMBA for 25 minutes with nothing else in the air)
        self.stall_s = 0.0
        self.hold_since: dict[str, float] = {}
        self.stalls: list[tuple[float, str]] = []
        self.avoid = False  # fly --avoid: avoiding action on a loss of separation coming (see decide)
        # step_stacks (fly --stack-steps, off): an aircraft of the pupil's holding at a stack is stepped down a
        # thousand feet where the level below it is free, the lowest first, one a stack at a look (_stack_steps), as
        # a controller works a stack as a ladder. Traced on the change and closed-runway hours (11 December 2026),
        # every aircraft that left a stack out of turn after a real hold was the lowest there, under aircraft that
        # had come before it and sat at FL100 to FL130 for ten or twenty minutes, never brought down.
        self.step_stacks = False
        self.steps: list[tuple[float, str, float]] = []
        self.avoided: list[tuple] = []
        self.avoid_ids: set[int] = set()
        for e in session.log.events:  # a session's first minutes are the planner's (until an aircraft is in the
            if e.get("kind") == "instruction":  # sequence): what it told the aircraft then is standing too
                self.done.apply(e["cs"], e["instr"], e["value"])
                self.want.apply(e["cs"], e["instr"], e["value"])
                if e["instr"] == "expedite":
                    self.expediting[e["cs"]] = True

    def _stall_guard(self, t: float, views: list) -> None:
        """stall_s: hand a stalled aircraft to the teacher (see __init__)."""
        world = self.session.world
        held = {v.cs: v for v in views if getattr(world.pilots.get(v.cs), "hold_fix", None)
                and getattr(world.pilots.get(v.cs), "hold_state", "") != "to_fix"}
        for cs in list(self.hold_since):
            if cs not in held:
                del self.hold_since[cs]
        for cs in held:
            self.hold_since.setdefault(cs, t)
        if not held or world.runway_closed():
            return
        lowest = min(held.values(), key=lambda v: v.alt_ft)
        if self.owned_by(lowest.cs) != "pupil" or t - self.hold_since[lowest.cs] < self.stall_s:
            return
        far = math.hypot(lowest.x, lowest.y)
        if any(v.cs not in held and math.hypot(v.x, v.y) < far for v in views):
            return  # something is ahead of it
        self.owner[lowest.cs] = "teacher"
        self.stalls.append((t, lowest.cs))

    def owned_by(self, cs: str) -> str:
        if cs not in self.owner:
            self.owner[cs] = "teacher" if self.rng.random() < self.share else "pupil"
        return self.owner[cs]

    def _teacher(self, instr: Instruction, t: float) -> bool:
        """Take in an instruction of the teacher's; whether to pass it on to the aircraft."""
        self.marked[id(instr)] = self.want.apply(instr.callsign, instr.kind, instr.value)
        if instr.kind in ("heading", "altitude", "speed"):
            self.said.setdefault(instr.callsign, {})[instr.kind] = instr.value
        if instr.kind == "expedite":
            self.expediting[instr.callsign] = True
        if self.owned_by(instr.callsign) != "teacher":
            return False
        cs = instr.callsign
        if (self.noise and instr.kind == "heading" and t >= self.withheld.get((cs, "heading"), -1e9)
                and cs not in self.late_done):
            # Noise: the steps that can't be taken back, given late. Leaving a stack (or the way to it) and a turn of
            # 45 degrees or more are now and then kept back 10 to 30 s, with the level and speed that go with them:
            # the marks meanwhile say what the teacher wants, so the pupil is shown that a step it has missed is
            # still to be taken.
            s = self.done.get(cs)
            h = hdg_class(instr.value, self.geo)
            leaving = s[0] != 1
            big = s[0] == 1 and s[1] and min((h - s[1]) % 72, (s[1] - h) % 72) >= 9
            if (leaving or big) and self.rng.random() < self.late:
                until = t + self.rng.choice((10, 20, 30))
                for kind in ("heading", "altitude", "speed"):
                    self.withheld[(cs, kind)] = until
                self.disturbed += 1
            if leaving or big:
                self.late_done.add(cs)  # (decided once for this step: it asks again at every look)
        elif instr.kind == "heading" and cs in self.late_done and t >= self.withheld.get((cs, "heading"), -1e9):
            self.late_done.discard(cs)
        return t >= self.withheld.get((cs, instr.kind), -1e9)

    def teacher_says(self, instr: Instruction) -> None:
        """An instruction of the teacher's given outside its looks (the training world gives the planner's headings,
        levels and speeds at each step too)."""
        if self._teacher(instr, self.session.t):
            ok, _ = self.session.instruct(instr)
            if ok:
                self.done.apply(instr.callsign, instr.kind, instr.value)

    def _answer(self, cs: str, told: list[int]) -> list[int]:
        """The mark for an aircraft as the teacher's answer to how things actually stand. Start from what the
        aircraft has been told; where the teacher has asked for another heading, level or speed since (it asks at
        every look, for as long as the aircraft's clearance differs from what it wants), that; and the mode its plan
        has the aircraft in (on a heading, direct to its stack, holding, cleared for the approach).

        Not what the teacher last said, carried forward: it says nothing where the right instruction has already
        been given, so a carried mark stayed at an older wish and taught the pupil to take right instructions back
        (the first round of correction: 2,691 losses of separation in 50 sessions, against 163 the round before)."""
        y = [int(c) for c in told]
        said = self.said.get(cs, {})
        if "heading" in said:
            y[1] = hdg_class(said["heading"], self.geo)
        if "altitude" in said:
            y[2] = alt_class(said["altitude"])
        if "speed" in said:
            y[3] = spd_class(said["speed"])
        plan = self.teacher.plans.get(cs)
        if plan is not None:
            if plan.stage == "cleared":
                y[0] = 6
            elif plan.stage in ("downwind", "base"):
                y[0] = 1 if y[1] else y[0]  # (no heading to give yet: as it is)
            elif plan.stage == "inbound" and plan.hold_fix in FIXES:
                y[0] = (4 if plan.holding else 2) + FIXES.index(plan.hold_fix)
        return y

    def on_event(self, event: dict) -> None:
        if event.get("kind") == "blocked":  # not passed on: what it changed is taken back
            instr = event["instruction"]
            if id(instr) in self.undo:
                self.done.take_back(instr.callsign, self.undo.pop(id(instr)))
            if id(instr) in getattr(self, "avoid_ids", ()):  # avoiding action refused: nobody else's to know
                return
            if id(instr) in self.noisy:  # a disturbance the safety check refused: none after all
                self.withheld.pop(self.noisy[id(instr)], None)
                return
            if id(instr) in self.mine:
                self.blocked += 1
                self._free_level(instr, event.get("reason", ""))
                return  # the pupil's own: nothing for the teacher to know
            if id(instr) in self.marked:
                self.want.take_back(instr.callsign, self.marked.pop(id(instr)))
        self.teacher.on_event(event)

    def _free_level(self, instr: Instruction, reason: str) -> None:
        """Where the safety check gives free levels (APPROACH_STACK_LEVELS=free) and has refused the pupil's hold or
        direct because the aircraft's level is another's at that stack: the pupil's level for it is held for
        FREE_LEVEL_S at the lowest free level above (SafetyCheck.free_level), so that it is given that and has its
        place to wait. Left alone, the pupil asked again for the level that was taken, and the arrival flew on to
        the stack at it (the whole arrangement, practice session 17 with the runway closed, 7 December)."""
        safety = getattr(self.session, "safety", None)
        if (not getattr(safety, "free_levels", False) or instr.kind not in ("hold", "direct")
                or "level at" not in reason):
            return
        level = safety.free_level(instr.callsign, str(instr.value), self.session.views)
        if level is not None:
            self.force(instr.callsign, 2, alt_class(level), self.session.world.t + FREE_LEVEL_S)
            self.freed = getattr(self, "freed", 0) + 1

    def _disturb(self, t: float, v) -> Instruction | None:
        """Noise: perhaps a disturbance for this aircraft now. With a pupil aboard (the teacher controlling every
        aircraft), the disturbance is the pupil's own: where it wants an aircraft doing something else than it has
        been told, that is given, and the teacher's kept back for 10 to 40 s; so what the teacher is seen putting
        right is the pupil's kind of slip. Otherwise (or where the pupil wants nothing else) as before: the teacher's
        next heading, level or speed kept back, half the time with a wrong one given first."""
        s = self.done.get(v.cs)
        plan = self.teacher.plans.get(v.cs)
        if (self.rng.random() >= self.noise or self.owner[v.cs] != "teacher" or v.loc or v.cleared is not None
                or v.phase not in ("vectoring", "holding") or plan is None or plan.stage == "cleared"
                or any(t < self.withheld.get((v.cs, k), -1e9) for k in ("heading", "altitude", "speed"))):
            return None
        until = t + self.rng.choice((10, 20, 30, 40))
        want = self.pupil_want.get(v.cs)
        if want is not None:
            cand = [(k, val) for k, val in instructions(want, False, s, v, self.geo)
                    if k in ("heading", "direct", "hold", "altitude", "speed")]
            lateral = [c for c in cand if c[0] in ("heading", "direct", "hold")]
            pick = lateral[0] if lateral else (self.rng.choice(cand) if cand else None)
            if pick is not None:
                instr = Instruction(v.cs, pick[0], pick[1])
                key = "heading" if pick[0] in ("heading", "direct", "hold") else pick[0]
                self.noisy[id(instr)] = (v.cs, key)
                self.withheld[(v.cs, key)] = until
                if key == "heading":
                    self.restore[v.cs] = until
                self.disturbed += 1
                self.pupil_disturbed += 1
                return instr
        if s[0] != 1 or v.phase != "vectoring":
            return None
        kind = self.rng.choice(("heading", "heading", "speed", "speed", "altitude"))
        instr = None
        if self.rng.random() < 0.5:  # a wrong one first
            if kind == "heading" and s[1]:
                instr = Instruction(v.cs, kind, hdg_value(1 + (s[1] - 1 + self.rng.choice((-4, -3, -2, 2, 3, 4))) % 72, self.geo))
            elif kind == "speed" and s[3]:
                kt = 150 + 10 * s[3]
                new = min(250, max(160, kt + self.rng.choice((-30, -20, 20, 30))))
                instr = Instruction(v.cs, kind, new) if new != kt else None
            elif kind == "altitude" and s[2] and v.alt_ft >= (s[2] + 2) * 1000 + 200:  # stopped 1,000 ft high
                instr = Instruction(v.cs, kind, (s[2] + 2) * 1000)
            if instr is None:
                return None
            self.noisy[id(instr)] = (v.cs, kind)
        self.withheld[(v.cs, kind)] = until
        self.disturbed += 1
        return instr

    def _restore(self, t: float) -> None:
        """After the pupil's own turn with an aircraft that the teacher has on its way to a stack or holding: the
        teacher sends it there again (it would not by itself: it has said so once already)."""
        for cs, until in list(self.restore.items()):
            if t >= until:
                del self.restore[cs]
                plan = self.teacher.plans.get(cs)
                if plan is not None and plan.stage == "inbound":
                    plan.direct_sent, plan.holding = False, False

    def _go_around_drill(self, t: float, views: list) -> None:
        world = self.session.world
        for v in views:
            if (v.phase == "established" and 0.5 < v.along < 9.0 and v.cs not in self.drilled
                    and self.rng.random() < self.drill):
                self.drilled.add(v.cs)
                for e in world._start_go_around(world.pilots[v.cs], v, "called for practice"):
                    self.session.log.add_event(t, e["kind"], e["cs"], e["text"], reason=e["reason"])
                    self.on_event({**e, "t": t})

    def force(self, cs: str, kind: int, answer: int, until: float) -> None:
        """Hold one of the pupil's answers for an aircraft (``kind``: 0 what it is doing, 1 heading, 2 level,
        3 speed) at ``answer`` until the session's time ``until``; the pupil answers freely again after.
        ``kind`` 4: the aircraft is kept off its stack until then: on a heading (the one the pupil thinks likeliest,
        where it has none to give) unless the pupil has it on one or clears it for the approach itself. ``kind`` 5:
        until then it is told to expedite its descent whenever it has a level to go down to and is not expediting.
        ``kind`` 6: until then it is on a way straight in, and is not told to climb (_no_climb). ``kind`` 8: until
        then, once it is within SHORT_CLOSE_NM of the final approach line on the side it is on now, it is given the
        heading ``answer`` and cleared for the approach (_closing). ``kind`` 9: until then it is on a way straight
        in whose speed is brought down as it nears the final approach line (_way_speed). ``kind`` 10: as 8, for an
        aircraft on a way straight in: only if it is low enough there to come onto the glide path; if it is not,
        the way in is given up (_closing). ``kind`` 11: until then, and for as long as the aircraft ``answer`` (a
        callsign) is flying and not yet on the localiser, it stays on the heading it has (_waits): room made for an
        aircraft on a way straight in. ``kind`` 12: until then it flies the heading ``answer`` (a heading class),
        whatever it was doing (a turn away from traffic for one going direct to a fix or holding: traffic_turns)."""
        if kind == 12:
            held = self.forced.setdefault(cs, {})
            held[0], held[1] = (1, until), (answer, until)
            return
        if kind == 9:
            self.way_plan[cs] = until
            return
        if kind == 11:
            self.waits[cs] = (answer, until)
            return
        if kind == 4:
            self.off_stack[cs] = until
            return
        if kind == 6:
            self.on_way[cs] = until
            return
        if kind in (8, 10):
            self.closing[cs] = [answer, until, 0.0, kind == 10]
            return
        if kind == 5:
            self.hurry[cs] = until
            return
        self.forced.setdefault(cs, {})[kind] = (answer, until)

    def _answers_held(self, cs: str, want: list[int], told: list[int]) -> list[int]:
        """Puts the answers Trying holds for the aircraft now (force) in place of the pupil's, and says which kinds. With
        held_lapses (APPROACH_HELD_LAPSES, off) a heading is held no longer once the pupil clears the aircraft for the
        approach, or has: held on it, some flew straight across the final approach (26 December 2026)."""
        t, kinds, own = self.session.world.t, [], want[1]
        for kind, (answer, until) in self.forced.get(cs, {}).items():
            if t < until:
                want[kind] = answer
                kinds.append(kind)
        if self.held_lapses and 1 in kinds and 0 not in kinds and (want[0] or told[0]) == 6:
            del self.forced[cs][1]
            want[1] = own
            kinds.remove(1)
        return kinds

    def _hurry(self, v, want: list[int], told: list[int]) -> bool:
        """Whether the aircraft is to be told to expedite its descent now because Trying holds it so (force, kind
        5): only while it has 1,000 ft or more to go down to the level it has or is being given."""
        if self.session.world.t >= getattr(self, "hurry", {}).get(v.cs, -1e9) or v.loc:
            return False
        level = want[2] or told[2]
        return bool(level) and (level + 1) * 1000 <= v.alt_ft - 1000

    def _closing(self, v) -> int:
        """The heading the aircraft is to be given now, with the clearance for the approach, because Trying turned it
        towards the final approach line for a shorter final (force, kind 8) and it is within SHORT_CLOSE_NM of the
        line; 0 where it is not to be. Begun by where the aircraft is, not by the clock: turned by the clock, an
        aircraft whose crew was slow to turn or quick over the ground flew through the line. It holds on the side
        of the line the aircraft was on when it was first asked about (an aircraft that has gone through the line
        by more than a few hundred yards is left to the pupil)."""
        c = getattr(self, "closing", {}).get(v.cs)
        if not c or self.session.world.t >= c[1]:
            return 0
        if not c[2]:
            c[2] = math.copysign(1.0, v.lateral)
        beside = v.lateral * c[2]
        if len(c) > 3 and c[3] and beside <= WAY_GATE_AT_NM:
            # On a way straight in (kind 10), asked once, WAY_GATE_AT_NM from the line: will it be low enough there
            # to come onto the glide path, coming down as it is now? A crew slow to come down will not be, and no
            # number of crews drawn for the copies says whether this one is such a crew. Where it will not, the
            # way in is given up while there is still room: everything Trying held for it is let go, and the pupil
            # has it again as it has any arrival. (Kept off its stack and on a heading, the pupil cleared such an
            # aircraft for the approach 3,000 ft above the glide path; turned onto a downwind for a minute and a
            # half first, it left the area it may be vectored in.)
            c[3] = False
            delta = math.radians(v.trk - self.geo["course"])
            secs = max(beside, 0.0) / max(v.gs_kt * abs(math.sin(delta)), 30.0) * 3600.0
            along = max(v.along - v.gs_kt * math.cos(delta) * secs / 3600.0, 0.0)  # where it will meet the line
            height = max(v.alt_ft + min(v.vs_fpm, 0.0) * secs / 60.0, min(v.target_alt, v.alt_ft))
            if (height - self.session.world.runway.glide_path_altitude_ft(along)
                    > WAY_GATE_FT_PER_NM * max(along - WAY_GATE_FROM_NM, 0.0)):
                for held in (self.closing, self.way_plan, self.hurry, self.forced, self.on_way, self.off_stack, self.guide_said):
                    held.pop(v.cs, None)
                self.gave_up = getattr(self, "gave_up", []) + [v.cs]
                return 0
        return c[0] if -0.3 <= beside <= SHORT_CLOSE_NM else 0

    def _waits(self, v, others: dict, told: list[int]) -> bool:
        """Whether the aircraft is to stay on the heading it has because Trying is making room for another on a way
        straight in (force, kind 11): until that one is on the localiser (or has landed, or the time is up). By
        where the other is, not by the clock: it slows down on its way and reaches the line later than its speed
        at the start says, and an aircraft let go by the clock was turned in beside it."""
        w = getattr(self, "waits", {}).get(v.cs)
        if not w or self.session.world.t >= w[1] or told[0] != 1 or not told[1]:
            return False
        other = others.get(w[0])
        return other is not None and not other.loc

    def _way_speed(self, v) -> int:
        """The fastest speed (its class) the aircraft may be told now because Trying has it on a slowed way straight
        in (force, kind 9); 0 where it is not held to one. By how long it is from the final approach line at the
        speed it is closing with it now: WAY_SLOW_KT[0] from WAY_SLOW_S[0] before the line, WAY_SLOW_KT[1] from
        WAY_SLOW_S[1] before it, until it is on the localiser. Real crews brought in by a short way are down to
        185 to 190 kt over the ground 12 to 15 NM from touchdown and join the final approach at about 185 kt
        (two recorded hours of 5 December 2026, 33 arrivals); left to the pupil, an aircraft on a way in met the
        line at 211 kt, 10 NM out, and went around unstable."""
        if self.session.world.t >= getattr(self, "way_plan", {}).get(v.cs, -1e9) or v.loc:
            return 0
        closing = v.gs_kt * abs(math.sin(math.radians(v.trk - self.geo["course"])))  # its speed towards the line
        if closing < 30.0:
            return 0  # (flying along the line or away from it)
        secs = abs(v.lateral) / closing * 3600.0
        for before, kt in zip(reversed(WAY_SLOW_S), reversed(WAY_SLOW_KT)):
            if secs <= before:
                return spd_class(kt)
        return 0

    def _urgent(self, vs: list) -> None:
        """With priority given (``urgent_nearer_nm``, set by Trying): an aircraft in an emergency and not yet on the
        localiser is shown to the pupil, in the queue, as that many miles nearer the runway than it is (cues'
        ``nearer``): the pupil then gives it the place in the sequence an aircraft that near would have, and spaces
        the others behind it, as it learnt to do for any aircraft. Nothing is shown differently without one."""
        nm = getattr(self, "urgent_nearer_nm", 0.0)
        rows = [i for i, v in enumerate(vs) if nm and getattr(v, "emergency", False) and not v.loc]
        if not rows:
            if getattr(self.model, "nearer", None) is not None:
                self.model.nearer = None
            return
        nearer = torch.zeros((1, N_MAX))
        nearer[0, rows] = float(nm)
        self.model.nearer = nearer

    def _no_climb(self, v, want: list[int], told: list[int]) -> bool:
        """Whether the level the pupil wants for the aircraft is to be left out because it is a climb: with
        ``no_climbs``, for any aircraft (is_climb); otherwise only where Trying has it on a way
        straight in (force, kind 6) and the level is a climb: above the level it has, or, told none yet, above
        where it is. On a way in an aircraft is where the pupil's teacher never had one, and in a practice session
        the pupil told one to descend to FL70, climb to FL110 and descend to 3,000 ft within twenty seconds; it lost
        a minute of its descent and went around."""
        if not want[2]:
            return False
        if self.session.world.t >= getattr(self, "on_way", {}).get(v.cs, -1e9):
            # not on a way in. With no_climbs: no level that is a climb from where the aircraft is, unless it is
            # below the height a go-around climbs to (an approach broken off low down) or the level is the one it
            # has already
            return (getattr(self, "no_climbs", False) and want[2] != told[2] and is_climb(want[2], v.alt_ft)
                    and v.alt_ft >= CLIMB_FROM_FT)
        return want[2] > told[2] if told[2] else (want[2] + 1) * 1000 > v.alt_ft + 300.0

    def _above_real(self, v, want: list[int], told: list[int]) -> int:
        """real_floors (APPROACH_REAL_FLOORS, in feet; off): the level the pupil wants for the aircraft, or the lowest above it
        that keeps the aircraft no lower than real arrivals fly (approach.data.arrival_floors, less FLOOR_LEEWAY_FT) on
        its way over the next FLOOR_FOR_S, coming down at FLOOR_FPM: on the heading wanted, or straight to its fix and
        there from then on. What it has been told already where only that does. Not one cleared for the approach,
        going around or in an emergency. Floors lower than ``real_floors`` are left out. With every floor counted
        (1), an arrival was kept high on its base leg, where nothing climbs under it, met the final approach too high
        to be cleared and flew through it; every one of the 44 losses with other aircraft under a floor (80 hours, the
        network alone, 22 December 2026) was under one of 6,500 ft or more."""
        if (not want[2] or v.phase != "vectoring" or v.cleared or v.loc or getattr(v, "emergency", False)
                or (want[0] or told[0]) == 6):
            return want[2]
        first, stands = (want[2] + 1) * 1000.0, float(v.target_alt)
        if first >= min(stands, v.alt_ft) - 100.0:
            return want[2]
        from approach.data.arrival_floors import floor_at

        world, mode = self.session.world, want[0] or told[0]
        fix = world.airport.xy(world.airport.holds[FIXES[mode % 2]].position) if mode in (2, 3, 4, 5) else None
        turn_to = hdg_value(want[1], self.geo) if want[1] else v.target_hdg
        x, y, hdg, way = v.x, v.y, v.hdg, []
        for _ in range(int(FLOOR_FOR_S / FLOOR_STEP_S)):
            miles = FLOOR_STEP_S / 3600.0
            if fix is not None:
                left = math.hypot(fix[0] - x, fix[1] - y)
                f = min(1.0, v.gs_kt * miles / left) if left > 0.1 else 1.0
                x, y = x + (fix[0] - x) * f, y + (fix[1] - y) * f
            else:
                off = heading_difference(turn_to, hdg)
                hdg += max(-3.0 * FLOOR_STEP_S, min(3.0 * FLOOR_STEP_S, off))
                x += (v.tas_kt * math.sin(math.radians(hdg)) + v.wind_e_kt) * miles
                y += (v.tas_kt * math.cos(math.radians(hdg)) + v.wind_n_kt) * miles
            floor = floor_at(world.airport.icao, self.geo["runway"], x, y)
            way.append(floor - FLOOR_LEEWAY_FT if floor >= self.real_floors else 0.0)
        for level in range(want[2], N_ALT):
            ft = (level + 1) * 1000.0
            if ft >= stands - 100.0:
                break
            if all(max(ft, v.alt_ft - FLOOR_FPM * (n + 1) * FLOOR_STEP_S / 60.0) >= low for n, low in enumerate(way)):
                return level
        return told[2]

    def _looked_after(self, cs: str) -> bool:
        """Whether an answer of the look-ahead's stands for the aircraft now (Trying): it was chosen in copies that flew on
        for minutes with everyone in them, the traffic too, and looked at the gaps on the final, which the guide does not. With
        the guide over it (36 hours, 22 December 2026) 8 pairs landed inside their spacing, against none without the guide."""
        t = self.session.world.t
        return (any(t < until for _, until in self.forced.get(cs, {}).values())
                or any(t < d.get(cs, -1e9) for d in (self.off_stack, self.on_way, self.way_plan))
                or t < (self.closing.get(cs) or [0, -1e9])[1])

    def _if_told(self, v, want: list[int], told: list[int]) -> tuple | None:
        """What the aircraft would be doing, told what is wanted of it: (what, the fix it goes to or None, class of heading,
        level); None for one the guide leaves alone."""
        mode = want[0] or told[0]
        if v.phase != "vectoring" or v.cleared or v.loc or getattr(v, "emergency", False) or mode == 6:
            return None
        world = self.session.world
        fix = world.airport.xy(world.airport.holds[FIXES[mode % 2]].position) if mode in (2, 3, 4, 5) else None
        hdg = want[1] or told[1] if mode == 1 else 0
        hdg = hdg or hdg_class(v.hdg if fix is None else math.degrees(math.atan2(fix[0] - v.x, fix[1] - v.y)), self.geo)
        level = want[2] or told[2]
        return mode, fix, hdg, (level + 1) * 1000.0 if level else float(v.target_alt)

    def _traffic_in(self, v, want: list[int], told: list[int], ahead) -> float:
        """Seconds until it would lose separation with the traffic, told what is wanted of it (inf: not foreseen)."""
        from approach.ai.traffic import LOOK_S

        doing = self._if_told(v, want, told)
        if doing is None:
            return math.inf
        _, fix, hdg, ft = doing
        soon = ahead.meets(ahead.way(v, None if fix is not None else hdg_value(hdg, self.geo), fix), *ahead.heights(v, ft))
        return soon if soon <= LOOK_S else math.inf

    def _guide(self, v, want: list[int], told: list[int], ahead) -> list[int] | None:
        """The guide's answer for the aircraft (None: what is wanted stands), with what it has said lately standing where
        it sticks to that (guide_sticks_s), and its say over the look-ahead's answers (guide_yields, guide_steps_in_s)."""
        t, held_off = self.session.world.t, self.guide_yields and self._looked_after(v.cs)
        if held_off:
            self.guide_said.pop(v.cs, None)
            if not self.guide_steps_in_s or self._traffic_in(v, want, told, ahead()) > self.guide_steps_in_s:
                return None
        said, until = self.guide_said.get(v.cs, (None, -1e9))
        standing = [*said, *want[3:]] if said is not None and t < until and self._if_told(v, want, told) is not None else None
        new = self._clear_of_traffic(v, standing or want, told, ahead())
        if new is None:
            return standing
        if self.guide_sticks_s:
            self.guide_said[v.cs] = (new[:3], t + self.guide_sticks_s)
        if held_off:  # (its speed is not the guide's business)
            self.forced[v.cs] = {k: a for k, a in self.forced.get(v.cs, {}).items() if k == 3}
            self.stepped_in += 1
        return new

    def _clear_of_traffic(self, v, want: list[int], told: list[int], ahead) -> list[int] | None:
        """traffic guide (APPROACH_TRAFFIC_GUIDE, off): what the pupil wants of the aircraft, changed as little as keeps it
        clear of the departures in the air and the other traffic over the next three and a half minutes
        (approach.ai.traffic.guide); None where it is clear as it is. "known": of where they are likely to go; "real": of where
        they really went, to teach from. Not one cleared for the approach, going around or in an emergency."""
        from approach.ai.traffic import guide

        doing = self._if_told(v, want, told)
        if doing is None:
            return None
        mode, fix, hdg, ft = doing
        new = guide(ahead, v, mode, hdg, ft, lambda k: hdg_value(k, self.geo), fix, self.guide_pairs_s,
                    self.guide_miles)
        if new is None:
            return None
        out = list(want)
        if new[0] is not None:
            out[0], out[1] = 1, new[0]
        if new[1] != ft:
            out[2] = alt_class(new[1])
        return out

    def _pick(self, logits, i: int, told: list[int]) -> list[int]:
        """What the pupil wants of aircraft i: the likeliest answer of each kind; with ``steady``, a small change to
        what stands waits until the pupil is surer of it (a change of what the aircraft is doing, a real turn and a
        slower speed never wait)."""
        want = [int(logits[h][0, i].argmax()) for h, _ in HEADS]
        if self.steady > 1.0 and want[0] == told[0]:
            for j, (h, _) in enumerate(HEADS):
                if j == 0 or not told[j] or want[j] == told[j]:
                    continue
                if j == 1 and min((want[1] - told[1]) % 72, (told[1] - want[1]) % 72) > 3:
                    continue
                if j == 3 and want[3] < told[3]:
                    continue  # a slower speed never waits: it is what keeps the one behind off the one ahead
                lp = torch.log_softmax(logits[h][0, i], -1)
                if float(lp[want[j]] - lp[told[j]]) < math.log(self.steady):
                    want[j] = told[j]
        if self.explore and self.rng.random() < self.explore:
            j = self.rng.randrange(len(HEADS))
            probs = torch.softmax(logits[HEADS[j][0]][0, i], -1)
            want[j] = int(torch.multinomial(probs, 1, generator=self.torch_rng))
        return want

    def _shown(self, k: dict) -> torch.Tensor:
        """The step's rows as the network is given them: with what it sees of the traffic, where it has eyes for it."""
        return torch.from_numpy((np.concatenate([k["x"], k["eyes"]], -1) if self.n_eyes else k["x"])[None])

    def _one_at_a_time(self, k: dict, vs: list, logits, exp) -> list[Instruction]:
        """The pupil speaks to one aircraft at a time, each instruction made knowing those just given (the picture
        retold after each). It goes through its aircraft twice, each time in the order of their miles to go: first
        for what each is to be doing (an aircraft whose answer to that changes is told everything there and then),
        then through the others for their headings, levels and speeds."""
        x, m = self._shown(k).clone(), torch.from_numpy(k["m"][None])
        order = [int(i) for i in landing_order(k["x"][None], k["m"][None])[0]
                 if k["m"][i] and self.owner[vs[i].cs] == "pupil"]
        told = {i: list(self.done.get(vs[i].cs)) for i in order}
        by_cs = {x.cs: x for x in vs}
        state = {"logits": logits, "exp": exp, "fresh": True}
        out = []

        def wish(i):
            if not state["fresh"]:
                with torch.no_grad():
                    state["logits"], state["exp"], _ = self.model(x, m)
                state["fresh"] = True
            want = self._pick(state["logits"], i, told[i])
            for kind in self._answers_held(vs[i].cs, want, told[i]):
                k["held"][i, kind] = True
            if self.session.world.t < self.off_stack.get(vs[i].cs, -1e9) and want[0] not in (1, 6):
                want[0] = 1  # kept off its stack (Trying's look for an idle runway)
                k["held"][i, 0] = True
                if told[i][0] != 1 and want[1] in (0, told[i][1]):
                    want[1] = int(state["logits"]["hdg"][0, i][1:].argmax()) + 1  # no heading of its own to give
            if self._no_climb(vs[i], want, told[i]):
                want[2] = told[i][2]  # on a way straight in, or with no_climbs: not told to climb
                k["held"][i, 2] = True
            if self.real_floors:
                level = self._above_real(vs[i], want, told[i])
                if level != want[2]:
                    want[2] = level  # no lower than real arrivals fly there
                    k["held"][i, 2] = True
                    self.floored += 1
            if self.guide:
                def ahead_now():
                    if "ahead" not in state:
                        from approach.ai.traffic import Ahead

                        seen = getattr(self, "_ahead", None) if self.note_eyes and self.guide != "real" else None
                        state["ahead"] = seen or Ahead(self.session.world, vs, real=self.guide == "real",
                                                        spread_s=self.guide_spread_s, room_nm=self.guide_room_nm)
                    return state["ahead"]

                clear = self._guide(vs[i], want, told[i], ahead_now)
                if clear is not None and clear != want:
                    for kind in range(3):
                        k["held"][i, kind] |= clear[kind] != want[kind]
                    self.guide_says.append({"t": round(self.session.world.t), "aircraft": vs[i].cs, "wanted": want[:3],
                                            "made": clear[:3], "standing": told[i][:3]})
                    want = clear
                    self.guided += 1
            if self.final_room_nm is not None and vs[i].cleared:
                from approach.ai.traffic import final_speed

                k3 = want[3] or told[i][3]
                kt = final_speed(vs[i], vs, 150.0 + 10.0 * k3 if k3 else float(vs[i].target_spd or 0.0), self.final_room_nm)
                if kt is not None:
                    want[3] = spd_class(kt)  # slowed early for the one ahead, which will slow first
                    k["held"][i, 3] = True
                    self.slowed += 1
            if self._waits(vs[i], by_cs, told[i]):
                want[0], want[1] = 1, told[i][1]  # room for another on a way in: on its heading until that one is on
                k["held"][i, 0] = k["held"][i, 1] = True
            cap = self._way_speed(vs[i])
            if cap and not 0 < (want[3] or told[i][3]) <= cap:
                want[3] = cap  # on a slowed way straight in, and near the line: no faster than this
                k["held"][i, 3] = True
            closing = self._closing(vs[i])
            if closing:  # turned towards the line for a shorter final, and near it: the closing heading, and cleared
                want[0], want[1] = 6, closing
                k["held"][i, 0] = k["held"][i, 1] = True
            return want

        def say(i, want):
            v = vs[i]
            said = instructions(want, self._hurry(v, want, told[i]) or bool(state["exp"][0, i] > 0), told[i], v,
                                self.geo)
            if not said:
                return
            after = Standing(self.geo)
            after.of[v.cs] = list(told[i])
            closing = self.turn_in == "track" and (want[0] or told[i][0]) == 6
            if closing and ("cleared_ils", self.geo["runway"]) in said and not any(k == "heading" for k, _ in said):
                # cleared on a heading it already has (the pupil often turns an aircraft in and clears it at the
                # next look): the heading again, for the wind, with the clearance
                h = want[1] or told[i][1]
                if h:
                    said.insert(0, ("heading", hdg_value(h, self.geo)))
            for kind, value in said:
                instr = Instruction(v.cs, kind, value)
                if closing and kind == "heading":  # the heading that makes that track in the wind at the aircraft
                    sent = hdg_value(hdg_class(self.session.world.heading_for_track(v, value), self.geo), self.geo)
                    if (hdg_class(value, self.geo) == told[i][1]
                            and abs((sent - v.target_hdg + 180.0) % 360.0 - 180.0) < 2.5):
                        continue  # (it is flying that heading already)
                    instr = Instruction(v.cs, kind, sent)
                    self.nominal[id(instr)] = value
                out.append(instr)
                self.mine.add(id(instr))
                after.apply(v.cs, kind, value)
            new = after.get(v.cs)
            if new != told[i]:
                retold(x[0, i].numpy(), told[i], new, self.offsets)  # (in place: the tensor's own memory)
                told[i], state["fresh"] = new, False
                if "ahead" in state and new[0] != 6:
                    at = FIXES[new[0] % 2] if new[0] in (2, 3, 4, 5) else None
                    state["ahead"].said(v, hdg_value(new[1], self.geo) if new[1] else v.target_hdg, at and state["ahead"].fix(at),
                                        (new[2] + 1) * 1000.0 if new[2] else float(v.target_alt))

        spoke = set()
        for i in order:
            want = wish(i)
            if want[0] and want[0] != told[i][0]:
                say(i, want)
                spoke.add(i)
        for i in order:
            if i not in spoke:
                want = wish(i)
                want[0] = told[i][0]  # (what it is to be doing was settled on the first pass)
                say(i, want)
        return out

    def picture(self, t: float) -> tuple:
        """What the pupil sees now, as at a step of its own but with nothing noted: (features, mask, callsign -> row)."""
        world = self.session.world
        x, m, row, day = np.zeros((N_MAX, N_FEATURES), dtype=np.float32), np.zeros(N_MAX, dtype=bool), {}, day_of(world, t)
        views = world.views()[:N_MAX]
        for i, v in enumerate(views):
            a = dataclasses.asdict(v)
            a["holding"] = getattr(world.pilots.get(v.cs), "hold_fix", None) is not None
            x[i], m[i], row[v.cs] = features(a, t, self.geo, self.done.get(v.cs), day), True, i
        if self.n_eyes and views:
            x = np.concatenate([x, self._eyes(views)[1]], -1)
        return x, m, row

    def _eyes(self, views: list) -> tuple:
        """The traffic ahead, and what a network with eyes is shown of it for each arrival (approach.ai.traffic)."""
        from approach.ai.traffic import N_EYES, Ahead, columns

        ahead, out = Ahead(self.session.world, views), np.zeros((N_MAX, N_EYES), dtype=np.float32)
        for i, v in enumerate(views):
            out[i] = columns(ahead, v, self.geo["course"])
        return ahead, out

    def decide(self, t: float, views: list) -> list[Instruction]:
        step = int(t) % 10 == 0
        if step and self.open is not None:  # marks for the last step
            k, cs_list = self.open
            for i, cs in enumerate(cs_list):
                as_said = self.owner[cs] == "teacher" and not self.noise  # (the same as its answer when it alone flies)
                k["y"][i] = self.want.get(cs) if as_said else self._answer(cs, k["prev"][i])
                k["did"][i] = self.done.get(cs)  # what it had actually been told once the step was over
                k["exp"][i] = float(self.expediting.get(cs, False))
            self.samples.append(k)
            self.orders.append(cs_list)
            self.open, self.said = None, {}
        self._restore(t)
        if step and self.drill:
            self._go_around_drill(t, views)
        if step and self.stall_s and views:
            self._stall_guard(t, views)
        told = self.teacher.decide(t, views)
        out = []
        self.undo, self.mine, self.marked, self.noisy, self.nominal = {}, set(), {}, {}, {}
        if step and views:
            vs = views[:N_MAX]
            pilots = self.session.world.pilots
            k = {"x": np.zeros((N_MAX, N_FEATURES), dtype=np.float32), "m": np.zeros(N_MAX, dtype=bool),
                 "y": np.zeros((N_MAX, 4), dtype=np.int64), "prev": np.zeros((N_MAX, 4), dtype=np.int64),
                 "exp": np.zeros(N_MAX, dtype=np.float32), "stage": np.zeros(N_MAX, dtype=np.int64),
                 "slot": np.full(N_MAX, -1.0, dtype=np.float32), "did": np.zeros((N_MAX, 4), dtype=np.int64),
                 "sid": np.int32(self.sid), "own": np.zeros(N_MAX, dtype=bool), "t": np.float32(t),
                 "held": np.zeros((N_MAX, 4), dtype=bool)}  # held: answers held for it after trying (Trying)
            day = day_of(self.session.world, t)
            for i, v in enumerate(vs):
                k["own"][i] = self.owned_by(v.cs) == "pupil"
                self.done.seen(v.cs, v.phase)
                self.want.seen(v.cs, v.phase)
                a = dataclasses.asdict(v)
                a["holding"] = getattr(pilots.get(v.cs), "hold_fix", None) is not None
                s = self.done.get(v.cs)
                k["x"][i], k["m"][i], k["prev"][i] = features(a, t, self.geo, s, day), True, s
                plan = self.teacher.plans.get(v.cs)
                k["stage"][i] = STAGES.index(plan.stage) if plan is not None and plan.stage in STAGES else 0
                k["slot"][i] = slot_of(plan.slot_t - t if plan is not None else None)
                level = plan.alt_cmd if plan is not None and plan.alt_cmd else v.target_alt
                if self.expediting.get(v.cs) and v.alt_ft <= level + 300:
                    self.expediting[v.cs] = False  # down at the level the teacher wants it at
            if self.note_eyes:
                self._ahead, k["eyes"] = self._eyes(vs)
            if self.model is not None:
                self._urgent(vs)
                with torch.no_grad():
                    logits, exp, _ = self.model(self._shown(k), torch.from_numpy(k["m"][None]))
                self.pupil_want = {}
                if getattr(self.model, "judges", False):  # trouble ahead, as its judge reads this picture
                    marks = torch.sigmoid(logits["risk"][0]).max(-1).values
                    self.judged = {v.cs: float(marks[i]) for i, v in enumerate(vs)}
                for i, v in enumerate(vs):
                    want = [int(logits[h][0, i].argmax()) for h, _ in HEADS]
                    if self.owner[v.cs] != "pupil":
                        self.pupil_want[v.cs] = want
                        continue
                    if self.one:
                        continue
                    want = self._pick(logits, i, self.done.get(v.cs))
                    hurry = self._hurry(v, want, self.done.get(v.cs))
                    for kind, value in instructions(want, hurry or bool(exp[0, i] > 0), self.done.get(v.cs), v,
                                                    self.geo):
                        instr = Instruction(v.cs, kind, value)
                        out.append(instr)
                        self.mine.add(id(instr))
                if self.one:
                    out += self._one_at_a_time(k, vs, logits, exp)
            self.open = (k, [v.cs for v in vs])
        for instr in told:
            if self._teacher(instr, t):
                out.append(instr)
        if step and self.noise:
            for v in views[:N_MAX]:
                instr = self._disturb(t, v)
                if instr is not None:
                    out.append(instr)
        if step and self.avoid and views and getattr(self.session, "safety", None) is not None:
            # avoid (fly --avoid): a loss of separation the look-ahead has coming on what the aircraft have been told
            # is given avoiding action (SafetyCheck.avoiding_action), said last so nothing this step undoes it
            self.session.safety.now = t
            for instr in self.session.safety.avoiding_action(views, out):
                clash = {"altitude": ("altitude", "expedite"), "heading": ("heading", "direct", "hold")}[instr.kind]
                out = [x for x in out if not (x.callsign == instr.callsign and x.kind in clash)]
                out.append(instr)
                self.avoided.append((t, instr.callsign, instr.kind, instr.value))
                self.avoid_ids.add(id(instr))
        if step and self.step_stacks and views:
            for instr in self._stack_steps(views, out):
                out.append(instr)
                self.steps.append((t, instr.callsign, float(instr.value)))
        for instr in out:
            self.undo[id(instr)] = self.done.apply(instr.callsign, instr.kind, self.nominal.get(id(instr), instr.value))
        self.spoken += len(self.mine)
        return out

    def _stack_steps(self, views: list, out: list) -> list:
        """step_stacks: at each stack, the lowest aircraft of the pupil's holding there (in its hold, level at what
        it was told) whose level a thousand feet below is free, told down to it: none below STACK_BASE_FT, none that
        has been told anything about its level or its way out at this look, and the level free when no aircraft
        within SAME_STACK_NM of the fix is at, or has been told, a level from STEP_FREE_FT below the new one to
        400 ft below its own. One a stack at a look; the safety check sees each as any other instruction."""
        from approach.controllers.rules import STACK_BASE_FT
        from approach.controllers.safety import SAME_STACK_NM

        pilots = self.session.world.pilots
        busy = {x.callsign for x in out}
        steps = []
        for i, fix in enumerate(FIXES):
            fa, fl = self.geo["fixes"][i]
            near = [v for v in views if math.hypot(v.along - fa, v.lateral - fl) < SAME_STACK_NM]
            held = sorted((v for v in near if getattr(pilots.get(v.cs), "hold_fix", None) == fix
                           and getattr(pilots.get(v.cs), "hold_state", "") != "to_fix"), key=lambda v: v.alt_ft)
            for v in held:
                if v.cs in busy or self.owned_by(v.cs) != "pupil" or abs(v.alt_ft - v.target_alt) > 200.0:
                    continue
                new = round(v.target_alt / 1000.0) * 1000.0 - 1000.0
                if new < STACK_BASE_FT:
                    continue
                if any(o.cs != v.cs and max(o.alt_ft, o.target_alt) > new - STEP_FREE_FT
                       and min(o.alt_ft, o.target_alt) < v.alt_ft - 400.0 for o in near):
                    continue
                steps.append(Instruction(v.cs, "altitude", new))
                break
        return steps


def sessions_of(seed: int, count: int, first: int = 0, busy: int = 3, test: bool = False,
                hard: tuple[int, int] | None = None, splits: str = "train") -> list[dict]:
    """Training sessions drawn as every other run draws them (approach.ai.lookahead): an hour of real traffic, where
    in it to start, and the crews. ``busy``: only hours with at least that many real arrivals (a pupil's losses are
    in busy hours, in the holding stacks and on a full final, and a random hour seldom has either). ``test``: the
    hours kept back for testing instead (with seed 2026, the 120 test sessions every test here flies): to report
    only, never to learn from or to choose anything on. ``splits``: the days drawn from (approach.ai.env
    .training_hours: "train", the days every practice session comes from; "train,train2" with the days added on
    2 December 2026 too). ``hard`` (low, high): harder hours than any real one, for learning and practice only (no
    real controllers flew them): each session is drawn as usual and a second real hour on the same runway is laid
    over it (approach.data.real_sessions.overlay), chosen so that the two hours' real arrivals together number
    between low and high where such an hour exists, and as near as can be where none does. The busiest real hour
    held has 36; the trained network broke down in it."""
    from approach.ai.env import training_hours

    rng, hours = random.Random(seed), training_hours(splits, min_arrivals=busy)
    if test:
        from approach.ai.evaluate import test_hours

        hours = test_hours()
    out = [{"id": k, "hour": rng.choice(hours), "offset_s": rng.uniform(0, 3600), "pilot_seed": rng.randrange(1 << 30)}
           for k in range(first + count)][first:]
    if hard is not None and not test:
        counts = _hour_counts()
        for s in out:
            pick = random.Random(seed * 1000003 + s["id"])
            runway, n = counts[s["hour"]]
            same = [h for h in hours if h != s["hour"] and counts[h][0] == runway]
            fits = [h for h in same if hard[0] <= n + counts[h][1] <= hard[1]]
            if not fits and same:
                gap = min(abs(n + counts[h][1] - (hard[0] + hard[1]) / 2.0) for h in same)
                fits = [h for h in same if abs(n + counts[h][1] - (hard[0] + hard[1]) / 2.0) == gap]
            if fits:
                s["extra"] = {"hour": pick.choice(fits), "offset_s": pick.uniform(0, 3600)}
    return out


RATES_NM = (4.0, 5.0, 6.0, 7.0)  # the spacings a drawn spell of a lower landing rate asks for


def with_changes(sessions: list[dict], seed: int, share: float, minutes: tuple[float, float] = (15.0, 40.0)) -> list[dict]:
    """This share of the sessions with a change of runway at a minute drawn between ``minutes`` (teach --changes):
    the runway in use closes for good, told CHANGE_TOLD_S before, and the session is carried on on the other runway
    (as fly --change). Drawn by its own seed, so the other surprises drawn for the sessions are as without it."""
    if share <= 0.0:
        return sessions
    rng = random.Random(seed * 1009 + 17)
    out = []
    for s in sessions:
        if rng.random() < share:
            s = {**s, "change": {"at_s": round(rng.uniform(*minutes) * 60.0, 1)}}
        else:
            rng.random()
        out.append(s)
    return out


def with_surprises(sessions: list[dict], seed: int, emergencies: float = 0.0, rates: float = 0.0,
                   closures: float = 0.0, storms: float = 0.0, picks: tuple[float, float] = (0.0, 1.0)) -> list[dict]:
    """Sessions with surprises drawn into them by ``seed`` (for learning and practice: harder and more often than
    real days have them). ``emergencies``: the share of sessions with an aircraft that declares an emergency, half
    of them with a second one at least a quarter of an hour later: each at a drawn minute (8 to 50 into the
    session) and a drawn place in the queue (SpeedEnv.reset's "emergency": anywhere from the next to land to the
    last; ``picks``: between these two shares of the way down it, so that (0.6, 1.0) draws those with most to gain
    from priority, the ones that would wait longest for their turn). ``rates``: the share with a spell of a lower landing rate: 15 to 30 minutes beginning 5 to 30 minutes
    in, one of RATES_NM asked between every pair on the final approach, told ten minutes before ("rate").
    ``closures``: the share with the runway closed for 5 to 15 minutes beginning 10 to 40 minutes in, told five
    minutes before, or as it closes in one of four ("closed"). The sessions themselves (hour, start, crews)
    are as they were drawn, and so are the emergencies and rates of a draw made without closures. ``storms``: the
    share with storm cells drifting across them: one, two (twice as often) or three ("storms": how many, drawn
    where SpeedEnv.reset draws them), again without changing the other draws."""
    out = []
    for s in sessions:
        rng, s = random.Random(seed * 7919 + 104729 * s["id"] + 17), dict(s)
        if rng.random() < emergencies:
            at = rng.uniform(8.0, 50.0)
            place = lambda: picks[0] + (picks[1] - picks[0]) * rng.random()  # noqa: E731 (the draws as they were)
            s["emergency"] = [{"at_s": 60.0 * at, "pick": place()}]
            if rng.random() < 0.5 and at + 15.0 < 50.0:
                s["emergency"].append({"at_s": 60.0 * rng.uniform(at + 15.0, 50.0), "pick": place()})
        if rng.random() < rates:
            start = rng.uniform(5.0, 30.0)
            s["rate"] = [{"from_s": 60.0 * start, "to_s": 60.0 * (start + rng.uniform(15.0, 30.0)),
                          "nm": rng.choice(RATES_NM), "told_s": 60.0 * start - 600.0}]
        shut = random.Random(seed * 15485863 + 32452843 * s["id"] + 5)  # (its own draws: the others stay as they were)
        if shut.random() < closures:
            start = shut.uniform(10.0, 40.0)
            s["closed"] = [{"from_s": 60.0 * start, "to_s": 60.0 * (start + shut.uniform(5.0, 15.0)),
                            "told_s": 60.0 * start - (0.0 if shut.random() < 0.25 else 300.0)}]
        wet = random.Random(seed * 49979687 + 86028121 * s["id"] + 3)  # (its own draws too)
        if wet.random() < storms:
            s["storms"] = wet.choice((1, 2, 2, 3))
        out.append(s)
    return out


def _hour_counts() -> dict[tuple[str, int], tuple[str, int]]:
    """(day, hour) -> (the runway in use, the real arrivals) for every hour of real traffic held."""
    import csv

    from approach.ai.env import REAL_DIR

    rows = csv.DictReader((REAL_DIR / "egkk" / "real_controller_hours.csv").open())
    return {(r["day"], int(r["hour"])): (r["runway"], int(r["arrivals"])) for r in rows}


# ---- trying before speaking ----------------------------------------------------------------------------------
LOOK_EVERY_S = 30  # how often the pupil's flight is flown on in copies
JUDGE_SOON_S, JUDGE_LATEST_S = 10, 90  # paced by the judge: the soonest a look follows another, and the longest wait
LOOK_SOON_S = 10  # fly --look-soon: how soon a look follows one that found trouble ahead
ADVICE_KEEP = 5  # fly --advice: the changes flown at a look, the ones the networks of worth expect the most of
ADVICE_DRAWS = 4  # and the sets of crews they are flown with, none of them the set that ran into the trouble
ADVICE_MIN_GAIN = 0.5  # the least a change must gain over those to be made
CONFIRM_KEEP = 3  # fly --confirm: the changes that came out best at a look, flown again with crews not yet drawn
CONFIRM_MIN_GAIN = 0.5  # the least such a change must gain over those crews to be made
TRY_HORIZON_S = 300  # how far each copy is flown
TRY_DRAWS = 2  # sets of crews each change is tried with (a look with no trouble in its first copy flies only that)
STACK_RULE = "built"  # fly --stack-rule: standard from 11 December 2026 (the user's decision)
HOLD_AREA_NM = 5.0  # fly --hold-area: standard from 13 December 2026 (the user's decision)
NO_CLOSER = True  # fly --no-closer: standard from 15 December 2026 (the user's decision)
HANDOVER_CLEAR = True  # fly --handover-clear: standard from 17 December 2026 (the user's decision)
LEVEL_MARGIN_FT = 300.0  # fly --level-margin: standard from 18 December 2026 (the user's decision)
DEP_BAND = True  # fly --dep-band: standard from 18 December 2026 (the user's decision)
TRY_MARGIN_NM = 0.4  # fly --margin: trying's margin, standard from 21 December 2026 (the user's decision)
CLOSURE_HOLD_MIN = 5.0  # fly --closure-hold: standard from 17 December 2026 (the user's decision)
# Flying without foresight, with the traffic guide and the departure rule: standard from 23 December 2026 (the user's
# decision). Until then the safety check and trying's copies read where departures and other traffic really went next.
# 66 judging hours, 1,327 arrivals (runs/pupil/round4): 3 losses of separation with foresight, 13 without it, 3 so.
FORESIGHT = False  # fly --foresight: whether they do (World.foresight)
AHEAD, SEEN_S = "learnt", 120.0  # without: how the traffic's next minutes are guessed, and how early it is known of
DEPARTURE_LEVELS = True  # fly --departure-levels: a departure is stopped clear of an arrival (World.departure_levels)
TRAFFIC_GUIDE, GUIDE_PAIRS_S, GUIDE_YIELDS = "known", 120.0, True  # fly --guide (Flight._clear_of_traffic)
GUIDE_SPREAD_S = 60.0  # and the spread of heights it allows for: standard from 25 December 2026 (the user's decision)
# More room from departures and other traffic, the guide stepping in over the look-ahead where a loss of separation with
# them is this near, and a pair landing too close counted for more the further inside its spacing it is: standard from 27
# December 2026 (the user's decision). 78 hours, 1,437 arrivals (runs/pupil/round7): 52 passes within 4 NM against 126.
GUIDE_ROOM_NM, GUIDE_STEPS_IN_S = 1.0, 120.0  # with fly --guide
GAP_COST = 3.0  # fly --gap-cost: for each mile inside (lookahead.gap_cost)
TRAFFIC_MARGIN_ON = True  # fly --traffic-margin (Trying traffic_margin)
STEP_FREE_FT = 600.0  # fly --stack-steps: a level is free for a step down with nothing near the stack within this of it
STALL_GUARD_MIN = 5.0  # fly --stall-guard: on as standard from 10 December 2026 (the user's decision); Flight.stall_s
TRY_HOLD_S = 60  # how long a change that is made is held before the pupil answers freely again
TRY_MIN_GAIN = 1.0  # a change must score this much better than none (a loss of separation costs 5)
IDLE_HORIZON_S = 600  # the look for an idle runway: how far its copies are flown
IDLE_HOLD_S = 300  # and how long an aircraft taken off its stack is kept off it before the pupil answers freely
IDLE_TOLERANCE = 0.5  # it is taken off if the copies come out no worse than this (an aircraft-minute costs 0.1)
IDLE_EVERY_S = 90  # no second aircraft is taken off a stack by that look within this long of the last
IDLE_HOLDING = 2  # the runway counts as idle with at least this many of the pupil's aircraft holding
IDLE_ROOM = 3  # and no more than this many on their way in (on a heading, cleared for the approach or going around)


LEVEL_HOLD_S = 120.0  # level_holds: how long a descent stopped to let another aircraft pass is held
SECOND_TRIES = 3  # second: how many second changes are flown together with the first, the best alone first
SIFT_KEEP = 6  # sift: how many of the changes that helped with the first set of crews are flown with the others
QUICK_BEYOND_NM = 20.0  # quicker: only an aircraft this far from the runway or further is left at its speed,
QUICK_END_NM = 18.0  # and that would still be this far from it when its speed stops being held, flying straight at it;
QUICK_ABOVE_KT = 20.0  # and only one being slowed to this much or more below the speed it is flying;
QUICK_HOLD_S = 180.0  # how long its speed is then left as it is, before the pupil answers freely again;
QUICK_MIN_GAIN = 0.03  # how much better the copies must come out (an aircraft-minute is 0.1), with no trouble in any;
QUICK_HORIZON_S = 600  # how far those copies are flown: what an aircraft kept fast does to the queue comes later
QUICK_TRIES = 2  # how many aircraft it is tried for at a look, the furthest out first,
QUICK_EVERY_S = 120.0  # and how long before it is tried again for the same aircraft
QUICK_HURRY_ABOVE_FT = 10000.0  # quicker="hurry": an aircraft above this is told to expedite its descent as well
QUICK_MORE_CREWS = 2  # quicker: how many more sets of crews must show no trouble with the change before it is made
OWN_SPEED_ABOVE_FT = 10000.0  # quicker: above this an aircraft never told a speed keeps its own; below it, 250 kt at most
WAY_ALONG_NM, WAY_BEYOND_NM = 15.0, 25.0  # way_in: only an aircraft this far out on the approach side, and this far off,
WAY_JOIN_NM = (12.0, 16.0)  # is tried straight towards the final approach line, to meet it between these miles out
WAY_MEET_DEG, WAY_MOST_DEG = 50.0, 75.0  # (at about this angle where it can; never at more than this),
WAY_FURTHER_NM = 4.0  # and towards a second place this much further out;
WAY_SHORT_NM = 4.0  # its heading is held until it is this far short of the line, on its speed over the ground now,
WAY_OFF_STACK_S = 300.0  # it is kept off its stack this much longer, and its speed is left as it is for QUICK_HOLD_S;
WAY_HORIZON_S = 900  # the copies are flown until it should have landed;
WAY_MIN_GAIN = 0.1  # it is brought in so if they come out this much better (an aircraft-minute is 0.1), no trouble in any;
WAY_TRIES, WAY_EVERY_S = 2, 120.0  # tried at most this often for an aircraft, this long apart
WAY_MORE_CREWS = 2  # way_in: how many more sets of crews the way in must then come right with before it is made
WAY_STEEP_FT_PER_NM, WAY_MORE_CREWS_STEEP = 335.0, 4  # (a way in steeper than this: with this many more)
WAY_SLOW_S = (240.0, 150.0)  # way_slowed: from this long before it reaches the final approach line an aircraft on a
WAY_SLOW_KT = (220.0, 180.0)  # way in is told no more than this speed, then this (Flight._way_speed);
WAY_TURN_S = 30.0  # its heading is held this much longer, until the closing heading takes over SHORT_CLOSE_NM from the line
WAY_ROOM_FOR = 2  # way_slowed: room is made by keeping at most this many other aircraft on their downwind (_room)
WAY_NEXT = 3  # way_slowed: where the best way in with the first crews is turned down, the next best is tried: this many
WAY_ROOM_MOST_S = 240.0  # way_slowed: an aircraft making room waits no longer than this after the other's heading ends
WAY_GATE_AT_NM = 6.0  # way_slowed: this far from the line, an aircraft on a way in is asked whether it will be low enough
WAY_GATE_FT_PER_NM, WAY_GATE_FROM_NM = 100.0, 6.0  # there: it may meet the line this much above the glide path for
#                     each NM that is beyond this many from the runway; higher, the way in is given up (Flight._closing)
WAY_HURRY_FT_PER_NM = 250.0  # way_in: on a way in steeper than this (its height above the airfield for each NM of it)
#                              the aircraft is also told to expedite its descent for as long as it is kept off its stack
WAY_RUN_ON_FT_PER_NM = 340.0  # way_in: a way in steeper than this that is turned down at the first try is not given up:
WAY_RUN_ON_S = 180.0  # the aircraft is left at its speed and told to expedite for this long, to be lower at the next try,
WAY_RUN_ON_TOLERANCE = 0.05  # where the copies show that as safe and no worse than this (half an aircraft-minute)
WAY_AGAIN_ALONG_NM, WAY_AGAIN_BEYOND_NM = 13.0, 18.0  # (having run on, it may be this near when it is tried again)
# priority: an aircraft in an emergency (squawking 7700). In a copy's score each minute it is still in the air counts
# this much (an aircraft-minute of any other counts 0.1, a go-around 3, a loss of separation 5); it is kept off its
# stack and told to expedite for this long; a way straight in is looked for for it this often until one is made,
# from this near (along the approach, and from the runway), on either side of the final approach line, to meet the
# line from URGENT_JOIN_NM out.
URGENT_WEIGHT = 2.0
URGENT_NEARER_NM = 0.0  # in the pupil's picture of the queue it stands this many miles nearer the runway than it is (Flight._urgent).
# Off: at 15, in the one session flown (6 December), the emergency landed a minute later than with no priority at all
# (17.3 minutes against 16.3; 15.7 with the rest of the priority alone): a picture the pupil never learnt from.
CELL_WEIGHT = 4.0  # in a copy's score, each aircraft that goes into a storm cell (a go-around counts 3, a loss of separation 5)
CELL_TURNS = (-6, -4, 4, 6)  # the wider turns (in 5 degree steps) tried for an aircraft a copy shows going into one
URGENT_HELD_S = 1800.0
URGENT_EVERY_S = 60.0
URGENT_LOOK_GAIN = 0.5  # the look for an emergency: it is taken off its stack if the copies come out this much better
URGENT_ALONG_NM, URGENT_BEYOND_NM = 11.0, 14.0
URGENT_JOIN_NM = 8.0  # the nearest place on the final approach line it is brought straight towards (any other: WAY_JOIN_NM)
URGENT_LEVEL_FT = 3000.0  # on its way in it is given the level of the glide path where it joins (to the thousand), no lower than this
URGENT_ROOM_FOR, URGENT_ROOM_ROUNDS = 6, 3  # room is made by up to this many others waiting, found over this many rounds of copies
URGENT_FINAL_NM, URGENT_KT, URGENT_FINAL_KT = 8.0, 220.0, 150.0  # (what it still has to fly when a copy ends: as the score has it)
SHORT_ALONG_NM = (9.3, 11.5)  # shorter: an aircraft on the downwind abreast of these miles out along the approach,
SHORT_BESIDE_NM = (3.0, 9.0)  # this far beside the final approach line, on the side the pupil's teacher works from,
SHORT_DOWNWIND_DEG = 60.0  # flying within this of the outbound course,
SHORT_FT_PER_NM = 250.0  # and low enough to be at SHORT_LEVEL_FT at the line coming down this much for each NM to it,
SHORT_LEVEL_FT = 3000.0
SHORT_SPEED_KT = 180.0  # is tried turned square towards the line now, at this speed (or the slower one it has been told);
SHORT_CLOSE_NM = 3.0  # from this far from the line the closing heading is held, with the clearance for the approach:
SHORT_CLOSE_DEG = 30.0  # this much off the final course;
SHORT_CLOSE_S = 240.0  # (held for this long after the turn towards the line should have ended)
SHORT_HORIZON_S = 600  # the copies are flown until it should have landed;
SHORT_MIN_GAIN = 0.03  # it is turned if they come out this much better (an aircraft-minute is 0.1) and as safe,
SHORT_MORE_CREWS = 2  # with this many more sets of crews too,
SHORT_SLOW_ABOVE_FT = 3300.0  # and, where it is still above this, with its own crew one of the slowest down (SLOW_CREW_U);
SHORT_TRIES = 2  # an aircraft is tried at most this often
SLOW_CREW_U = 0.05  # way_in: the way in must also come right with the aircraft's own crew flown this far down the
#                     measured spread of descent rates (one of the slowest twentieth) for the whole of the copy
NEAR_CLOSER_NM = 0.2  # margin_nm: a near miss counts only for a pair this much closer than when the copy began
LATE_NM = 6.0  # an approach that has not come right: still cleared this close to the runway, and off the final
LATE_FT = 1000.0  # approach line or this far above the glide path


def world_settings(foresight: bool = FORESIGHT, levels: bool = DEPARTURE_LEVELS) -> dict[str, str]:
    """The environment variables the world reads for what is known of the traffic ahead and for the departure rule."""
    return {"APPROACH_FORESIGHT": "1" if foresight else "0", "APPROACH_AHEAD": "" if foresight else AHEAD,
            "APPROACH_SEEN_S": "" if foresight else f"{SEEN_S:g}", "APPROACH_DEP_LEVELS": "1" if levels else ""}


def guide_settings(guide: bool = bool(TRAFFIC_GUIDE)) -> dict[str, str]:
    """The environment variables the Flight reads for the traffic guide."""
    return {"APPROACH_TRAFFIC_GUIDE": TRAFFIC_GUIDE if guide else "",
            "APPROACH_GUIDE_PAIRS_S": f"{GUIDE_PAIRS_S:g}" if guide else "",
            "APPROACH_GUIDE_YIELDS": "1" if guide and GUIDE_YIELDS else "",
            "APPROACH_GUIDE_SPREAD_S": f"{GUIDE_SPREAD_S:g}" if guide else "",
            "APPROACH_GUIDE_ROOM_NM": f"{GUIDE_ROOM_NM:g}" if guide else "",
            "APPROACH_GUIDE_STEPS_IN_S": f"{GUIDE_STEPS_IN_S:g}" if guide else ""}


def look_settings(gap_cost: float = GAP_COST) -> dict[str, str]:
    """The environment variables trying's copies read (approach.ai.lookahead)."""
    return {"APPROACH_GAP_COST": f"{max(0.0, gap_cost):g}"}


def _near(views: list, start: dict, margin_nm: float) -> set:
    """Pairs within ``margin_nm`` of a loss of separation (less than 900 ft apart in height and inside the radar
    minimum plus the margin), and closer than when the copy started: a miss too near to count on with other crews.
    Not pairs that are both on the final approach, whose spacing has its own minimum (and its own trouble: gaps)."""
    out = set()
    for i, a in enumerate(views):
        for b in views[i + 1:]:
            if abs(a.alt_ft - b.alt_ft) >= 900 or (a.loc and b.loc):
                continue
            d = math.hypot(a.x - b.x, a.y - b.y)
            pair = tuple(sorted((a.cs, b.cs)))
            if d < wake.RADAR_MINIMUM_NM - 0.1 + margin_nm and d < start.get(pair, 1e9) - NEAR_CLOSER_NM:
                out.add(pair)
    return out


# The standard from 7 December 2026 (the user's decision): the network kept flies with trying's look for an emergency
# (--weigh-emergency) and with KEPT_SURPRISE, the fifth taught network, answering while a landing rate or a closure is
# told, but not through an emergency or a change of runway (Pair emergencies=False, changes=False). On the eight
# busiest practice hours: an emergency landed 16.0 minutes after declaring against 16.9; with a landing rate, no loss
# of separation against 1 and 2 pairs inside the spacing against 8; with the runway closed, 1 aircraft went around at
# the closed runway against 19 on four of the hours (and one loss of separation against none there). Ordinary hours
# are flown exactly as by the network kept alone.
EMERGENCY_LOOK_WEIGHT = 1.0
KEPT_SURPRISE = Path(__file__).resolve().parents[2] / "runs" / "pupil" / "pupil_54_surprises_no_weather.pt"


def kept_arrangement(path) -> nn.Module:
    """The network to fly from a file: the network kept (approach.live.shadow.KEPT_NETWORK) or the standard's
    (approach.live.shadow.STANDARD_NETWORK, pupil_64_trial) with KEPT_SURPRISE as its pair, answering only while a
    landing rate or a closure is told, as fly's standard has it; any other file alone."""
    from approach.live.shadow import KEPT_NETWORK, STANDARD_NETWORK

    if (Path(path).resolve() in (KEPT_NETWORK.resolve(), STANDARD_NETWORK.resolve())
            and KEPT_SURPRISE.exists()):
        return Pair(load_model(path), load_model(KEPT_SURPRISE), emergencies=False, changes=False)
    return load_model(path)


FREE_LEVEL_S = 240.0  # a free level given after a refused hold or direct is the pupil's answer for this long (_free_level)
CLIMB_FT = 300.0  # no_climbs: a level this far or more above where an aircraft is is a climb (less: a descent stopped)
# real_floors (_above_real): a descent is looked at this far ahead, at this rate, and the floor is the real arrivals'
# lowest twentieth less this (their heights are pressure altitudes, a few hundred feet either side of the level flown)
FLOOR_FOR_S, FLOOR_STEP_S, FLOOR_FPM, FLOOR_LEEWAY_FT = 180.0, 10.0, 1500.0, 300.0
CLIMB_FROM_FT = 2700.0  # no_climbs: below this an aircraft may be climbed (an approach broken off low down)


def is_climb(alt_answer: int, alt_ft: float) -> bool:
    """Whether the level of an altitude answer is a climb for an aircraft at ``alt_ft`` (CLIMB_FT)."""
    return (alt_answer + 1) * 1000.0 > alt_ft + CLIMB_FT


# Stage 3 (both off): hold_weight, a departure stopped below its climb by the departure controller costs, in a copy,
# this much a minute (a go-around costs 3), and an arrival it is stopped for over HOLD_TROUBLE_S is trouble, tried on
# changes as one losing separation would be. traffic_margin (TRAFFIC_MARGIN): an arrival that comes within this of a
# loss of separation with a departure or the other traffic, closing, counts as one (_near_traffic): neither is ours
# to move, and a copy's crews are not the real ones.
HOLD_TROUBLE_S = 30.0
TRAFFIC_MARGIN = (0.5, 300.0)  # (NM beyond 3 less a tenth, ft beyond 900)


def _traffic_now(env) -> list[tuple[str, float, float, float]]:
    """The departures (once the tower's no longer) and the other traffic in a world, as (name, x, y, alt_ft), each
    named as in a loss of separation with it ("departure X", "traffic X")."""
    from approach.ai.env import DEP_TOWER_FT

    world = env.session.world
    floor = world.runway.elevation_ft + DEP_TOWER_FT
    out = []
    if getattr(env, "departures_on", False):
        out += [("departure " + cs, x, y, alt) for cs, x, y, alt in world.departed_positions() if alt >= floor]
    if getattr(env, "others_on", False):
        out += [("traffic " + cs, x, y, alt) for cs, x, y, alt, _ in world.other_positions() if alt >= floor]
    return out


def _near_traffic(views: list, traffic: list, start: dict, margin_nm: float, margin_ft: float) -> set:
    """Pairs of an arrival and a departure or other traffic (_traffic_now) within ``margin_nm`` and ``margin_ft`` of
    a loss of separation, and closer than when the copy started (``start``: their distances then)."""
    out = set()
    for a in views:
        if a.loc:
            continue
        for name, x, y, alt in traffic:
            d = math.hypot(a.x - x, a.y - y)
            if (abs(a.alt_ft - alt) < 900.0 + margin_ft and d < wake.RADAR_MINIMUM_NM - 0.1 + margin_nm
                    and d < start.get((a.cs, name), 1e9) - NEAR_CLOSER_NM):
                out.add((a.cs, name))
    return out


CATCH_NM = 3.0  # catch_ft: a pair this close over the ground,
CATCH_FASTER_FPM = 100.0  # the upper one coming down at least this much faster than the lower (and at 200 ft/min or more),
CATCH_THROUGH_FT = 50.0  # and cleared to a level less than the vertical minimum above where the lower one is, by this much


def _catching(views: list, catch_ft: float) -> set:
    """Pairs in which one aircraft is catching another up from above: within CATCH_NM of each other, less than the
    vertical minimum plus ``catch_ft`` apart in height, the upper one coming down faster than the lower one and
    cleared down through where the lower one is. Other crews than a copy's would make a loss of separation of it.
    Not an aircraft coming down to a level 1,000 ft above another (it does not go through the level it has been
    given), and not pairs both on the final approach."""
    out = set()
    for i, a in enumerate(views):
        for b in views[i + 1:]:
            if (a.loc and b.loc) or math.hypot(a.x - b.x, a.y - b.y) >= CATCH_NM:
                continue
            upper, lower = (a, b) if a.alt_ft >= b.alt_ft else (b, a)
            if (upper.alt_ft - lower.alt_ft < 1000.0 + catch_ft and upper.vs_fpm <= -200.0
                    and upper.vs_fpm <= lower.vs_fpm - CATCH_FASTER_FPM
                    and upper.target_alt < lower.alt_ft + 1000.0 - CATCH_THROUGH_FT):
                out.add(tuple(sorted((a.cs, b.cs))))
    return out


def _try_copy(env, flight: "Flight", seed: int, change: tuple | None, horizon_s: float, hold_s: float,
              late: bool = False, close: bool = False, margin_nm: float = 0.0, catch_ft: float = 0.0,
              holds: bool = False, traffic_margin: tuple[float, float] | None = None) -> dict:
    """In a forked child: fly on for horizon_s with fresh crews, the pupil flying, with ``change`` (an aircraft, a
    kind of answer and the answer; a fourth item: how long it is held) held for hold_s; what trouble there was, the
    aircraft that left the radar manoeuvring area (as the scoring counts them: more than a mile outside, having been
    inside, and not on the final or going around), and the aircraft-minutes flown. ``late``: the aircraft too whose
    approach has not come right when the copy ends (cleared, within LATE_NM of the runway, and not on the final
    approach line or LATE_FT above the glide path): each is about to go around, just after the copy stops looking.
    ``close``: among the close landing gaps, the pairs on the final approach that are already inside the minimum
    when the copy ends (a change that makes the aircraft ahead land after the copy has stopped looking has not
    opened the gap behind it). ``catch_ft``: a pair in which one aircraft catches the other up from above to within
    the vertical minimum plus this (_catching) counts as a loss of separation.
    ``margin_nm``: a pair that comes within this of a loss of separation in the copy
    (_near) counts as one: the crews in a copy are not the real ones, and a change that clears a loss by a tenth of
    a mile has not cleared it. ``holds`` (stage 3): the minutes departures are stopped below their climbs in the
    copy (held_minutes), and each pair of an arrival and a departure stopped for it over HOLD_TROUBLE_S (holds).
    ``traffic_margin``: a pair of an arrival and a departure or the other traffic within it of a loss of separation
    counts as one (_near_traffic)."""
    from approach.ai.lookahead import _instrument, counted_short, gap_margin_nm, quick_copy, redraw_pilots
    from approach.scoring import RMA_TOLERANCE_NM

    quick_copy(env, seed=seed)
    world = env.session.world
    redraw_pilots(world, seed)
    # What the session still has in store is not known in a copy: an emergency not yet declared does not happen in
    # it, and a lower landing rate the controllers have not been told of does not begin.
    if getattr(env, "emergency_plan", None):
        env.emergency_plan = []
    if getattr(env, "rate", None):
        env.rate = [r for r in env.rate if r["told_s"] <= env.session.t]
    if getattr(world, "closed", None):  # (nor is the runway closed for a spell the controllers have not been told of)
        world.closed = [c for c in world.closed if c.get("told_s", c["from_s"]) <= env.session.t]
        getattr(env.controller, "rules", env.controller).closed = world.closed
    flight.explore = 0.0
    log = {"losses": [], "go_arounds": [], "gaps": []}
    _instrument(env, log)
    for c in ([] if change is None else change if isinstance(change[0], (tuple, list)) else [change]):
        if c[1] == 7:  # (not a change to what it is told: its crew, in this copy, is one of the slowest down)
            _slow_crew(world, c[0])
            continue
        flight.force(c[0], c[1], c[2], env.session.t + (c[3] if len(c) > 3 else hold_s))  # (one change, or several)
    rma = world.airport.rma(env.session.log.meta.get("runway"))
    inside = {v.cs for v in world.views() if rma is not None and rma.contains(v.x, v.y)}
    left, near = set(), set()
    first = world.views()
    start = {tuple(sorted((a.cs, b.cs))): math.hypot(a.x - b.x, a.y - b.y)
             for i, a in enumerate(first) for b in first[i + 1:]} if margin_nm else {}
    if traffic_margin:
        start.update({(a.cs, name): math.hypot(a.x - x, a.y - y) for a in first for name, x, y, _ in _traffic_now(env)})
    held_minutes, held_by = 0.0, {}  # (holds)
    keep = np.zeros(env.action_space.shape, dtype=np.int64)
    t_end, minutes, done, told_spd, told_mode = env.session.t + horizon_s, 0.0, False, None, None
    urgent = 0.0  # the minutes aircraft in an emergency are in the air in this copy, and still have to fly at its end
    dep_minutes = 0.0  # stage 3: the minutes departures wait in this copy beyond when they really took off
    out_of_cells = {v.cs for v in first if not getattr(v, "in_cell", False)}
    cells: set[str] = set()  # the aircraft that go into a storm cell in this copy, having been outside
    while not done and env.session.t < t_end:
        t0 = env.session.t
        _, _, done, _, _ = env.step(keep)
        views = world.views()
        if told_spd is None:  # the speed each aircraft has been told once the pupil has spoken (Trying's quicker)
            told_spd = {v.cs: int(flight.done.get(v.cs)[3]) for v in views}
            told_mode = {v.cs: int(flight.done.get(v.cs)[0]) for v in views}  # (and what it is to be doing: way_in)
        if margin_nm:
            near |= _near(views, start, margin_nm)
        if catch_ft:
            near |= _catching(views, catch_ft)
        if traffic_margin:
            near |= _near_traffic(views, _traffic_now(env), start, *traffic_margin)
        if holds and getattr(world, "departure_control", False):
            for d in world.departures or ():
                if d["gone_s"] is None or not d.get("stopped") or not d["track"] or (
                        env.session.t - d["gone_s"] > d["track"][-1][0]):
                    continue
                held_minutes += (env.session.t - t0) / 60.0
                for a in d.get("held_by", ()):
                    held_by[(a, "departure " + d["cs"])] = held_by.get((a, "departure " + d["cs"]), 0.0) + (
                        env.session.t - t0)
        minutes += len(views) * (env.session.t - t0) / 60.0
        if getattr(world, "departures", None):  # (stage 3: departures waiting their turn, beyond when they really went)
            dep_minutes += sum(1 for d in world.departures if d["gone_s"] is None and d["ready_s"] <= env.session.t
                               ) * (env.session.t - t0) / 60.0
        urgent += sum(1 for v in views if getattr(v, "emergency", False)) * (env.session.t - t0) / 60.0
        if getattr(world, "storms", None):
            cells |= {v.cs for v in views if v.in_cell and v.cs in out_of_cells}
            out_of_cells |= {v.cs for v in views if not v.in_cell}
        for v in views if rma is not None else ():
            if v.phase in ("established", "go_around"):
                continue
            if rma.contains(v.x, v.y):
                inside.add(v.cs)
            elif v.cs in inside and rma.distance_nm(v.x, v.y) > RMA_TOLERANCE_NM:
                left.add(v.cs)
    unsettled = []
    for v in world.views() if late else ():
        p = world.pilots.get(v.cs)
        if p is None or not p.cleared or v.along >= LATE_NM or v.cs in log["go_arounds"]:
            continue
        if not p.loc or v.alt_ft > world.runway.glide_path_altitude_ft(max(v.along, 0.0)) + LATE_FT:
            unsettled.append(v.cs)
    if close:
        final = sorted((v for v in world.views() if v.loc and v.along > 0.0), key=lambda v: v.along)
        for lead, behind in zip(final, final[1:]):
            by = env.scheme if wake.official() and getattr(env, "scheme", None) else wake.SCHEME  # (outside a step: the UK's)
            least = max(wake.RADAR_MINIMUM_NM, wake.spacing_nm(lead.actype, behind.actype, by))  # (a landing rate's too)
            if behind.along - lead.along < least + gap_margin_nm():
                log["gaps"].append([lead.cs, behind.cs])
                log["short"] = log.get("short", 0.0) + counted_short(least - (behind.along - lead.along), lead.actype,
                                                                   behind.actype, by)
    log["losses"] += [list(pair) for pair in sorted(near) if list(pair) not in log["losses"]]
    for v in world.views():
        if getattr(v, "emergency", False):  # what it still has to fly: straight to a final, and down it
            urgent += (max(v.along, 0.0) / URGENT_FINAL_KT * 60.0 if v.loc else
                       math.hypot(v.along - URGENT_FINAL_NM, v.lateral) / URGENT_KT * 60.0
                       + URGENT_FINAL_NM / URGENT_FINAL_KT * 60.0)
    if holds:
        log["holds"] = [list(pair) for pair, s in sorted(held_by.items()) if s >= HOLD_TROUBLE_S]
        log["held_minutes"] = held_minutes
    return {"aircraft_minutes": minutes, "urgent_minutes": urgent, "departure_minutes": dep_minutes,
            "cells": sorted(cells), "left_area": sorted(left),
            "late": unsettled,
            "minutes_to_go": minutes_to_go(flight, world, env.session.t), "told_spd": told_spd or {},
            "told_mode": told_mode or {}, **log}


def _slow_crew(world, cs: str, u: float = SLOW_CREW_U) -> None:
    """In a copy: the aircraft's crew comes down as one ``u`` of the way up the measured spread of descent rates
    does, and stays there for as long as the copy flies (a change of kind 7 in what a copy is given). A crew drawn
    for a copy wanders back to the middle of the spread within a minute or two, as a real crew usually does, so no
    number of drawn crews shows what one that stays slow does: in the live hour of 4 December 2026 flown again, an
    arrival brought straight in came down at about 1,000 ft/min for five minutes where the middle crew does 1,950,
    was 2,300 ft above the glide path at the final approach and went around, and all four sets of crews drawn for
    the copies had made the way in."""
    from approach.sim.world import profiles_at

    p = world.pilots.get(cs)
    if p is None or not getattr(world, "measured", False) or not getattr(p, "descent_profile", None):
        return
    p.descent_u = u
    p.descent_profile, p.expedite_profile = profiles_at(world.airport.icao, round(u, 3))
    p.drift_t = float("inf")  # (a drifting crew's place is moved no more: World._descent_tick)


def minutes_to_go(flight: "Flight", world, t: float) -> float:
    """The minutes the aircraft now flying still have to fly, as an arrival manager would reckon them from where
    they are (cues: each landing no sooner than it can fly there by the usual way round, and no sooner than its
    place behind the one before): what a change costs after a copy has stopped looking."""
    vs = world.views()[:N_MAX]
    if not vs:
        return 0.0
    x, m = np.zeros((N_MAX, N_FEATURES), dtype=np.float32), np.zeros(N_MAX, dtype=bool)
    day = day_of(world, t)
    for i, v in enumerate(vs):
        a = dataclasses.asdict(v)
        a["holding"] = getattr(world.pilots.get(v.cs), "hold_fix", None) is not None
        x[i], m[i] = features(a, t, flight.geo, flight.done.get(v.cs), day), True
    slot = cues(torch.from_numpy(x[None]), torch.from_numpy(m[None]), 6)[0, :, 5] * 600.0
    return float(slot[torch.from_numpy(m)].sum()) / 60.0


class Trying:
    """The pupil tries before it speaks. Every LOOK_EVERY_S its flight is flown on in a copy of the simulator, made
    as the planner's look-ahead makes them (a fork; fresh crews, each drawn from what has been seen of it), with the
    pupil itself flying the copy. Where the copy runs into trouble (a loss of separation or a go-around; with
    ``gaps``, a landing gap inside the minimum too), small changes to what the pupil tells the aircraft involved are
    tried in copies, each with TRY_DRAWS sets of crews: a slower or faster speed, a level higher, a heading ten
    degrees to either side, or leaving what the aircraft is doing as it is. Each is held for TRY_HOLD_S, the pupil
    answering freely again after. The one that comes out best is made, if it beats doing nothing by TRY_MIN_GAIN
    (a loss of separation costs 5; a go-around, a close landing gap or an aircraft taken out of the radar
    manoeuvring area 3; an aircraft-minute ``time_weight``).

    ``turn_ins``, ``gaps`` and ``idle`` (below) are on unless turned off, since 30 November. On the 48 practice
    sessions, with all three, the pupil left 7 landing gaps inside the minimum against 49 and had 4 go-arounds
    against 8, with 4 losses of separation against 2 (within chance) and its busiest session five and a half
    minutes per arrival slower; a storm evening went from 12 go-arounds in 13 arrivals to none, and a stalled
    queue from 5 of 26 landed to 24. Not the fewer losses of separation a change here usually needs: switched on
    by the user's decision, for what it does to close gaps and to the two breakdowns. With all three off, trying
    is as the 120 test sessions and the live hours of 29 and 30 November flew it.

    ``turn_ins``: an aircraft cleared for the approach and still on its way to the final approach line, which the
    copy shows going around, is tried on a heading ten or twenty degrees to either side, kept for as long as the
    copies fly (it is on the line by then, or it is not going to be). These are tried as well as the changes of
    speed and level, and only for an aircraft the pupil has cleared (or one on such a heading already). With this
    on, an approach that has not come right when a copy ends counts as a go-around, with or without a change: an
    aircraft still cleared within LATE_NM of the runway that is not on the final approach line, or is LATE_FT above
    the glide path, goes around just after the copy stops looking, and a change that only puts the go-around off
    past the end of the copy (a shallower heading, a level higher) had been coming out as having cleared it. On a
    storm evening with 58 kt across the approach (7 December 2024, 19:00, a training hour) the pupil gave its usual
    turn-in heading, the wind held the aircraft off the line until 5 miles out, far above the glide path, and 12
    approaches of 13 arrivals' ended in a go-around; ten degrees for a minute, the pupil then turning it back, was
    no help. Tried for any trouble such an aircraft was in, a loss of separation or a close gap too, the 48 practice
    sessions came out with 5 losses of separation against 2 (and 6 go-arounds against 8, a fifth of a minute per
    arrival quicker), so it is kept to the go-around it was made for.

    ``gaps``: a landing gap inside the minimum is trouble to try changes for too. Three things go with it, each
    from following one aircraft through practice session 19, where trying for close gaps had turned a flight with
    no go-arounds into one with two. No faster speed is tried for an aircraft on the final approach: the copies
    had the aircraft ahead sped up at ten miles to open the gap behind it as readily as the one behind slowed, and
    it went around, unstable at 1,000 ft, which two copies with other crews had not shown. A slower speed given on
    the final approach stands for as long as the copies fly: held for a minute, the pupil gave the aircraft its old
    speed back at six miles, and it went around the same way. And a pair on the final approach already inside the
    minimum when a copy ends counts as a close gap: slowing the aircraft ahead had been coming out as opening the
    gap behind it, because it then landed after the copy had stopped looking.

    ``idle``: a look for a runway standing idle. Where at least IDLE_HOLDING of the pupil's aircraft are holding and
    no more than ``idle_room`` are on their way in (on a heading, cleared for the approach or going around), the
    lowest aircraft of each stack is tried off it (on the heading the pupil thinks likeliest, kept off the stack for
    IDLE_HOLD_S), in copies flown IDLE_HORIZON_S; the one that comes out best is taken off, if that is no worse
    than leaving them all, and no other for IDLE_EVERY_S. The pupil does not always keep the flow going by itself:
    in the busiest test hour (36 arrivals) the last aircraft on the approach landed with 19 holding, and nothing more
    landed in the 40 minutes left; a training hour held up on purpose until 17 were holding ended the same way,
    where with 11 holding the pupil started again at once. The planner is hardly ever in that state: in 100 hours
    of its own flights, with two or more aircraft holding it had four or more on their way in in 96% of steps and
    three or more in all but 0.2% (six, typically), so its recordings do not show a queue with nothing in front of
    it; and a copy flown on shows aircraft holding safely, which is no trouble to try changes for. The pupil
    trying, on 48 busy training hours, was in it for three minutes in all.

    ``level_holds`` (on from 2 December 2026, the user's decision): for an aircraft a copy shows in a loss of separation and still coming down, its descent
    stopped at the thousand below or the thousand above where it is, held for LEVEL_HOLD_S, is tried with the other
    changes. The losses of separation followed on the practice sessions (pairs converging on the base leg at one
    height, an arrival coming down past a stack) are of the kind a controller parts by height, and "a level higher
    than it was told, for a minute" seldom is that: the level it was told is far below it.

    ``second`` (off): trouble in any of the copies, and a second change at a look. As it stands only the first copy
    says which aircraft are in trouble (the others are flown to weigh the changes), and one change is made at a look.
    A loss of separation followed on practice session 17 was a pair that one copy of the two showed 80 seconds
    ahead, the second copy, at a look where the first showed another pair: nothing was tried for it then, and when
    both copies showed it, 20 seconds ahead, it was too late. With this on, at a look where the first copy shows
    trouble, the aircraft in trouble in any copy have changes tried for them; and where the change made leaves
    other aircraft in trouble, a second change is made for them if it helps (see _second).

    ``margin_nm`` (0: off): a pair that comes within this of a loss of separation in a copy, and closer than it was
    when the copy started, counts as a loss of separation there (not pairs both on the final approach). The second
    network's six losses of separation on the practice sessions were each seen coming one and a half to five
    minutes ahead and met with changes that cleared them in the copies by too little: in one, the last change came
    40 seconds before the loss and showed none in either copy; the pair passed at 2.9 NM.

    ``catch_ft`` (0: off): in a copy, an aircraft catching another up from above counts as a loss of separation
    there: the two within three miles, less than the vertical minimum plus this apart in height, the upper one
    coming down faster and cleared down through where the lower one is (_catching). The safety check vets an
    instruction when it is given, two minutes ahead. A descent given further ahead than that can still catch up
    with a slower aircraft below: on a hard hour (5 December) a new arrival was cleared from FL126 to 4,000 ft with
    an expedite, 22 NM from an aircraft leaving the stack ahead at 9,700 ft and coming down at 700 ft/min; three
    minutes on it came down onto it at 1,800 ft/min as their tracks crossed, 2.3 NM and 895 ft apart. Copies show
    such a meeting, and a hundred feet either way with one set of crews or another, so it was not always trouble
    to them. Counted as trouble, it is met with the changes Trying already has: the upper aircraft's descent
    stopped at a level for two minutes (level_holds). With this on, an aircraft that has been told no level yet and
    that a copy shows in a loss of separation is tried at the thousand below and the thousand above where it is,
    too. With the safety check's stack rules (level_margin_ft) every descent the pupil would give an arrival may be
    blocked while the stack it is bound for is full: on a hard hour one handed over at 12,200 ft, bound for a stack
    full to FL120, was told no level at all, and flew on at its handover height into the aircraft holding at
    12,000 ft; the changes tried for a level all start from the level an aircraft has, and it had none.

    ``to_go`` (on since 1 December): the minutes the aircraft still have to fly when a copy ends count as its
    minutes flown do. A copy flown for five minutes counts the minutes flown in it, which a change hardly alters
    unless an aircraft lands inside them: a downwind kept on for a minute, which lands that aircraft and every one
    queued behind it later, costs nothing the copy can see. In the busiest practice session (28 arrivals, the
    stacks in use), with close gaps as trouble, 17 changes of heading were made against 1, an aircraft was 27 NM
    out before it joined the final approach, and the hour landed three aircraft every ten minutes where it had
    landed four or five. With it on, the 48 practice sessions came out with the same 4 losses of separation, 3
    go-arounds against 4, 5 close gaps against 7, and 0.41 minutes per arrival quicker (beyond chance; the busiest
    session 23.1 against 30.7): no more losses of separation and no worse elsewhere, so it is on.

    ``sift`` (off): each change is tried with the first set of crews alone, and only the changes that helped there
    (the SIFT_KEEP that helped most) are flown with the other sets; the one made is still the best over all its
    sets, by the gain a change needs. At a look with trouble about 17 changes are tried, each with every set of
    crews, and on hard hours that is nine tenths of all the copies flown; trouble is looked for in the first copy,
    so a change that does nothing for it there is seldom the one made. A change dropped after the first set is
    kept in the record with its gain over that one set.

    ``quicker`` (off): a look for time, at a look whose first copy shows no trouble. Trying acts only on trouble, so
    it never makes the pupil quicker than it was taught to be, and the pupil slows an aircraft as its teacher did:
    in the live hour of 4 December 2026 it told 13 of 22 arrivals to fly 220 kt within six seconds of handover, at
    about 270 kt and 40 NM out, where the real controllers left them fast until it was plain they had to wait, and
    from 30 to 50 NM to go its aircraft were 20 kt slower than the real ones and up to 2,000 ft lower. With this on,
    an aircraft QUICK_BEYOND_NM or more from the runway that the first copy shows being told a speed QUICK_ABOVE_KT
    or more below the speed it is flying (not one holding, on the final approach or going around) is tried left
    at its speed for QUICK_HOLD_S: at the speed it had been told before if that was faster, else at the ten knots
    it is flying, 250 kt at most (one never told a speed, above 10,000 ft: told none). Each is flown with every set
    of crews, QUICK_TRIES aircraft at a look, the furthest out first, in copies flown QUICK_HORIZON_S (twice as far
    as a look's: what an aircraft kept fast does to the queue it joins comes later than five minutes). The one that
    comes out best is made if none of its copies shows any trouble and they come out QUICK_MIN_GAIN better than
    leaving the pupil to it; nothing is made where the copies with nothing changed show trouble that far ahead. The
    minutes still to fly when a copy ends are reckoned with each landing no sooner than its place behind the one
    before (minutes_to_go), so an aircraft with a queue ahead gains nothing by keeping its speed and is slowed as
    the pupil would. With ``quicker`` "hurry" (5 December, a trial) an aircraft above QUICK_HURRY_ABOVE_FT that is
    tried left at its speed is told to expedite its descent for as long as well: the pupil's teacher lengthens the
    way in of an aircraft that is high, and an arrival kept fast and coming down is lower when its turn comes. (In
    one practice session, four high arrivals left at their speed with an expedite from their handover brought the
    hour from 16.5 minutes per arrival to 15.1.) The change must then show no trouble with QUICK_MORE_CREWS more
    sets of crews (5 December): in a live hour flown again offline, an aircraft left at its speed on two sets of
    crews was in a loss of separation's way two and a half minutes later with its own, and two aircraft went around
    where none had. And only an aircraft that would still be QUICK_END_NM from the runway when its speed stops being
    held is tried (5 December): one on its way straight in, 23 NM out, was left at 250 kt for the three minutes,
    turned onto the final approach 13 NM out still at 240 kt, could not slow down on the glide path with the crew
    it had (0.3 kt a second), was unstable at 1,000 ft and went around; every set of crews in the copies had slowed
    in time.

    ``way_in`` (off): a look for a way straight in, at a look whose first copy shows no trouble. The pupil sends an
    arrival to its stack and round as its teacher does, where real controllers bring many straight towards the
    final approach: in the live hour of 4 December 2026 the ten arrivals from the south-west, landing on 08R, flew
    62 NM on average against the real ones' 53, and of two from the north-west one flew 72 NM against 43. The
    teacher has such a route and refuses it wherever its sums say the aircraft cannot get down in the miles it
    has; real crews often do, and a copy can show whether this one will. With this on, an aircraft the first copy
    shows on its way to a stack (or told nothing yet about where to go: the pupil leaves some arrivals as they
    were handed over for their first minutes), WAY_ALONG_NM or more out on the approach side and WAY_BEYOND_NM or
    more from the runway, is tried on a heading (in the wind it is in) straight to a place on the final approach line
    WAY_JOIN_NM out, and to one WAY_FURTHER_NM further, where its track meets the line at no more than WAY_MOST_DEG.
    The heading is held until it is WAY_SHORT_NM short of the line; it is kept off its stack WAY_OFF_STACK_S
    longer (the pupil turns it onto the line and clears it for the approach itself, as it has learnt to from its
    teacher's direct routes); and its speed is left as it is for QUICK_HOLD_S, since a crew comes down faster the
    faster it flies. The copies are flown WAY_HORIZON_S, until it should have landed: first with one set of
    crews, then the best with the other. It is brought in so if they come out WAY_MIN_GAIN better than leaving
    the pupil to it and as safe: with each set of crews, no more trouble than the copy with nothing changed
    shows, and none that this aircraft is in. (A copy of fifteen minutes of a busy hour often shows some trouble
    far ahead with nothing changed; asking for none at all, as a first version did, left the look with nothing
    it could do in four practice sessions of six.) Then it must come right with WAY_MORE_CREWS more sets of
    crews: on ten practice sessions, with two sets only, two aircraft brought straight in went around, their own
    crews slower down than either set drawn. Tried when the aircraft is first seen and once more two minutes on,
    when more of its crew has been seen.

    Where the way in is steep (WAY_HURRY_FT_PER_NM or more for each NM of it) the aircraft is also told to expedite
    its descent for as long as it is kept off its stack (5 December). Most arrivals from the south-west for 08R are
    handed over near FL150 some 40 NM of track from touchdown, 370 ft or more for each NM. Left at their speed
    alone they came down too slowly in every copy and went around; with the expedite as well a crew at 283 kt comes
    down at some 2,600 ft/min from there, and in a practice session one such arrival landed five and a half minutes
    sooner in the copies. It has to be done at the handover: once the pupil has slowed the aircraft to 220 kt at
    FL120 or so, as its teacher does, it comes down at 800 ft/min and the way in is gone for good. Real crews on
    that route do the same: in the live hour of 4 December they came down at 1,500 to 3,900 ft/min at 320 to 350 kt
    over the ground from the handover, on 41 to 48 NM of track.

    A way in steeper still (WAY_RUN_ON_FT_PER_NM or more) that the copies turn down at the first try is not given
    up (5 December, a sixth version). In one practice session the look brought in an arrival at 355 ft for each NM;
    those at 368 to 384 ft failed with one set of crews or another, and at the second try two minutes on, slowed by
    then, every one of them was steeper than at the first (400 ft and more). So such an aircraft is left at its
    speed and told to expedite for WAY_RUN_ON_S on the way it is going, where copies show that as safe as leaving
    the pupil to it and no worse by more than WAY_RUN_ON_TOLERANCE: it runs on towards its stack fast and coming
    down, as the real controllers have them do, and at the second try it is lower, with fewer miles to go. By then
    it is nearer abeam the final approach, so a track may meet the line at up to WAY_MOST_DEG (it was 60).
    A way in steeper than WAY_STEEP_FT_PER_NM must come right with WAY_MORE_CREWS_STEEP more sets of crews, not
    WAY_MORE_CREWS: of the ways in made on the eleven practice sessions, the nine gentler than that brought no
    go-around, and one of the four steeper ones did.

    ``way_slowed`` (off; 5 December, a seventh version): each way in is tried a second way too, slowed towards the
    line and turned onto it. On six recorded live hours landing on 08R the look was made 59 times and brought no
    aircraft in: in every one the aircraft went around in a copy. Followed in one hour (28 November), an aircraft
    brought in at its handover landed stable 9.2 minutes after it (its real flight took 9.3, the pupil's way 13.1)
    with the crew it had and went around with another set; brought in two minutes later it met the line 10 NM out
    at 211 kt, where real crews on that route are down to about 185 kt, and could not slow down in the miles left.
    The pupil has learnt its speeds on its teacher's routes, where an aircraft has a downwind to slow down on. So
    on this second way the aircraft is told no more than WAY_SLOW_KT[0] from WAY_SLOW_S[0] before it reaches the
    line and WAY_SLOW_KT[1] from WAY_SLOW_S[1] before it (Flight._way_speed: about where the real crews' speeds
    come down), its heading is held until the closing heading takes over SHORT_CLOSE_NM from the line, and it is
    cleared for the approach there (Flight._closing, as for a shorter final). The copies choose between the two
    ways as they choose between the two places on the line.

    After a go-around from the far side (5 December; practice session 45): an arrival handed over 39 NM
    north-west of 08R was brought straight in, came down well, and three miles north of the final approach was
    cleared for the approach on heading 045, the intercept heading the pupil has learnt from a teacher whose
    aircraft all come from the south. From the north it points away from the line: the aircraft flew beside the
    approach past the runway, went around, and landed 31 minutes after its handover. So an aircraft on the far side
    of the line (the north of either runway) is not tried: over 106 days the real controllers bring an arrival
    from the north-west straight in for 08R about one time in ten. A way in must also come right with the
    aircraft's own crew flown as one of the slowest twentieth for the whole of the copy (_slow_crew). And an
    aircraft on a way in is not told to climb (Flight._no_climb).

    ``shorter`` (off): a look for a shorter final, at a look whose first copy shows no trouble. Over 106 days the
    real controllers' aircraft join the final approach 10.6 NM out in the middle on 08R and 10.7 NM on 26L, a
    quarter of them inside 9.6 and 9.7 NM, at 3,200 to 3,450 ft and still descending; the pupil's joined 12.1 and
    12.5 NM out on the eleven live hours to 4 December. Its teacher's shortest final is 11 NM and its turn off the
    downwind three and a half miles beyond that, and the pupil has learnt both; for an aircraft on the downwind
    each mile of final is two miles flown. With this on, an aircraft the pupil has on the downwind (on a heading
    within SHORT_DOWNWIND_DEG of the outbound course, not cleared, not holding), abreast of SHORT_ALONG_NM out along
    the approach and SHORT_BESIDE_NM beside the line on the teacher's side, and low enough to be at SHORT_LEVEL_FT
    at the line coming down SHORT_FT_PER_NM for each NM, is tried turned square towards the line now, at
    SHORT_SPEED_KT (or the slower speed it has been told) and down to SHORT_LEVEL_FT; from SHORT_CLOSE_NM from the
    line the closing heading, SHORT_CLOSE_DEG off the final course, is held with the clearance for the approach
    (Flight._closing: by where the aircraft is). It is turned if the copies, flown SHORT_HORIZON_S, come out as
    safe with every set of crews and SHORT_MORE_CREWS more (with each, no more trouble than with nothing changed
    and none this aircraft is in), as safe with its own crew one of the slowest down while it is still above
    SHORT_SLOW_ABOVE_FT (_slow_crew), and SHORT_MIN_GAIN better. An aircraft is tried SHORT_TRIES times at most.
    (The pupil turns of its own accord further out than this, and the turn itself carries an aircraft some two
    miles further along the downwind. Turned at 230 to 240 kt an aircraft flew a mile and a half through the line:
    so the base leg is flown at SHORT_SPEED_KT and the closing turn begins SHORT_CLOSE_NM from the line.)

    What the pupil then tells the aircraft is kept like anything else it says (the samples' "did"), so a pupil can
    learn from flights flown this way (best_of): practice in which the lesson is the one instruction that mattered,
    found by trying, where practice by whole flights (fly --explore) can only say which flight came out best."""

    def __init__(self, env, flight: "Flight", workers: int = 1, draws: int = TRY_DRAWS, seed: int = 0,
                 horizon_s: float = TRY_HORIZON_S, hold_s: float = TRY_HOLD_S, min_gain: float = TRY_MIN_GAIN,
                 time_weight: float = 0.1, gaps: bool = True, keep_looks: bool = False, idle: bool = True,
                 idle_room: int = IDLE_ROOM, turn_ins: bool = True, to_go: bool = True, margin_nm: float = 0.0,
                 catch_ft: float = 0.0, way_slowed: bool = False, final_levels: bool = True,
                 level_holds: bool = True, second: bool = False, record: bool = False,
                 judge: tuple[float, float] | None = None, sift: bool = False, quicker: bool = False,
                 way_in: bool = False, shorter: bool = False, priority: bool = False, urgent_weight: float = 0.0,
                 urgent_way: bool = False, traffic_turns: bool = False, hold_weight: float = 0.0, look_soon: bool = False,
                 traffic_margin: tuple[float, float] | None = None, confirm: int = 0, advice: list | None = None):
        from approach.ai.lookahead import LookAhead

        torch.set_num_threads(1)  # a forked copy that finds the pupil's sums spread over threads it has not got hangs
        self.env, self.flight, self.workers, self.draws = env, flight, workers, draws
        self.horizon_s, self.hold_s, self.min_gain, self.time_weight = horizon_s, hold_s, min_gain, time_weight
        self.gaps, self.idle, self.turn_ins, self.to_go = gaps, idle, turn_ins, to_go
        self.margin_nm, self.level_holds, self.second = margin_nm, level_holds, second
        self.catch_ft = catch_ft
        # traffic_turns (stage 3, off): an aircraft a copy shows losing separation with a departure or the other
        # traffic is tried on turns of 30 and 60 degrees either way from its track, held for as long as the copies
        # fly, whatever it was doing (kind 12): a climbing aircraft passes through every level, and one going
        # direct to its stack or holding had only its descent stopped at the thousand above or below to try
        # (practice sessions 15 and 41, 7 December 2026: an arrival coming down north-west of the field through a
        # Heathrow departure)
        self.traffic_turns = traffic_turns
        # look_soon (off): a look with none of the pupil's aircraft about is not counted, so the first look with
        # some comes at once (at the start of a session, and after a change of runway, the first came some 40 s in:
        # on a fresh change hour of 13 December 2026 a loss began at 40 s with nothing looked at since the change);
        # and a look that finds trouble ahead is followed by another LOOK_SOON_S after it, not LOOK_EVERY_S.
        self.look_soon, self.trouble_at = look_soon, None
        # confirm (off): how many sets of crews not yet drawn the best changes of a look, and doing nothing, are flown
        # with again before one is made (_confirmed). A look goes on to its tries only where the first set of crews
        # ran into trouble, and the change made is the best of a dozen or more over those same crews: both flatter it.
        # Over the looks of 2,256 stored flights a change picked blindly came out 0.72 better than doing nothing, and
        # doing nothing with other crews came out better by as much (21 December 2026).
        self.confirm = confirm
        # advice (off): networks that tell from the picture what each change will gain (taught on what the look-ahead
        # found in 2,256 stored flights: runs/pupil/round3/value.py). At a look with trouble only the ADVICE_KEEP
        # changes they expect the most of are flown, with ADVICE_DRAWS sets of crews in place of the usual two, and
        # neither those nor doing nothing with the set that ran into the trouble, which flatters every change.
        self.advice = advice
        # hold_weight, traffic_margin (stage 3, off): see HOLD_TROUBLE_S and TRAFFIC_MARGIN. Arrivals the departure
        # controller stops departures for, in the departures' way at 6,000 to 7,000 ft where real arrivals keep to
        # 9,000 to 14,000 ft (on the 48 practice hours it stopped 60 departures for 185 minutes, the real arrivals
        # of the eight busiest would have needed it for 3)
        self.hold_weight, self.traffic_margin = hold_weight, traffic_margin
        self.way_slowed = way_slowed
        self.final_levels = final_levels
        # priority: an aircraft in an emergency (its view says so) is given priority (_priority): off its stack at
        # once, told to expedite, a way straight in looked for for it with room made, and in every copy's score its
        # minutes in the air count URGENT_WEIGHT each, so that a change that lands it sooner is worth making and one
        # that delays it is not.
        # urgent_weight: that weighing alone, at this much a minute, with nothing forced: the pupil's own answers for
        # the emergency and for the others are tried as any are, and those that land the emergency sooner come out
        # ahead (for a pupil taught the planner's priority: its lesson held to where trying shows it pays).
        self.priority, self.urgent_seen, self.urgent_last = priority, set(), {}
        self.urgent_weight = URGENT_WEIGHT if priority else urgent_weight
        # urgent_way (with urgent_weight, off): the look for an emergency also looks for a way straight in for one
        # that is on a heading already (_urgent_look), made only where the copies have it safe and sooner.
        self.urgent_way = urgent_way
        if priority:
            flight.urgent_nearer_nm = URGENT_NEARER_NM  # (the pupil's own sequencing gives it the next place)
        self.sift, self.quicker, self.quick_last = sift, quicker, {}
        self.way_in, self.way_tried = way_in, {}  # (way_tried: cs -> [how often, when last])
        self.ways: list[dict] = []  # every way straight in tried, and how it came out (for diagnosis)
        self.shorter, self.short_tried = shorter, {}  # (short_tried: cs -> how often)
        self.shorts: list[dict] = []  # every shorter final tried, how it came out, and where the aircraft joined
        # Paced by the network's judge of trouble ahead, (low, high): no look while its highest mark for an aircraft
        # is under low (but one every JUDGE_LATEST_S all the same); where a mark is high or more, a look as soon as
        # JUDGE_SOON_S after the last, with every set of crews flown to see whether there is trouble (not the first
        # alone). None: a look every LOOK_EVERY_S, as ever.
        self.judge = judge
        self.idle_room, self.last_release = idle_room, -1e9
        self.crews = LookAhead(known_copies=True, seed=seed)  # (only for what has been seen of each crew: know)
        self.rng = random.Random(seed)
        self.last_look = -1e9
        self.stats: Counter = Counter()
        self.changes: list[dict] = []
        self.looks: list[dict] | None = [] if keep_looks else None  # each look with trouble, for diagnosis
        # Every look, to learn from: what each copy flown showed ahead, and at a look with trouble every change tried
        # with what it gained, not only the one made (fly writes them out beside the flight's steps).
        self.record: list[dict] | None = [] if record else None

    def _ahead(self, copy: dict) -> dict:
        """What a copy showed, for the record of a look."""
        return {"losses": copy["losses"], "go_arounds": copy["go_arounds"], "gaps": copy["gaps"],
                **({"holds": copy["holds"], "held": round(copy.get("held_minutes", 0.0), 2)} if "holds" in copy else {}),
                "late": list(copy.get("late", ())), "minutes": round(copy["aircraft_minutes"], 2),
                "to_go": round(copy.get("minutes_to_go", 0.0), 2), "score": round(self.score(copy), 3)}

    def score(self, copy: dict) -> float:
        from approach.ai.lookahead import gap_cost

        return -(5.0 * len(copy["losses"]) + 3.0 * (len(copy["go_arounds"]) + len(copy.get("late", ())))
                 + 3.0 * len(copy["gaps"]) + gap_cost() * copy.get("short", 0.0) + 3.0 * len(copy.get("left_area", ()))
                 + CELL_WEIGHT * len(copy.get("cells", ()))
                 + (getattr(self, "urgent_weight", 0.0) or (URGENT_WEIGHT if getattr(self, "priority", False) else 0.0))
                 * copy.get("urgent_minutes", 0.0)
                 + self.time_weight * (copy["aircraft_minutes"]
                                       + (copy.get("minutes_to_go", 0.0) if self.to_go else 0.0)
                                       # (stage 3: a departure's minute of waiting counts as an arrival's in the air)
                                       + copy.get("departure_minutes", 0.0))
                 + getattr(self, "hold_weight", 0.0) * copy.get("held_minutes", 0.0))

    def alternatives(self, cs: str, going_around: bool = False, losing: bool = False,
                     weather: bool = False, traffic: bool = False) -> list[tuple]:
        """The changes to try for an aircraft, from what it has been told: (aircraft, kind of answer, answer), and
        for one that is to be held longer than the rest, for how long. ``going_around``: the copy showed this
        aircraft going around. ``losing``: it showed it in a loss of separation. ``weather``: it showed it going
        into a storm cell: on a heading, it is tried on wider turns too (CELL_TURNS), each held for as long as the
        copies fly."""
        mode, hdg, alt, spd = self.flight.done.get(cs)
        v = next((v for v in self.env.session.world.views() if v.cs == cs), None)
        on_final = bool(getattr(v, "loc", False))
        out = []
        if spd and self.gaps and on_final:
            # with close gaps as trouble, on the final approach: no faster speed, and a slower one stands for as
            # long as the copies fly (see the class's notes)
            out += [(cs, 3, c, self.horizon_s) for c in (spd - 1, spd - 2) if 1 <= c < N_SPD]
        elif spd:
            out += [(cs, 3, c) for c in (spd - 1, spd - 2, spd + 1) if 1 <= c < N_SPD]
        if alt and alt + 1 < N_ALT and not (on_final and not getattr(self, "final_levels", True)):
            # (final_levels off: an aircraft on the localiser is left at its level. A level above the one it has,
            # tried for one coming down the glide path, is a climb off the approach: a go-around by another name,
            # which a copy does not count as one. On a hard hour, 6 December 2026, an aircraft a copy showed going
            # around was told to climb to 4,000 ft under four miles from the runway, and went around.)
            out.append((cs, 2, alt + 1))
        if (self.level_holds and losing and (alt or getattr(self, "catch_ft", 0.0)) and v is not None
                and not on_final):
            # coming down towards a loss of separation: its descent stopped at the thousand below or the thousand
            # above where it is, for long enough for the other aircraft to pass (see the class's notes). With
            # catch_ft, an aircraft told no level yet is tried at either as well (a level to keep: see catch_ft)
            for level in (math.floor(v.alt_ft / 1000.0) * 1000.0, math.ceil(v.alt_ft / 1000.0) * 1000.0):
                c = alt_class(level)
                if alt < c < N_ALT and (cs, 2, c, LEVEL_HOLD_S) not in out:
                    out.append((cs, 2, c, LEVEL_HOLD_S))
        tried = getattr(self.flight, "forced", {}).get(cs, {}).get(1, (0, -1e9))[1] > self.env.session.t
        if (going_around and self.turn_ins and hdg and getattr(v, "cleared", None) is not None and not on_final
                and (mode == 6 or tried)):
            # turning in (cleared for the approach by the pupil, or on a turn-in heading tried before and still
            # held), and the copy shows it going around (see above): where two come out the same, the smaller turn
            out += [(cs, 1, (hdg - 1 + d) % 72 + 1, self.horizon_s) for d in (-2, 2, -4, 4)]
        elif mode == 1 and hdg:
            out += [(cs, 1, (hdg - 1 + d) % 72 + 1) for d in (-2, 2)]
            if weather:
                out += [(cs, 1, (hdg - 1 + d) % 72 + 1, self.horizon_s) for d in CELL_TURNS]
        if mode:
            out.append((cs, 0, mode))  # whatever the pupil would have it do next, not yet
        if weather and mode in (2, 3, 4, 5):
            # going direct to a fix or holding at one, and a copy shows it going into a storm cell: on a heading
            # instead (the pupil's own), for as long as the copies fly
            out.append((cs, 0, 1, self.horizon_s))
        if traffic and getattr(self, "traffic_turns", False) and v is not None and not on_final:
            # losing separation with a departure or the other traffic: turned 30 or 60 degrees either way from
            # where it is going, for as long as the copies fly (see the class's traffic_turns)
            k = hdg_class(getattr(v, "trk", None) or getattr(v, "hdg", 0.0), self.flight.geo)
            out += [(cs, 12, (k - 1 + d) % 72 + 1, self.horizon_s) for d in (-6, 6, -12, 12)]
        if getattr(self.flight, "no_climbs", False) and v is not None and v.alt_ft >= CLIMB_FROM_FT:
            out = [c for c in out if not (c[1] == 2 and is_climb(c[2], v.alt_ft))]  # no climb is tried
        return out

    def _fly(self, jobs: list[tuple[int, tuple | None]], horizon_s: float | None = None) -> list[dict]:
        """Each (crews, change) flown on in its own forked copy, ``workers`` at a time."""
        horizon_s = self.horizon_s if horizon_s is None else horizon_s
        out, running, queue = [None] * len(jobs), {}, list(enumerate(jobs))
        while queue or running:
            while queue and len(running) < self.workers:
                i, (seed, change) = queue.pop(0)
                r, w = os.pipe()
                pid = os.fork()
                if pid == 0:  # the copy
                    os.close(r)
                    try:
                        res = _try_copy(self.env, self.flight, seed, change, horizon_s, self.hold_s, self.turn_ins,
                                        self.gaps, self.margin_nm, getattr(self, "catch_ft", 0.0),
                                        bool(getattr(self, "hold_weight", 0.0)), getattr(self, "traffic_margin", None))
                    except Exception as e:  # noqa: BLE001
                        res = {"error": repr(e)}
                    with os.fdopen(w, "w") as f:
                        json.dump(res, f)
                    os._exit(0)
                os.close(w)
                running[pid] = (i, r)
            pid, _ = os.wait()
            i, r = running.pop(pid)
            with os.fdopen(r) as f:
                text = f.read()
            out[i] = json.loads(text) if text else {"error": "no result"}
        self.stats["copies"] += len(jobs)
        return out

    def look(self) -> None:
        """Call before each step of the session: at a look, fly the copies, and make at most one change."""
        env, flight = self.env, self.flight
        world = env.session.world
        t = env.session.t
        if getattr(self, "shorter", False):
            self._joined(world)
        since = t - self.last_look
        here = {v.cs for v in world.views() if flight.owner.get(v.cs) == "pupil"}
        marked = False
        if self.judge is None:
            soon = getattr(self, "look_soon", False) and self.trouble_at is not None and self.trouble_at == self.last_look
            if since < (LOOK_SOON_S if soon else LOOK_EVERY_S):
                return
            if getattr(self, "look_soon", False) and not here:
                return  # (not counted: the first look with some of the pupil's aircraft comes at once)
            self.stats["looks_soon"] += soon
        else:  # (an aircraft the judge has not seen yet counts as marked: it is looked at)
            top = max((flight.judged.get(cs, 1.0) for cs in here), default=0.0)
            marked = top >= self.judge[1]
            if since < (JUDGE_SOON_S if marked else LOOK_EVERY_S):
                return
            if here and top < self.judge[0] and since < JUDGE_LATEST_S:
                if getattr(self, "_skipped_after", None) != self.last_look:  # (counted once for a wait)
                    self._skipped_after = self.last_look
                    self.stats["looks_skipped"] += 1
                return
            self.stats["looks_soon"] += since < LOOK_EVERY_S
        self.last_look = t
        if not here:
            return
        self.crews.know(world)
        seeds = [self.rng.randrange(1 << 30) for _ in range(self.draws)]
        if getattr(self, "priority", False) and self._priority(t, here, seeds):
            return
        if getattr(self, "urgent_weight", 0.0) and not getattr(self, "priority", False) and self._urgent_look(
                t, here, seeds):
            return
        if self.idle and self._release(t, here, seeds):
            return
        # The first copy: is there trouble ahead at all? (Marked by the judge: every set of crews, at once.)
        base = self._fly([(s, None) for s in (seeds if marked else seeds[:1])])
        self.stats["looks"] += 1
        if any("error" in b for b in base):
            self.stats["errors"] += 1
            return
        rec = None
        if self.record is not None:
            rec = {"t": round(t), "ahead": [self._ahead(b) for b in base]}
            self.record.append(rec)
        involved = set()
        for b in base:
            for pair in b["losses"] + (b["gaps"] if self.gaps else []):
                involved.update(pair)
            involved.update(b["go_arounds"])
            involved.update(b.get("cells", ()))
            involved.update(a for a, _ in b.get("holds", ()))  # (hold_weight: an arrival a departure is stopped for)
        involved &= here
        if involved and getattr(self, "look_soon", False):
            self.trouble_at = t
        if not involved:
            if getattr(self, "way_in", False) and self._way_in(t, here, seeds, base):
                return
            if getattr(self, "shorter", False) and self._shorter(t, here, seeds, base):
                return
            if getattr(self, "quicker", False):
                self._quicker(t, here, seeds, base)
            return
        self.stats["looks_with_trouble"] += 1
        if self.second and len(base) < len(seeds):  # the trouble in the other copies counts too: flown now, not with the tries
            base = base + self._fly([(s, None) for s in seeds[1:]])
            if any("error" in b for b in base):
                self.stats["errors"] += 1
                return
            for b in base[1:]:
                for pair in b["losses"] + (b["gaps"] if self.gaps else []):
                    involved.update(pair)
                involved.update(b["go_arounds"])
                involved.update(b.get("cells", ()))
                involved.update(a for a, _ in b.get("holds", ()))
            involved &= here
        holding = {a for b in base for a, _ in b.get("holds", ())}  # (tried as one losing separation with traffic)
        losing = {cs for b in base for pair in b["losses"] for cs in pair} | holding
        going = {cs for b in base for cs in b["go_arounds"]}
        wet = {cs for b in base for cs in b.get("cells", ())}
        with_traffic = {cs for b in base for pair in b["losses"]
                        if any(str(p).startswith(("departure ", "traffic ")) for p in pair) for cs in pair} | holding
        cands = [c for cs in sorted(involved)
                 for c in self.alternatives(cs, cs in going, cs in losing, cs in wet, cs in with_traffic)]
        if not cands:
            return
        n, kept, least = len(seeds), None, self.min_gain
        if getattr(self, "advice", None):
            cands, least = self._advised(t, cands), ADVICE_MIN_GAIN
            seeds = [self.rng.randrange(1 << 30) for _ in range(ADVICE_DRAWS)]
            res = self._fly([(s, None) for s in seeds] + [(s, c) for c in cands for s in seeds])
            base, res, n = res[:len(seeds)], res[len(seeds):], len(seeds)
        elif getattr(self, "sift", False) and n > 1:
            # each change with the first set of crews; the other sets only for those that helped there (see the class)
            rest = [(s, None) for s in seeds[len(base):]]
            first = self._fly(rest + [(seeds[0], c) for c in cands])
            base, first = base + first[:len(rest)], first[len(rest):]
            if any("error" in b for b in base):
                self.stats["errors"] += 1
                return
            one = [None if "error" in r else self.score(r) - self.score(base[0]) for r in first]
            kept = sorted((k for k, g in enumerate(one) if g is not None and g > 0), key=lambda k: -one[k])[:SIFT_KEEP]
            more = self._fly([(s, cands[k]) for k in kept for s in seeds[1:]])
            res = [r for k in range(len(cands)) for r in [first[k]] * n]  # (a change dropped: its one copy, n times)
            for j, k in enumerate(kept):
                res[k * n + 1:(k + 1) * n] = more[j * (n - 1):(j + 1) * (n - 1)]
            self.stats["sifted_out"] += len(cands) - len(kept)
        elif len(base) < len(seeds):
            res = self._fly([(s, None) for s in seeds[1:]] + [(s, c) for c in cands for s in seeds])
            base, res = base + res[:len(seeds) - 1], res[len(seeds) - 1:]
        else:
            res = self._fly([(s, c) for c in cands for s in seeds])
        if any("error" in b for b in base):
            self.stats["errors"] += 1
            return
        base_score = float(np.mean([self.score(b) for b in base]))
        best, best_gain, gains = None, None, []
        for k, cand in enumerate(cands):
            mine = res[k * len(seeds):(k + 1) * len(seeds)]
            if any("error" in r for r in mine):
                continue
            if kept is not None and k not in kept:  # dropped after the first set: its gain over that set, never made
                gains.append((cand, round(one[k], 2)))
                continue
            gain = float(np.mean([self.score(r) for r in mine])) - base_score
            gains.append((cand, round(gain, 2)))
            if gain >= least and (best_gain is None or gain > best_gain):
                best, best_gain = cand, gain
        if getattr(self, "confirm", 0) and best is not None:
            best, best_gain, again = self._confirmed(gains)
            if rec is not None:
                rec["confirmed"] = again
        if rec is not None:
            rec.update(ahead=[self._ahead(b) for b in base], tried=gains, made=best)
        if self.looks is not None:
            self.looks.append({"t": round(t), "involved": sorted(involved), "made": best, "tried": gains,
                               "ahead": [{k: b[k] for k in ("losses", "go_arounds", "gaps")} for b in base]})
        if best is None:
            return
        made = [(best, best_gain)]
        if self.second:
            also = self._second(best, cands, res, gains, seeds, here)
            if self.looks is not None:
                self.looks[-1]["second"] = also
            made += [also] if also is not None else []
        for k, (c, gain) in enumerate(made):
            hold = c[3] if len(c) > 3 else self.hold_s
            flight.force(c[0], c[1], c[2], t + hold)
            self.stats["changes"] += 1
            self.stats["second_changes"] = self.stats.get("second_changes", 0) + k
            self.changes.append({"t": round(t), "aircraft": c[0],
                                 "kind": HEADS[c[1]][0] if c[1] < len(HEADS) else {12: "turn"}.get(c[1], str(c[1])),
                                 "answer": c[2],
                                 "gain": round(gain, 2), **({"held_s": round(hold)} if len(c) > 3 else {}),
                                 **({"second": True} if k else {})})

    def _advised(self, t: float, cands: list) -> list:
        """``advice``: of the changes that could be tried, those the networks of worth expect the most of (ADVICE_KEEP),
        and any they cannot tell the worth of (not one of the pupil's four kinds of answer, or an aircraft it does
        not see). A turn whatever the aircraft is doing (kind 12) is told as the heading it is."""
        x, m, row = self.flight.picture(t)
        with torch.no_grad():
            outs = [net(torch.from_numpy(x[None]), torch.from_numpy(m[None]))[0] for net in self.advice]
        worth, rest = [], []
        for c in cands:
            kind = 1 if c[1] == 12 else c[1]
            if c[0] in row and kind < len(HEADS) and 0 <= c[2] < HEADS[kind][1]:
                worth.append((float(np.mean([float(o[HEADS[kind][0]][0, row[c[0]], c[2]]) for o in outs])), c))
            else:
                rest.append(c)
        self.stats["advised_out"] += max(0, len(worth) - ADVICE_KEEP)
        return [c for _, c in sorted(worth, key=lambda w: -w[0])[:ADVICE_KEEP]] + rest

    def _confirmed(self, gains: list) -> tuple:
        """``confirm``: the changes worth making that came out best at this look (CONFIRM_KEEP of them) and doing
        nothing, flown again with ``confirm`` sets of crews not yet drawn. The best over those alone is made, if it
        beats doing nothing by CONFIRM_MIN_GAIN. (the change or None, its gain, every change flown again with its gain)"""
        best = [c for c, g in sorted(gains, key=lambda g: -g[1]) if g >= self.min_gain][:CONFIRM_KEEP]
        fresh = [self.rng.randrange(1 << 30) for _ in range(self.confirm)]
        res = self._fly([(s, c) for c in [None, *best] for s in fresh])
        n = len(fresh)
        nothing, again = res[:n], []
        if any("error" in r for r in nothing):
            self.stats["errors"] += 1
            return None, None, []
        for k, c in enumerate(best, 1):
            mine = res[k * n:(k + 1) * n]
            if not any("error" in r for r in mine):
                again.append((c, round(float(np.mean([self.score(a) - self.score(b) for a, b in zip(mine, nothing)])), 2)))
        c, gain = max(again, key=lambda g: g[1], default=(None, None))
        self.stats["confirm_looks"] += 1
        self.stats["confirm_other"] += c is not None and gain >= CONFIRM_MIN_GAIN and c != best[0]
        if c is None or gain < CONFIRM_MIN_GAIN:
            self.stats["confirm_none"] += 1
            return None, None, again
        return c, gain, again

    def _second(self, best: tuple, cands: list, res: list, gains: list, seeds: list[int], here: set):
        """``second``: a second change at the same look, for trouble the first leaves alone. The copies flown with
        the first change show what trouble is left; of it, the trouble the first change's aircraft is not in. The
        changes tried for the pupil's aircraft in that, that were worth making on their own, are flown again
        together with the first (the best SECOND_TRIES of them), and the best is made too if the two together come
        out better than the first alone by the gain any change needs. (the change, its gain over the first alone)"""
        n, k = len(seeds), cands.index(best)
        mine = res[k * n:(k + 1) * n]
        left = set()
        for r in mine:
            for item in r["losses"] + (r["gaps"] if self.gaps else []) + [[cs] for cs in r["go_arounds"]]:
                if best[0] not in item:
                    left.update(item)
        left &= here
        others = sorted((g for g in gains if g[0][0] in left and g[0][0] != best[0] and g[1] >= self.min_gain),
                        key=lambda g: -g[1])[:SECOND_TRIES]
        if not others:
            return None
        first_score = float(np.mean([self.score(r) for r in mine]))
        both = self._fly([(s, [best, c]) for c, _ in others for s in seeds])
        also = None
        for j, (c, _) in enumerate(others):
            rs = both[j * n:(j + 1) * n]
            if any("error" in r for r in rs):
                continue
            gain = float(np.mean([self.score(r) for r in rs])) - first_score
            if gain >= self.min_gain and (also is None or gain > also[1]):
                also = (c, gain)
        return also


    def _heading_to(self, v, join_nm: float) -> tuple[float, float, float]:
        """way_in: the heading (true) that tracks from the aircraft straight to the place ``join_nm`` out on the
        final approach line, in the wind the aircraft is in; the miles to it; the angle its track meets the line at."""
        ap = self.env.session.world.airport
        jx, jy = ap.centreline_point(self.flight.geo["runway"], join_nm)
        dx, dy = jx - v.x, jy - v.y
        track = math.atan2(dx, dy)
        across = v.wind_e_kt * math.cos(track) - v.wind_n_kt * math.sin(track)  # the wind from its left, kt
        drift = math.asin(max(-0.5, min(0.5, across / max(v.tas_kt, 150.0))))
        return (math.degrees(track - drift) % 360.0, math.hypot(dx, dy),
                math.degrees(math.atan2(abs(v.lateral), v.along - join_nm)))

    def _priority(self, t: float, here: set, seeds: list[int]) -> bool:
        """priority: at every look, for each aircraft in an emergency that the pupil has and that is not yet on the
        localiser. The first time it is seen it is taken off its stack for good and told to expedite (the safety
        check still vets every instruction). Then, every URGENT_EVERY_S until one is made, a way straight in is
        looked for for it as the look for a way straight in does it, slowed and with room made, from nearer in and
        on either side of the line; with its minutes weighing as they do in the score, a way in that lands it
        sooner is made where it is as safe as nothing changed. Whether a way in was made at this look."""
        world, flight = self.env.session.world, self.flight
        for v in sorted(world.views(), key=lambda v: v.cs):
            if not getattr(v, "emergency", False) or v.cs not in here or v.loc:
                continue
            if v.cs not in self.urgent_seen:
                self.urgent_seen.add(v.cs)
                flight.force(v.cs, 4, 1, t + URGENT_HELD_S)
                flight.force(v.cs, 5, 1, t + URGENT_HELD_S)
                self.stats["emergencies"] += 1
                self.changes.append({"t": round(t), "aircraft": v.cs, "kind": "priority", "answer": 1,
                                     "held_s": round(URGENT_HELD_S)})
            if v.cs in getattr(flight, "on_way", {}) and t < flight.on_way[v.cs]:
                continue  # on a way in already
            if t - self.urgent_last.get(v.cs, -1e9) < URGENT_EVERY_S:
                continue
            self.urgent_last[v.cs] = t
            slowed, self.way_slowed = self.way_slowed, True
            try:
                if self._way_in(t, here, seeds, [{}], urgent=v.cs):
                    return True
            finally:
                self.way_slowed = slowed
        return False

    def _way_in(self, t: float, here: set, seeds: list[int], base: list[dict], urgent: str | None = None) -> bool:
        """The look for a way straight in (see the class), at a look whose first copy showed no trouble: whether
        an aircraft was brought straight towards the final approach. ``urgent``: for this aircraft alone, one in an
        emergency (_priority): whatever it has been told, from nearer in, on either side of the line, and however
        often it has been tried."""
        world, flight = self.env.session.world, self.flight
        to_do = base[0].get("told_mode") or {}
        for v in sorted(world.views(), key=lambda v: -math.hypot(v.along, v.lateral)):
            often, last = self.way_tried.get(v.cs, (0, -1e9))
            if urgent is not None:
                if (v.cs != urgent or v.cs not in here or v.loc or v.phase != "vectoring"
                        or getattr(world.pilots.get(v.cs), "hold_fix", None) is not None
                        or v.along < URGENT_ALONG_NM or math.hypot(v.along, v.lateral) < URGENT_BEYOND_NM):
                    continue
            elif (v.cs not in here or to_do.get(v.cs) not in (0, 2, 3) or v.loc or v.phase != "vectoring"
                    or v.lateral * self._south() < 0.0  # (on the far side of the line: not tried, see the class)
                    or getattr(world.pilots.get(v.cs), "hold_fix", None) is not None
                    or v.along < (WAY_AGAIN_ALONG_NM if often else WAY_ALONG_NM)
                    or math.hypot(v.along, v.lateral) < (WAY_AGAIN_BEYOND_NM if often else WAY_BEYOND_NM)
                    or often >= WAY_TRIES or t - last < WAY_EVERY_S or t < flight.off_stack.get(v.cs, -1e9)):
                continue
            nearest = URGENT_JOIN_NM if urgent is not None else WAY_JOIN_NM[0]  # (an emergency may join nearer in)
            near = min(max(v.along - abs(v.lateral) / math.tan(math.radians(WAY_MEET_DEG)), nearest), WAY_JOIN_NM[1])
            before = flight.done.get(v.cs)[3]
            keep = (0 if before == 0 and v.alt_ft >= OWN_SPEED_ABOVE_FT
                    else max(before, min(N_SPD - 1, int((v.cas_kt - 145.0) // 10))))
            field_ft = world.airport.runways[flight.geo["runway"]].elevation_ft
            cands, joins, slopes, slowed = [], [], [], []
            for join in (near, near + WAY_FURTHER_NM):
                if v.along - join < 3.0:
                    continue
                heading, miles, meets = self._heading_to(v, join)
                if meets > WAY_MOST_DEG:
                    continue
                hold = max(60.0, (miles - WAY_SHORT_NM) / max(v.gs_kt, 150.0) * 3600.0)
                slope = (v.alt_ft - field_ft) / (miles + join)
                hurry = [(v.cs, 5, 1, hold + WAY_OFF_STACK_S)] if slope >= WAY_HURRY_FT_PER_NM else []
                if urgent is not None:
                    # an emergency: told to expedite whatever the slope, and down to the level of the glide path
                    # where it joins (the pupil, left to give its levels as it does for any arrival, left one 3,000 ft
                    # high at the line, and every copy had it go around)
                    level = max(URGENT_LEVEL_FT, round(world.runway.glide_path_altitude_ft(join) / 1000.0) * 1000.0)
                    hurry = [(v.cs, 5, 1, hold + WAY_OFF_STACK_S)]
                    if level < v.alt_ft - 300.0:
                        hurry.append((v.cs, 2, alt_class(level), hold + WAY_OFF_STACK_S))
                cands.append([(v.cs, 4, 1, hold + WAY_OFF_STACK_S), (v.cs, 1, hdg_class(heading, flight.geo), hold),
                              (v.cs, 3, keep, QUICK_HOLD_S), (v.cs, 6, 1, hold + WAY_OFF_STACK_S)] + hurry)
                joins.append(join)
                slopes.append(slope)
                slowed.append(False)
                if getattr(self, "way_slowed", False):  # the same way, slowed towards the line and turned onto it
                    side = self._south() if v.lateral * self._south() >= 0.0 else -self._south()  # (its own side)
                    close = hdg_class(flight.geo["course"] - SHORT_CLOSE_DEG * side, flight.geo)
                    cands.append([(v.cs, 4, 1, hold + WAY_OFF_STACK_S),
                                  (v.cs, 1, hdg_class(heading, flight.geo), hold + WAY_TURN_S),
                                  (v.cs, 3, keep, QUICK_HOLD_S), (v.cs, 6, 1, hold + WAY_OFF_STACK_S),
                                  (v.cs, 9, 1, hold + WAY_OFF_STACK_S), (v.cs, 10, close, hold + SHORT_CLOSE_S)] + hurry)
                    joins.append(join)
                    slopes.append(slope)
                    slowed.append(True)
            if not cands:
                continue
            self.way_tried[v.cs] = (often + 1, t)
            self.stats["looks_for_a_way_in"] += 1
            way = {"t": round(t), "aircraft": v.cs, "alt_ft": round(v.alt_ft), "cas_kt": round(v.cas_kt),
                   "joins_nm": [round(j, 1) for j in joins], "ft_per_nm": [round(x) for x in slopes],
                   **({"slowed": slowed} if any(slowed) else {})}
            self.ways.append(way)
            n = len(seeds)
            res = self._fly([(s, None) for s in seeds] + [(seeds[0], c) for c in cands], WAY_HORIZON_S)
            base, first = res[:n], res[n:]
            if any("error" in r for r in base):
                self.stats["errors"] += 1
                way["outcome"] = "a copy failed"
                return False
            # as safe: with the same crews, no more trouble than with nothing changed, and none this aircraft is in
            safe = lambda r, b: "error" not in r and self._harm(r) <= self._harm(b) and not self._in_trouble(r, v.cs)  # noqa: E731
            if getattr(self, "way_slowed", False):  # a slowed way in that another aircraft is in the way of: room made
                room = self._room(v, seeds[0], base[0], first, cands, slowed, safe, urgent is not None)
                for k, others, cand in room:
                    cands.append(cand)
                    joins.append(joins[k])
                    slopes.append(slopes[k])
                    slowed.append(True)
                if room:
                    first += self._fly([(seeds[0], cand) for _, _, cand in room], WAY_HORIZON_S)
                    way["room_for"] = [others for _, others, _ in room]
                for _ in range(URGENT_ROOM_ROUNDS - 1 if urgent is not None and room else 0):
                    # an emergency: where a way with room made is still not as safe, the aircraft now in its way wait
                    # too, and it is flown again
                    more = []
                    for k in range(len(cands)):
                        waiting = sorted({c[0] for c in cands[k] if c[1] == 11})
                        if not waiting or "error" in first[k] or safe(first[k], base[0]):
                            continue
                        extra = [cs for cs in self._in_the_way(v, [first[k]], True) if cs not in waiting]
                        if extra and len(waiting) + len(extra) <= URGENT_ROOM_FOR and not any(
                                sorted(waiting + extra) == sorted({c[0] for c in other if c[1] == 11}) for other in cands):
                            more.append((k, waiting + extra,
                                         self._with_room(v, [c for c in cands[k] if c[1] != 11], waiting + extra)))
                    if not more:
                        break
                    for k, others, cand in more:
                        cands.append(cand)
                        joins.append(joins[k])
                        slopes.append(slopes[k])
                        slowed.append(True)
                    first += self._fly([(seeds[0], cand) for _, _, cand in more], WAY_HORIZON_S)
                    way["room_for"] = way.get("room_for", []) + [others for _, others, _ in more]
            made = self._way_made(v, t, seeds, base, first, cands, safe, way, slopes)
            if made is None:
                if often == 0 and min(slopes) >= WAY_RUN_ON_FT_PER_NM:
                    return self._run_on(v, t, seeds, base, keep, safe, way)
                return False
            best, gain = made
            for c in cands[best]:
                flight.force(c[0], c[1], c[2], t + c[3])
            self.stats["ways_in_made"] += 1
            way["outcome"] = "made"
            was_slowed = any(c[1] == 9 for c in cands[best])
            self.changes.append({"t": round(t), "aircraft": v.cs, "kind": "straight in", "answer": cands[best][1][2],
                                 "join_nm": round(joins[way.pop("_of", best)], 1), "gain": round(gain, 2),
                                 "held_s": round(cands[best][1][3]),
                                 "expedite": any(c[1] == 5 for c in cands[best]),
                                 **({"slowed": True} if was_slowed else {}),
                                 **({"room_made_by": sorted({c[0] for c in cands[best]} - {v.cs})}
                                    if any(c[0] != v.cs for c in cands[best]) else {})})
            if was_slowed:
                way["made_slowed"] = True
            return True
        return False

    def _south(self) -> float:
        """The side of the final approach line (-1 left, +1 right, as seen on final, like an aircraft's lateral)
        that lies to the south: the side the pupil's teacher works from, on either runway."""
        ap, runway = self.env.session.world.airport, self.flight.geo["runway"]
        return -1.0 if ap.centreline_point(runway, 10.0, -1.0)[1] < ap.centreline_point(runway, 10.0, 1.0)[1] else 1.0

    def _room(self, v, seed: int, base: dict, first: list[dict], cands: list, slowed: list[bool], safe,
              urgent: bool = False) -> list:
        """way_slowed: for each slowed way in whose copy with the first crews has the aircraft itself come right
        but in a loss of separation or a close gap with another on its downwind (_in_the_way): the same way with
        those others waiting on their headings until this aircraft is on the localiser, so that it goes first and
        they are turned in behind it (_with_room). Returns (the way's place among ``cands``, the others, the way
        with them waiting) for each. The real controllers do this: in the recorded hour of 28 November an arrival
        brought straight in landed 9.3 minutes after its handover, and the aircraft ahead of it on the downwind,
        which the pupil landed in 14.8 minutes, was landed after it, in 16.9."""
        out = []
        for k, r in enumerate(first):
            if not slowed[k] or "error" in r or safe(r, base):
                continue
            held = self._in_the_way(v, [r], urgent)
            if held:
                out.append((k, held, self._with_room(v, cands[k], held)))
        return out

    @staticmethod
    def _with_room(v, cand: list, held: list[str]) -> list:
        """way_slowed: the way in ``cand`` with the aircraft ``held`` waiting on their headings until this one is on
        the localiser (Flight._waits), and WAY_ROOM_MOST_S after its heading towards the line ends at the latest."""
        return list(cand) + [(cs, 11, v.cs, cand[1][3] + WAY_ROOM_MOST_S) for cs in held]

    def _in_the_way(self, v, copies: list[dict], urgent: bool = False) -> list[str]:
        """way_slowed: the aircraft on a downwind that copies show in a loss of separation or a close gap with this
        one, where this one itself came right in them (no go-around, not late, not out of the area): those room can
        be made for. None where any of them is not on a downwind heading, or there are more than WAY_ROOM_FOR.
        ``urgent`` (for an aircraft in an emergency): every such aircraft that is on a heading and not yet cleared
        for the approach, whichever way it is heading and whatever became of this one in the copies, up to
        URGENT_ROOM_FOR of them; the others in its way (holding, cleared, on the localiser) cannot be made to wait."""
        world, flight = self.env.session.world, self.flight
        views, course = {x.cs: x for x in world.views()}, flight.geo["course"]
        others = set()
        for r in copies:
            if "error" in r or (not urgent and (v.cs in r["go_arounds"] or v.cs in r.get("late", ())
                                                or v.cs in r.get("left_area", ()))):
                return []
            others |= {cs for pair in r["losses"] + r["gaps"] if v.cs in pair for cs in pair if cs != v.cs}
        if urgent:
            able = []
            for cs in sorted(others):
                o, told = views.get(cs), flight.done.get(cs)
                if (o is not None and told is not None and told[0] == 1 and told[1] and not o.loc
                        and o.phase == "vectoring" and getattr(o, "cleared", None) is None):
                    able.append(cs)
            return able[:URGENT_ROOM_FOR]
        for cs in others:
            o, told = views.get(cs), flight.done.get(cs)
            if (o is None or told is None or told[0] != 1 or not told[1] or o.loc or o.phase != "vectoring"
                    or getattr(o, "cleared", None) is not None
                    or abs((o.hdg - course) % 360.0 - 180.0) > SHORT_DOWNWIND_DEG):
                return []
        return sorted(others) if 0 < len(others) <= WAY_ROOM_FOR else []

    def _way_made(self, v, t: float, seeds: list[int], base: list[dict], first: list[dict], cands: list,
                  safe, way: dict, slopes: list[float]) -> tuple[int, float] | None:
        """way_in: which of the ways in tried is to be made, and what it gains; None where none is (``way`` then
        says why). ``first``: each flown with the first set of crews."""
        one = [self.score(r) - self.score(base[0]) if safe(r, base[0]) else None for r in first]
        order = sorted((k for k, g in enumerate(one) if g is not None and g > 0), key=lambda k: -one[k])
        if not order:
            way["outcome"] = ("not as safe with the first crews" if all(g is None for g in one)
                              else "no quicker with the first crews")
            way["first"] = [None if "error" in r else self._trouble_of(r, v.cs, base[0]) for r in first]
            return None
        # The best with the first crews goes on to the other crews. way_slowed: where it is turned down there, the
        # next best does, up to WAY_NEXT of them: the way that gains most with one set of crews is often the one
        # left fastest, and the slowed one, a little behind it with the first crews, is the one that comes right
        # with the others (the hour of 28 November: 3.9 against 3.8 aircraft-minutes x 0.1 with the first crews; the
        # first went around with the second set, the slowed one landed with all six sets it was then tried with).
        order = order[:WAY_NEXT if getattr(self, "way_slowed", False) else 1]
        slowed = way.get("slowed") or [False] * len(cands)
        for place, best in enumerate(order):
            gain = self._way_right(v, seeds, base, first, cands, safe, way, slopes, best)
            failed = way.pop("_failed", [])
            if gain is None and slowed[best] and not any(c[1] == 11 for c in cands[best]):
                # Turned down with other crews over an aircraft on the downwind in its way: the same way with room
                # made for it, from the first crews on.
                held = self._in_the_way(v, failed)
                if held:
                    room = self._with_room(v, cands[best], held)
                    r = self._fly([(seeds[0], room)], WAY_HORIZON_S)[0]
                    if safe(r, base[0]) and self.score(r) - self.score(base[0]) > 0:
                        way.setdefault("turned_down", []).append(
                            {"way": best, **{k: way.pop(k) for k in ("outcome", "other", "more", "slow") if k in way}})
                        cands.append(room)
                        first.append(r)
                        slopes.append(slopes[best])
                        way.setdefault("room_for", []).append(held)
                        way["_of"], best = best, len(cands) - 1
                        gain = self._way_right(v, seeds, base, first, cands, safe, way, slopes, best)
                        way.pop("_failed", None)
            if gain is not None:
                if len(order) > 1 or place or "_of" in way:
                    way["way"] = best
                return best, gain
            way.pop("_of", None)
            if place + 1 < len(order):  # (what turned this one down is kept, and the next is tried)
                way.setdefault("turned_down", []).append(
                    {"way": best, **{k: way.pop(k) for k in ("outcome", "other", "more", "slow") if k in way}})
        return None

    def _way_right(self, v, seeds: list[int], base: list[dict], first: list[dict], cands: list, safe, way: dict,
                   slopes: list[float], best: int) -> float | None:
        """way_in: whether the way in ``best``, safe and quicker with the first set of crews, comes right with the
        others: what it gains over them all, or None (``way`` then says why)."""
        rest = self._fly([(s, cands[best]) for s in seeds[1:]], WAY_HORIZON_S)  # with the other crews
        if not all(safe(r, b) for r, b in zip(rest, base[1:])):
            way["outcome"] = "not as safe with the other crews"
            way["other"] = [None if "error" in r else self._trouble_of(r, v.cs, b) for r, b in zip(rest, base[1:])]
            way["_failed"] = [r for r, b in zip(rest, base[1:]) if not safe(r, b)]
            return None
        gain = (float(np.mean([self.score(r) for r in [first[best]] + rest]))
                - float(np.mean([self.score(b) for b in base])))
        if gain < WAY_MIN_GAIN:
            way["outcome"] = "gains too little"
            return None
        # The crew it has may be slower down than either set drawn: it must come right with more sets yet (no
        # trouble that it is in, and no more trouble than the worst of the copies with nothing changed).
        # (Their draws come from the look's own, not from the stream the looks draw theirs from: a way in that is
        # tried and turned down must leave every later look as it would have been, or a flight with the look for a
        # way in differs from one without it by the luck of other draws before any aircraft is brought in.)
        n_more = WAY_MORE_CREWS_STEEP if slopes[best] > WAY_STEEP_FT_PER_NM else WAY_MORE_CREWS
        more_seeds = [random.Random(seeds[0] + 7919 * (k + 1)).randrange(1 << 30) for k in range(n_more)]
        # And with its own crew flown as one of the slowest twentieth for the whole of the copy (_slow_crew): a
        # drawn crew wanders back to the middle of the spread, and the crew it has may not.
        more = self._fly([(sd, cands[best]) for sd in more_seeds]
                         + [(seeds[0], cands[best] + [(v.cs, 7, 0, 0.0)])], WAY_HORIZON_S)
        slow, worst = more.pop(), max(self._harm(b) for b in base)
        if any("error" in r or self._in_trouble(r, v.cs) or self._harm(r) > worst for r in more):
            way["_failed"] = [r for r in more if "error" in r or self._in_trouble(r, v.cs) or self._harm(r) > worst]
            way["outcome"] = "not as safe with more crews"
            way["more"] = [None if "error" in r else {**self._trouble_of(r, v.cs, base[0]), "harm": self._harm(r),
                                                      "worst_unchanged": worst} for r in more]
            return None
        if "error" in slow or self._in_trouble(slow, v.cs) or self._harm(slow) > worst:
            way["outcome"] = "not as safe with its own crew slow"
            way["slow"] = None if "error" in slow else {**self._trouble_of(slow, v.cs, base[0]), "harm": self._harm(slow),
                                                        "worst_unchanged": worst}
            return None
        return gain

    def _run_on(self, v, t: float, seeds: list[int], base: list[dict], keep: int, safe, way: dict) -> bool:
        """way_in: a steep way in was turned down at the first try. Whether the aircraft was left at its speed and
        told to expedite on the way it is going, so as to be lower when the way in is tried again (see the class)."""
        change = [(v.cs, 3, keep, WAY_RUN_ON_S), (v.cs, 5, 1, WAY_RUN_ON_S)]
        res = self._fly([(s, change) for s in seeds], WAY_HORIZON_S)
        if not all(safe(r, b) for r, b in zip(res, base)):
            way["outcome"] += "; not as safe to run on"
            return False
        gain = float(np.mean([self.score(r) for r in res])) - float(np.mean([self.score(b) for b in base]))
        if gain < -WAY_RUN_ON_TOLERANCE:
            way["outcome"] += "; slower run on"
            return False
        for c in change:
            self.flight.force(c[0], c[1], c[2], t + c[3])
        self.stats["run_ons"] += 1
        way["outcome"] += "; run on"
        self.changes.append({"t": round(t), "aircraft": v.cs, "kind": "run on", "answer": keep,
                             "gain": round(gain, 2), "held_s": round(WAY_RUN_ON_S)})
        return True

    @staticmethod
    def _heading_for(v, track_deg: float) -> float:
        """The heading (true) that makes ``track_deg`` over the ground in the wind the aircraft is in."""
        track = math.radians(track_deg)
        across = v.wind_e_kt * math.cos(track) - v.wind_n_kt * math.sin(track)  # the wind from its left, kt
        return math.degrees(track - math.asin(max(-0.5, min(0.5, across / max(v.tas_kt, 150.0))))) % 360.0

    def _shorter(self, t: float, here: set, seeds: list[int], base: list[dict]) -> bool:
        """The look for a shorter final (see the class), at a look whose first copy showed no trouble: whether an
        aircraft on the downwind was turned towards the final approach line."""
        world, flight = self.env.session.world, self.flight
        to_do, south, course = base[0].get("told_mode") or {}, self._south(), flight.geo["course"]
        for v in sorted(world.views(), key=lambda v: v.along):
            beside = v.lateral * south
            if (v.cs not in here or to_do.get(v.cs) != 1 or v.loc or v.phase != "vectoring"
                    or getattr(v, "cleared", None) is not None
                    or getattr(world.pilots.get(v.cs), "hold_fix", None) is not None
                    or not SHORT_ALONG_NM[0] <= v.along <= SHORT_ALONG_NM[1]
                    or not SHORT_BESIDE_NM[0] <= beside <= SHORT_BESIDE_NM[1]
                    or abs((v.hdg - course) % 360.0 - 180.0) > SHORT_DOWNWIND_DEG
                    or v.alt_ft - SHORT_LEVEL_FT > SHORT_FT_PER_NM * beside
                    or self.short_tried.get(v.cs, 0) >= SHORT_TRIES
                    or t < getattr(flight, "off_stack", {}).get(v.cs, -1e9)
                    or t < getattr(flight, "on_way", {}).get(v.cs, -1e9)
                    or t < getattr(flight, "closing", {}).get(v.cs, (0, -1e9))[1]):
                continue
            mode, hdg, level, spd = flight.done.get(v.cs)
            fly_at = int(round((SHORT_SPEED_KT - 150.0) / 10.0))
            base_s = max(30.0, (beside - SHORT_CLOSE_NM) / max(v.gs_kt, 150.0) * 3600.0 + 45.0)
            change = [(v.cs, 0, 1, base_s + 120.0),
                      (v.cs, 1, hdg_class(self._heading_for(v, course - 90.0 * south), flight.geo), base_s + 120.0),
                      (v.cs, 2, min(level, alt_class(SHORT_LEVEL_FT)) if level else alt_class(SHORT_LEVEL_FT),
                       base_s + 120.0),
                      (v.cs, 3, min(spd, fly_at) if spd else fly_at, base_s),
                      (v.cs, 8, hdg_class(course - SHORT_CLOSE_DEG * south, flight.geo), base_s + SHORT_CLOSE_S)]
            self.short_tried[v.cs] = self.short_tried.get(v.cs, 0) + 1
            self.stats["looks_for_a_shorter_final"] += 1
            short = {"t": round(t), "aircraft": v.cs, "abreast_nm": round(v.along, 1), "beside_nm": round(beside, 1),
                     "alt_ft": round(v.alt_ft), "cas_kt": round(v.cas_kt)}
            self.shorts.append(short)
            n = len(seeds)
            res = self._fly([(sd, None) for sd in seeds] + [(sd, change) for sd in seeds], SHORT_HORIZON_S)
            base, turned = res[:n], res[n:]
            if any("error" in r for r in base):
                self.stats["errors"] += 1
                short["outcome"] = "a copy failed"
                return False
            # as safe: with the same crews, no more trouble than with nothing changed, and none this aircraft is in
            safe = lambda r, b: "error" not in r and self._harm(r) <= self._harm(b) and not self._in_trouble(r, v.cs)  # noqa: E731
            if not all(safe(r, b) for r, b in zip(turned, base)):
                short["outcome"] = "not as safe"
                continue
            gain = (float(np.mean([self.score(r) for r in turned])) - float(np.mean([self.score(b) for b in base])))
            if gain < SHORT_MIN_GAIN:
                short["outcome"] = "no quicker"
                continue
            # With more sets of crews too (drawn from the look's own draws, as a way straight in's are), and, while
            # it still has height to lose, with its own crew one of the slowest down for the whole of the copy.
            more_seeds = [random.Random(seeds[0] + 7919 * (k + 1)).randrange(1 << 30) for k in range(SHORT_MORE_CREWS)]
            slow = [(seeds[0], change + [(v.cs, 7, 0, 0.0)])] if v.alt_ft > SHORT_SLOW_ABOVE_FT else []
            more = self._fly([(sd, change) for sd in more_seeds] + slow, SHORT_HORIZON_S)
            worst = max(self._harm(b) for b in base)
            if any("error" in r or self._in_trouble(r, v.cs) or self._harm(r) > worst for r in more):
                short["outcome"] = "not as safe with more crews"
                continue
            for c in change:
                flight.force(c[0], c[1], c[2], t + c[3])
            self.stats["finals_shortened"] += 1
            short["outcome"] = "made"
            self.changes.append({"t": round(t), "aircraft": v.cs, "kind": "shorter final", "answer": change[1][2],
                                 "abreast_nm": round(v.along, 1), "gain": round(gain, 2),
                                 "held_s": round(change[1][3])})
            return True
        return False

    def _joined(self, world) -> None:
        """shorter: where each aircraft turned for a shorter final was first seen on the final approach line (NM
        from the threshold), kept with its try for the record."""
        open_ = {s["aircraft"]: s for s in self.shorts if s.get("outcome") == "made" and "joined_nm" not in s}
        if not open_:
            return
        for v in world.views():
            if v.cs in open_ and v.loc:
                open_[v.cs]["joined_nm"] = round(v.along, 1)
                open_[v.cs]["joined_ft"], open_[v.cs]["joined_kt"] = round(v.alt_ft), round(v.cas_kt)

    def _trouble_of(self, copy: dict, cs: str, base: dict) -> dict:
        """For diagnosis: the trouble an aircraft is in in a copy, by kind, and how much more harm the copy shows
        than the one with nothing changed."""
        out = {"more_harm": self._harm(copy) - self._harm(base)}
        for kind in ("losses", "gaps"):
            n = sum(cs in pair for pair in copy[kind])
            if n:
                out[kind] = n
        for kind in ("go_arounds", "late", "left_area"):
            if cs in copy.get(kind, ()):
                out[kind] = True
        return out

    @staticmethod
    def _harm(copy: dict) -> float:
        """What the trouble in a copy costs, as score counts it."""
        return (5.0 * len(copy["losses"]) + 3.0 * (len(copy["go_arounds"]) + len(copy.get("late", ()))
                                                   + len(copy["gaps"]) + len(copy.get("left_area", ())))
                + CELL_WEIGHT * len(copy.get("cells", ())))

    @staticmethod
    def _in_trouble(copy: dict, cs: str) -> bool:
        return (any(cs in pair for pair in copy["losses"] + copy["gaps"]) or cs in copy["go_arounds"]
                or cs in copy.get("late", ()) or cs in copy.get("left_area", ()) or cs in copy.get("cells", ()))

    @staticmethod
    def _trouble(copy: dict) -> bool:
        return bool(copy["losses"] or copy["go_arounds"] or copy["gaps"] or copy.get("late") or copy.get("left_area")
                    or copy.get("cells"))

    def _quicker(self, t: float, here: set, seeds: list[int], base: list[dict]) -> None:
        """The look for time (see the class), at a look whose first copy showed no trouble: an aircraft far out
        that the pupil is slowing is tried left at its speed, and is if the copies come out as safe and quicker."""
        world, flight = self.env.session.world, self.flight
        told, cands = base[0].get("told_spd") or {}, []
        for v in sorted(world.views(), key=lambda v: -math.hypot(v.along, v.lateral)):
            to = told.get(v.cs, 0)
            if (v.cs not in here or not to or v.loc or v.phase in ("established", "go_around")
                    or getattr(world.pilots.get(v.cs), "hold_fix", None) is not None
                    or math.hypot(v.along, v.lateral) < QUICK_BEYOND_NM or v.cas_kt - (150 + 10 * to) < QUICK_ABOVE_KT
                    or (math.hypot(v.along, v.lateral) - getattr(v, "gs_kt", v.cas_kt) * QUICK_HOLD_S / 3600.0
                        < QUICK_END_NM)
                    or t - self.quick_last.get(v.cs, -1e9) < QUICK_EVERY_S
                    or flight.forced.get(v.cs, {}).get(3, (0, -1e9))[1] > t):
                continue
            before = flight.done.get(v.cs)[3]
            if before == 0 and v.alt_ft >= OWN_SPEED_ABOVE_FT:
                keep = 0  # never told a speed, and high: left at its own
            elif before > to:
                keep = before  # the speed it had been told until now
            else:
                keep = min(N_SPD - 1, int((v.cas_kt - 145.0) // 10))  # the ten knots it is flying, 250 kt at most
            if keep == 0 or keep > to:
                part = (v.cs, 3, keep, QUICK_HOLD_S)
                hurry = self.quicker == "hurry" and v.alt_ft >= QUICK_HURRY_ABOVE_FT
                cands.append([part, (v.cs, 5, 1, QUICK_HOLD_S)] if hurry else part)
        cands = cands[:QUICK_TRIES]
        if not cands:
            return
        self.stats["looks_for_time"] += 1
        n = len(seeds)
        res = self._fly([(s, None) for s in seeds] + [(s, c) for c in cands for s in seeds], QUICK_HORIZON_S)
        base, res = res[:n], res[n:]
        if any("error" in r for r in base):
            self.stats["errors"] += 1
            return
        if any(self._trouble(r) for r in base):
            return  # trouble further ahead than a look sees, with nothing changed: left to the looks to come
        base_score = float(np.mean([self.score(b) for b in base]))
        best, best_gain = None, None
        parts = lambda c: c if isinstance(c, list) else [c]  # noqa: E731  (its speed left, and perhaps an expedite)
        for k, c in enumerate(cands):
            self.quick_last[parts(c)[0][0]] = t
            mine = res[k * n:(k + 1) * n]
            if any("error" in r or self._trouble(r) for r in mine):
                continue
            gain = float(np.mean([self.score(r) for r in mine])) - base_score
            if gain >= QUICK_MIN_GAIN and (best_gain is None or gain > best_gain):
                best, best_gain = c, gain
        if best is None:
            return
        # (as the way in's: drawn from the look's own draws, so that a change turned down here leaves later looks
        # as they would have been)
        more_seeds = [random.Random(seeds[0] + 104729 * (k + 1)).randrange(1 << 30) for k in range(QUICK_MORE_CREWS)]
        if any("error" in r or self._trouble(r) for r in self._fly([(sd, best) for sd in more_seeds], QUICK_HORIZON_S)):
            self.stats["for_time_turned_down"] += 1
            return
        for c in parts(best):
            flight.force(c[0], c[1], c[2], t + c[3])
        first = parts(best)[0]
        self.stats["changes_for_time"] += 1
        self.changes.append({"t": round(t), "aircraft": first[0], "kind": "spd", "answer": first[2],
                             "gain": round(best_gain, 2), "held_s": round(first[3]), "for_time": True,
                             **({"expedite": True} if len(parts(best)) > 1 else {})})

    def _lowest_holders(self, here: set) -> list[str]:
        """The runway standing idle: the lowest holding aircraft of each stack, lowest first; none where more than
        ``idle_room`` of the pupil's aircraft are on a heading, cleared for the approach or going around (on their
        way in), or fewer than IDLE_HOLDING are holding."""
        world, done = self.env.session.world, self.flight.done
        lowest, on_way, holding = {}, 0, 0
        for v in world.views():
            if v.cs not in here:
                continue
            if done.get(v.cs)[0] in (1, 6) or v.phase in ("established", "go_around"):
                on_way += 1
                continue
            fix = getattr(world.pilots.get(v.cs), "hold_fix", None)
            if fix is not None:
                holding += 1
                if fix not in lowest or v.alt_ft < lowest[fix].alt_ft:
                    lowest[fix] = v
        if on_way > self.idle_room or holding < IDLE_HOLDING:
            return []
        return [v.cs for v in sorted(lowest.values(), key=lambda v: v.alt_ft)]

    def _urgent_look(self, t: float, here: set, seeds: list[int]) -> bool:
        """The look for an emergency (with urgent_weight, nothing forced): an aircraft that has declared and is
        still holding, or on its way to its stack, is tried taken off it, as the look for an idle runway takes one
        off; the copies are flown IDLE_HORIZON_S, each minute it still has to fly then counting urgent_weight, and
        it is taken off where they come out URGENT_LOOK_GAIN better than leaving things as they are: sooner on its
        way, and no loss of separation or go-around for it (a loss costs 5, a go-around 3). Once every
        URGENT_EVERY_S for each. With ``urgent_way``, one already on a heading is looked for a way straight in
        (_way_in). Whether one was taken off its stack or brought straight in."""
        world, done = self.env.session.world, self.flight.done
        if not hasattr(self, "urgent_last"):
            self.urgent_last = {}
        for v in sorted(world.views(), key=lambda v: v.cs):
            if not getattr(v, "emergency", False) or v.cs not in here or v.loc:
                continue
            if done.get(v.cs)[0] in (1, 6) or v.phase in ("established", "go_around"):
                # on a heading or cleared for the approach already. urgent_way: for one on a heading and not yet on
                # a way in, a way straight in is looked for as priority looks for one (slowed towards the line,
                # with room made by others waiting), and made where the copies have it as safe and sooner.
                if (getattr(self, "urgent_way", False) and done.get(v.cs)[0] == 1 and v.phase == "vectoring"
                        and not (v.cs in getattr(self.flight, "on_way", {}) and t < self.flight.on_way[v.cs])
                        and t - self.urgent_last.get(v.cs, -1e9) >= URGENT_EVERY_S):
                    self.urgent_last[v.cs] = t
                    slowed, self.way_slowed = getattr(self, "way_slowed", False), True
                    try:
                        if self._way_in(t, here, seeds, [{}], urgent=v.cs):
                            self.stats["urgent_ways"] += 1
                            return True
                    finally:
                        self.way_slowed = slowed
                continue
            if t - self.urgent_last.get(v.cs, -1e9) < URGENT_EVERY_S:
                continue
            self.urgent_last[v.cs] = t
            cand = (v.cs, 4, 1, float(IDLE_HOLD_S))
            res = self._fly([(s, None) for s in seeds] + [(s, cand) for s in seeds], IDLE_HORIZON_S)
            if any("error" in r for r in res):
                self.stats["errors"] += 1
                continue
            n = len(seeds)
            gain = round(float(np.mean([self.score(r) for r in res[n:]]) - np.mean([self.score(r) for r in res[:n]])), 2)
            self.stats["urgent_looks"] += 1
            if self.looks is not None:
                self.looks.append({"t": round(t), "urgent": True, "tried": [(cand, gain)],
                                   "made": cand if gain >= URGENT_LOOK_GAIN else None})
            if gain < URGENT_LOOK_GAIN:
                continue
            self.flight.force(cand[0], cand[1], cand[2], t + cand[3])
            self.stats["urgent_releases"] += 1
            self.changes.append({"t": round(t), "aircraft": v.cs, "kind": "emergency off its stack", "answer": 1,
                                 "gain": gain, "held_s": round(cand[3])})
            return True
        return False

    def _release(self, t: float, here: set, seeds: list[int]) -> bool:
        """The look for an idle runway (see the class): whether an aircraft was taken off its stack."""
        if t - self.last_release < IDLE_EVERY_S:
            return False
        cands = [(cs, 4, 1, float(IDLE_HOLD_S)) for cs in self._lowest_holders(here)]
        if not cands:
            return False
        self.stats["idle_looks"] += 1
        res = self._fly([(s, None) for s in seeds] + [(s, c) for c in cands for s in seeds], IDLE_HORIZON_S)
        if any("error" in r for r in res):
            self.stats["errors"] += 1
            return False
        n = len(seeds)
        base_score = float(np.mean([self.score(r) for r in res[:n]]))
        gains = [(c, round(float(np.mean([self.score(r) for r in res[(k + 1) * n:(k + 2) * n]])) - base_score, 2))
                 for k, c in enumerate(cands)]
        best, gain = max(gains, key=lambda g: g[1])  # (the lowest of them where they come out the same)
        if self.looks is not None:
            self.looks.append({"t": round(t), "idle": True, "tried": gains, "made": best if gain >= -IDLE_TOLERANCE else None})
        if gain < -IDLE_TOLERANCE:
            return False
        self.flight.force(best[0], best[1], best[2], t + best[3])
        self.last_release = t
        self.stats["idle_releases"] += 1
        self.changes.append({"t": round(t), "aircraft": best[0], "kind": "off its stack", "answer": 1,
                             "gain": gain, "held_s": round(best[3])})
        return True


BROKEN_OFF_NM = 2.5  # an approach broken off: past the threshold within this far of the final approach line
BROKEN_OFF_S = 300.0  # having been cleared for the approach within this long, and not gone around within it
BROKEN_OFF_WAIT_S = 60.0  # (a go-around within this long after is the tower's, counted as that)


class BrokenOff:
    """Approaches broken off by the controller. An aircraft cleared for the approach and then taken off it (the
    clearance cancelled, or climbed away before it is on the glide path) flies past the runway and comes round again
    like one that went around, but no go-around is counted: only the tower's and the crews' are. This counts them:
    an aircraft that has been cleared for the approach within BROKEN_OFF_S flies past the threshold, within
    BROKEN_OFF_NM of the final approach line, without landing and without a go-around of its own (within
    BROKEN_OFF_S before, or BROKEN_OFF_WAIT_S after). A controller who sees that an approach will not work does
    break it off, and early is better than a go-around from short final; but it is an approach that failed, and a
    controller that tries its instructions first can turn the go-arounds it sees coming into these."""

    def __init__(self):
        self.along: dict[str, float] = {}
        self.cleared_t: dict[str, float] = {}
        self.around_t: dict[str, float] = {}
        self.pending: dict[str, float] = {}
        self.seen, self.count = 0, 0

    def step(self, session) -> None:
        """Call after each step of the session."""
        t, events = session.t, session.log.events
        for e in events[self.seen:]:
            if e.get("kind") == "go_around":
                self.around_t[e.get("cs")] = t
        self.seen = len(events)
        for v in session.world.views():
            if v.cleared is not None:
                self.cleared_t[v.cs] = t
            before, self.along[v.cs] = self.along.get(v.cs), v.along
            if (before is not None and before > 0.0 >= v.along and abs(v.lateral) < BROKEN_OFF_NM
                    and t - self.cleared_t.get(v.cs, -1e9) < BROKEN_OFF_S):
                self.pending[v.cs] = t
        for cs, t0 in list(self.pending.items()):
            if self.around_t.get(cs, -1e9) > t0 - BROKEN_OFF_S:
                del self.pending[cs]  # it went around: counted as that
            elif t - t0 >= BROKEN_OFF_WAIT_S:
                del self.pending[cs]
                self.count += 1

    def total(self) -> int:
        """At the end of the session (one that flew past in its last minute is counted)."""
        return self.count + len(self.pending)


def take_over(env, model, share: float = 0.0, rng: random.Random | None = None, noise: float = 0.0,
              drill: float = 0.0, steady: float = 1.0, caution: float = 0.0, explore: float = 0.0,
              turn_in: str = "heading", no_climbs: bool = False) -> "Flight":
    """Put a pupil in charge of the session a training world has just started (approach.ai.lookahead's world, or
    shadow mode's): from here on every instruction of the session comes through the flight, and the world is stepped
    with no choices of its own (zeros)."""
    sess = env.session
    ctl = Flight(model, sess.controller, sess.log.meta.get("runway"), sess, share, rng or random.Random(0), noise,
                 drill, steady, caution, explore, turn_in, no_climbs)
    sess.controller = ctl

    def act(action, env=env, ctl=ctl):  # the training world's step, the planner's own instructions via the flight
        sn, vec = env.session, env.vector
        sn.views = sn.world.views()
        env._downwind = set()
        vec.set_action(action, env.slots, sn.views)
        for instr, own in vec.clearances(sn.t, sn.views):
            ctl.teacher_says(instr)
            vec.note_said(sn.t, instr, own)
        return 0.0

    env._act = act
    return ctl


def turned_round(d: dict, airport, old: str, new: str) -> dict:
    """A departure still to go when the runway in use changes from ``old`` to ``new`` (the other end of the same
    runway): its real climb-out turned round the middle of the runway, so that it takes off from the new end and
    climbs away in the new direction, its turns kept as they were, its heights unchanged. (Before 9 December 2026 the
    climb-out was left as it was, and after a change each departure climbed out head-on into the arrivals.)"""
    ax, ay = airport.xy(airport.runways[old].threshold)
    bx, by = airport.xy(airport.runways[new].threshold)
    mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
    return {**d, "track": [(p[0], 2.0 * mx - p[1], 2.0 * my - p[2], *p[3:]) for p in d.get("track") or []]}


def gaps_short(gaps: list) -> dict:
    """How far inside its spacing the closest pair landed (0 where none did), and how many landed a mile or more inside it. ``gaps``:
    each landing's gap to the one behind and the gap aimed for, which is its minimum and TARGET_BUFFER_NM. A pair a few
    hundredths short and one 3 NM short behind an A380 both count once in gaps_inside_minimum."""
    from approach.ai.env import TARGET_BUFFER_NM

    short = [t - TARGET_BUFFER_NM - g for g, t in gaps]
    return {"worst_gap_short_nm": round(max([0.0, *short]), 2), "gaps_short_by_1nm": sum(1 for d in short if d >= 1.0)}


def fly(model, sessions: list[dict], share: float = 0.0, seed: int = 0, planner: dict | None = None,
        noise: float = 0.0, log=print, drill: float = 0.0, steady: float = 1.0,
        caution: float = 0.0, explore: float = 0.0, trying: int = 0,
        trying_gaps: bool = True, trying_idle: bool = True, turn_in: str = "heading",
        trying_turn_ins: bool = True, part: tuple[int, int] | None = None,
        world: dict | None = None, trying_to_go: bool = True,
        trying_margin_nm: float = 0.0, trying_level_holds: bool = True, looks: list | None = None,
        trying_catch_ft: float = 0.0,
        trying_second: bool = False, trying_judge: tuple[float, float] | None = None,
        trying_sift: bool = False, trying_quicker: bool = False,
        trying_way_in: bool = False, trying_shorter: bool = False, trying_traffic_turns: bool = False,
        trying_look_soon: bool = False,
        trying_hold_weight: float = 0.0, trying_traffic_margin: tuple[float, float] | None = None, stall_guard_s: float = 0.0, avoid: bool = False, stack_steps: bool = False,
        trying_draws: int = TRY_DRAWS, trying_confirm: int = 0, trying_advice: list | None = None,
        level_margin_ft: float | None = None, trying_way_slowed: bool = False,
        stack_seen: bool | None = None, trying_final_levels: bool = True,
        no_climbs: bool = False, rate: list[dict] | None = None,
        emergency: list[dict] | None = None, trying_priority: bool = False,
        trying_urgent_weight: float = 0.0, trying_urgent_way: bool = False,
        closed: list[dict] | None = None, storms: int | list | None = None,
        crews_avoid: bool = False, change: dict | None = None,
        stack_order: bool = False, takeover: tuple[float, float] | None = None,
        change_unseen: bool = False, change_cutoff: bool = False, change_holds: bool = False, change_carry: bool = False,
        departures: bool = False,
        others: bool = False, departure_control: bool = False, departures_clear: bool = False,
        from_handover: bool = False) -> tuple[list[dict], dict]:
    """Fly sessions (``model`` None: the teacher alone, with ``noise`` disturbed as Flight describes) and return each
    one's scores, counted as the planner alone's are (approach.ai.lookahead.fly_session), and every step with the
    teacher's marks. ``part`` (from, to): only the sessions numbered from..to-1 of these, counted from 0, each with
    the crews in its copies that it has when they are all flown, so that a flight cut short can be carried on.
    ``planner``: the teacher's settings (approach.live.shadow.FIRST_TEACHER if not given: the planner the first
    network was taught from; a network taught from another flies with that one). ``world``: how the simulated
    crews fly: approach.sim.world.STANDARD_WORLD if not given (crews that come down and slow down as real ones do,
    the standard from 1 December 2026), OLD_WORLD for a flight as every flight before then was flown; the copies
    flown when trying are of the same world. ``looks`` (a list, with trying): every look is added to it, with what
    its copies showed and every change tried (_looks_of): what trying found out, kept whole to learn from.
    ``level_margin_ft``: the safety check's margin with its stack rules (approach.controllers.safety.SafetyCheck;
    None: the environment variable APPROACH_LEVEL_MARGIN_FT, off if that is not set). ``no_climbs``: no arrival is
    told to climb, by the pupil or by trying (Flight). ``rate``: spells of a lower landing rate flown in
    every session (approach.ai.env.SpeedEnv.reset: {"from_s", "to_s", "nm"[, "told_s"]}); a session's own
    ("rate" among its entries) comes first. ``emergency``: aircraft that declare an emergency in every session
    ({"at_s", "pick"}, as SpeedEnv.reset has them; a session's own first); each row then says how the first was
    handled: its minutes from the call to landing, the least it could have taken, and how many aircraft that
    were not yet on the final approach landed ahead of it. ``change``: a change of runway in every session flown
    ({"at_s"[, "told_s"]}; a session's own, "change" among its entries, comes first): the runway in use closes at
    at_s for good, told CHANGE_TOLD_S before; when its last approaches are done (change_due) the session is
    carried on on the other runway with every aircraft where it is (after_change), and the two parts are scored
    as one session (joined). Each row then says when the change was, how many aircraft were in the air at it,
    how many went around at the closed runway, and how long the airport went without a landing.

    ``change_cutoff`` (off): the change takes effect when the last aircraft chosen for the old runway has landed,
    as real controllers decide it (the user, 7 December: "at some point there has to be a cutoff, the last aircraft
    that lands; from then on everything else goes to the other end", decided while the aircraft are still being
    vectored, not on the final). CUTOFF_DECIDE_S before the change's time the cutoff is chosen (cutoff_of): of the
    aircraft not holding, the one reckoned to land last no later than CUTOFF_GRACE_S after it. The controllers are
    told the runway closes a minute after it is reckoned to land, and the runway closes when it has landed (or gone
    around, or CUTOFF_LATE_S after that). With none to choose, the change is at its time, as before.

    ``change_carry`` (off): the change is flown on with every aircraft as it was (carried_on, World.carry_on): each
    keeps its crew, the time it was handed over and what it had been told (an aircraft cleared for the old runway's
    approach excepted: that comes on its track at its level), the network's record of what each was told carries
    over (its headings turned to the new runway's frame), and the holders are adopted as with ``change_holds``.
    Off, every aircraft is handed over afresh at the change, as if new, with nothing it had been told: traced on the
    change hours (10 December), aircraft caught low near the airfield were then sent to the stacks as new arrivals
    and held at their low levels or climbed back up to them, and three of seven losses of separation were that."""
    from approach.ai.lookahead import N_MAX as ENV_N_MAX, LookAheadEnv
    from approach.ai.train import episode_row
    from approach.live.shadow import FIRST_TEACHER
    from approach.sim.world import STANDARD_WORLD

    env = LookAheadEnv(hours=[s["hour"] for s in sessions], planner=FIRST_TEACHER if planner is None else planner,
                       pilots="drifting_handover", go_arounds="no_descent", level_margin_ft=level_margin_ft,
                       stack_seen=stack_seen,
                       **(STANDARD_WORLD if world is None else world))
    rows, samples, rng = [], [], random.Random(seed)
    for n, s in enumerate(sessions):
        if part is not None and not part[0] <= n < part[1]:
            continue
        t0 = time.time()
        turn = s.get("change") or change
        shut = list(s.get("closed") or closed or [])
        if turn:  # the runway in use closes at the change, for good
            # (change_unseen: the network is not shown it as a closure. Shown one that never ends, a network taught
            # closures holds every aircraft back before the change and has thirteen to sort out after it where the
            # network kept, which is blind to closures, has nine and no loss of separation: practice session 35,
            # 7 December. Trying's copies still have the closed runway in them, and the planner its closure.)
            shut.append({"from_s": turn["at_s"], "to_s": turn["at_s"] + 1e6,
                         "told_s": turn.get("told_s", turn["at_s"] - CHANGE_TOLD_S),
                         **({"unseen": True} if change_unseen else {})})
        hour = {"hour": s["hour"], "offset_s": s["offset_s"], "teacher": True}
        env.reset(options={**hour, "pilot_seed": s["pilot_seed"],
                           **({"extra": s["extra"]} if "extra" in s else {}),
                           **({"rate": s.get("rate") or rate} if s.get("rate") or rate else {}),
                           **({"emergency": s.get("emergency") or emergency} if s.get("emergency") or emergency else {}),
                           **({"closed": shut} if shut else {}),
                           **({"storms": s.get("storms") or storms} if s.get("storms") or storms else {}),
                           **({"crews_avoid": True} if crews_avoid else {}),
                           **({"departures": True} if departures else {}),
                           **({"departure_control": True} if departure_control else {}),
                           **({"departures_clear": True} if departures_clear else {}),
                           **({"others": True} if others else {}),
                           **({"from_handover": True} if from_handover else {})})

        def aboard(k: int = 0):
            ctl = take_over(env, model, share, rng, noise, drill, steady, caution, explore, turn_in, no_climbs)
            ctl.stall_s, ctl.avoid, ctl.step_stacks = stall_guard_s, avoid, stack_steps
            # (APPROACH_TRY_RESEED, a control: trying's draws of crews for its copies taken from another seed, all
            # else the same, to see how far a flight moves on that alone)
            reseed = int(os.environ.get("APPROACH_TRY_RESEED", "0") or 0)
            tries = (Trying(env, ctl, workers=trying, draws=trying_draws, seed=seed * 31 + n + 7919 * k + 104729 * reseed,
                            gaps=trying_gaps,
                            idle=trying_idle,
                            turn_ins=trying_turn_ins, to_go=trying_to_go, margin_nm=trying_margin_nm,
                            catch_ft=trying_catch_ft,
                            level_holds=trying_level_holds, second=trying_second, record=looks is not None,
                            judge=trying_judge if getattr(model, "judges", False) else None, sift=trying_sift,
                            quicker=trying_quicker, way_in=trying_way_in, shorter=trying_shorter,
                            traffic_turns=trying_traffic_turns, hold_weight=trying_hold_weight,
                            look_soon=trying_look_soon, confirm=trying_confirm, advice=trying_advice,
                            traffic_margin=trying_traffic_margin,
                            way_slowed=trying_way_slowed, final_levels=trying_final_levels,
                            priority=trying_priority, urgent_weight=trying_urgent_weight,
                            urgent_way=trying_urgent_way)
                     if trying and model is not None else None)
            return ctl, tries

        ctl, tries = aboard()
        done, broken, first = False, BrokenOff(), None
        cut = None  # change_cutoff: the cutoff chosen ({"cs", "est_s", "closed_s"}) and when the runway closed
        # (takeover: the minute, drawn for the session whatever else is flown)
        taken_at = takeover_minute(seed, s["id"], takeover) if takeover else None
        # margin_change_min (off unless APPROACH_MARGIN_CHANGE_MIN is set): the level margin paused around a change of
        # runway (margin_paused); each session's own margin is kept while it is
        margin_change_min = float(os.environ.get("APPROACH_MARGIN_CHANGE_MIN", "0") or 0)
        margin_base = {}
        # change_try_margin (off unless APPROACH_CHANGE_TRY_MARGIN is set, in miles): trying's margin (margin_nm) in
        # the copies from the cutoff until APPROACH_CHANGE_TRY_MIN minutes (CHANGE_TRY_MIN) after a change of runway
        # (change_try_on); outside it, trying's own
        change_try_nm = float(os.environ.get("APPROACH_CHANGE_TRY_MARGIN", "0") or 0)
        change_try_min = float(os.environ.get("APPROACH_CHANGE_TRY_MIN", "") or CHANGE_TRY_MIN)
        while not done:
            safety = getattr(env.session, "safety", None) if margin_change_min and turn else None
            if safety is not None:
                margin_base.setdefault(id(safety), safety.level_margin_ft)
                off = margin_paused(first is not None, float(env.session.t), turn["at_s"], margin_change_min)
                safety.level_margin_ft = 0.0 if off else margin_base[id(safety)]
            if tries is not None and change_try_nm and turn:
                if not hasattr(tries, "own_margin_nm"):
                    tries.own_margin_nm = tries.margin_nm
                on = change_try_on(first is not None, float(env.session.t), turn["at_s"], change_try_min)
                tries.margin_nm = change_try_nm if on else tries.own_margin_nm
            if tries is not None:
                tries.look()
            _, _, done, _, info = env.step(np.zeros(3 * ENV_N_MAX, dtype=np.int64))
            broken.step(env.session)
            if (takeover and model is not None and first is None and not done
                    and change_due(env, {"at_s": 60.0 * taken_at})):
                # takeover: the pupil has flown alone to a drawn minute. The teacher takes the traffic as it stands,
                # every aircraft handed over again where it is (once nobody is on the localiser or going around, or
                # four minutes on), and the session is carried on by the teacher alone: its part is what is kept to
                # learn from, the way on from wherever the pupil had got to, which the teacher's own hours never
                # show. A closure or a landing rate still to come goes on; an emergency declared before does not
                # (the aircraft are handed over afresh).
                landed = [e["t"] for e in env.session.log.events if e.get("kind") == "landed"]
                first = {"info": env.results(), "ctl": ctl, "tries": tries, "runway": ctl.geo["runway"],
                         "at_s": float(env.session.t), "carried": len(env.session.world.pilots),
                         "last_landing_s": max(landed, default=None), "takeover": True}
                at = env.session.t
                cells = [{**c, "x": c["x"] + c.get("vx", 0.0) * at / 3600.0, "y": c["y"] + c.get("vy", 0.0) * at / 3600.0}
                         for c in getattr(env, "storms", None) or []]
                on = lambda spells: [{**x, **{k: x[k] - at for k in ("from_s", "to_s", "told_s") if k in x}}  # noqa: E731
                                     for x in spells or [] if x["to_s"] > at]
                env.reset(options={**hour, "pilot_seed": s["pilot_seed"] + 1,
                                   "scenario": after_change(env, ctl.geo["runway"]),
                                   **({"closed": on(env.closed)} if on(getattr(env, "closed", None)) else {}),
                                   **({"rate": on(env.rate)} if on(getattr(env, "rate", None)) else {}),
                                   **({"storms": cells} if cells else {}),
                                   **({"crews_avoid": True} if crews_avoid else {})})
                getattr(env.controller, "rules", env.controller).adopting_until = ADOPT_S
                ctl, tries = take_over(env, None, 1.0, rng, 0.0, 0.0, steady, caution, explore, turn_in, no_climbs), None
            if (turn and change_cutoff and first is None and not done and cut is None
                    and env.session.t >= turn["at_s"] - CUTOFF_DECIDE_S):
                cut = cutoff_of(env.session.world, float(env.session.t), turn["at_s"]) or {"cs": None}
                for c in getattr(env, "closed", None) or []:
                    if c["to_s"] - c["from_s"] > 1e5 and abs(c["from_s"] - turn["at_s"]) < 1.0:  # (the change's)
                        c["decided_s"] = float(env.session.t)
                        if cut["cs"] is not None:
                            c["after"], c["from_s"] = cut["cs"], max(cut["est_s"] + 60.0, float(env.session.t))
                cut["closed_s"] = None
            if cut is not None:  # (change_cutoff: the change is due once the runway has closed behind the cutoff)
                if cut["closed_s"] is None and env.session.world.runway_closed():
                    cut["closed_s"] = float(env.session.t)
                due = cut["closed_s"] is not None and change_due(env, {"at_s": cut["closed_s"]})
            else:
                due = bool(turn) and change_due(env, turn)
            if turn and first is None and not done and due:
                # The change of runway: the session is carried on on the other runway, with every aircraft where
                # it is and a controller that starts afresh.
                landed = [e["t"] for e in env.session.log.events if e.get("kind") == "landed"]
                other = next(r for r in ("26L", "08R") if r != ctl.geo["runway"])
                first = {"info": env.results(), "ctl": ctl, "tries": tries, "runway": ctl.geo["runway"],
                         "at_s": float(env.session.t), "carried": len(env.session.world.pilots),
                         "last_landing_s": max(landed, default=None),
                         "in_loss": scoring.pairs_in_loss(env.session.log, env.session.airport, ctl.geo["runway"]),
                         "conflicts": {k: set(getattr(env, k, None) or set())
                                       for k in ("in_conflict", "dep_conflict", "other_conflict")}}
                at = env.session.t  # (storm cells go on from where they have drifted to)
                # (change_holds: the aircraft holding keep holding where they are, and the planner adopts them so)
                kept = ({p.cs: {"fix": p.hold_fix, "state": p.hold_state, "since_s": at - p.hold_t}
                         for p in env.session.world.pilots.values() if p.hold_fix} if change_holds or change_carry
                        else {})
                carry = ({p.cs: carried_on(p, at) for p in env.session.world.pilots.values()} if change_carry else {})
                cells = [{**c, "x": c["x"] + c.get("vx", 0.0) * at / 3600.0, "y": c["y"] + c.get("vy", 0.0) * at / 3600.0}
                         for c in getattr(env, "storms", None) or []]
                env.reset(options={**hour, "pilot_seed": s["pilot_seed"] + 1, "scenario": after_change(env, other),
                                   **({"storms": cells} if cells else {}),
                                   **({"crews_avoid": True} if crews_avoid else {}),
                                   # (departures: those still to go, from the other runway's end, on their own times)
                                   **({"departures_list": [turned_round({**d, "ready_s": d["ready_s"] - at}, env.airport,
                                                                        ctl.geo["runway"], other)
                                                           for d in env.session.world.departures if d["gone_s"] is None]}
                                      if departures else {}),
                                   **({"departure_control": True} if departure_control else {}),
                                   **({"departures_clear": True} if departures_clear else {}),
                                   # (the other traffic: the rest of its tracks, on the new clock)
                                   **({"others_list": [{"cs": o["cs"], "track": [(p[0] - at, *p[1:]) for p in o["track"]]}
                                                       for o in env.session.world.others]}
                                      if others else {}),
                                   **({"from_handover": True} if from_handover else {}),
                                   **({"holds": kept, "adopt_s": ADOPT_S} if change_holds or change_carry else {}),
                                   **({"carry": carry} if change_carry else {})})
                # (a loss of separation going on at the change is the same loss in the second part: not counted again,
                # neither as the environment counts them as it goes nor as the session is scored)
                env.session.log.meta["in_loss_from"] = first["in_loss"]
                for k, pairs in first["conflicts"].items():
                    if hasattr(env, k):
                        setattr(env, k, set(pairs))
                # (its planner takes the aircraft already in the stacks in the order of their heights)
                getattr(env.controller, "rules", env.controller).adopting_until = ADOPT_S
                ctl, tries = aboard(1)
                if change_carry:  # (what the network had told each aircraft carries over, in the new runway's frame)
                    for cs, told in first["ctl"].done.of.items():
                        if (carry.get(cs) or {}).get("told") is not None:
                            ctl.done.of[cs] = told_on(told, first["ctl"].geo, ctl.geo)
        turned = None
        if first is not None:  # the two parts as one session
            then = [e["t"] for e in env.session.log.events if e.get("kind") == "landed"]
            quiet = (None if first["last_landing_s"] is None or not then
                     else round((first["at_s"] - first["last_landing_s"] + min(then)) / 60.0, 1))
            if not first.get("takeover"):
                turned = {"runway": f"{first['runway']} then {ctl.geo['runway']}",
                          "at_min": round(turn["at_s"] / 60.0, 1),
                          "carried_on_min": round(first["at_s"] / 60.0, 1), "carried": first["carried"],
                          "closed_go_arounds": first["info"]["counts"].get("closed_go_arounds", 0), "quiet_min": quiet,
                          **({"cutoff": cut.get("cs") or "", "closed_min": "" if cut.get("closed_s") is None
                              else round(cut["closed_s"] / 60.0, 1)} if cut is not None else {})}
            info = joined(first["info"], info, first["carried"])
            a = first["ctl"]
            ctl.owner = {**a.owner, **ctl.owner}
            ctl.spoken, ctl.blocked = ctl.spoken + a.spoken, ctl.blocked + a.blocked
            ctl.disturbed, ctl.pupil_disturbed = ctl.disturbed + a.disturbed, ctl.pupil_disturbed + a.pupil_disturbed
            ctl.drilled = list(a.drilled) + list(ctl.drilled)
            if tries is not None and first["tries"] is not None:
                for k, v in first["tries"].stats.items():
                    tries.stats[k] = tries.stats.get(k, 0) + v
            for k in a.samples:
                k["sid"] = np.int64(n)
            if looks is not None and first["tries"] is not None:
                looks += _looks_of(first["tries"].record, a, n, len(samples))
            if not first.get("takeover"):  # (takeover: only the teacher's part is kept to learn from)
                samples += a.samples
        row = episode_row(info)
        urgent = (info.get("emergencies") or [None])[0]
        flow = info.get("scores") or {}  # (flow control: arrivals held back before their handover, and their minutes)
        rows.append({"session": s["id"], "runway": turned["runway"] if turned else ctl.geo["runway"],
                     **{k: row[k] for k in ("arrivals", "landed", "separation_losses", "go_arounds",
                                            "gaps_inside_minimum", "minutes_per_arrival_all")},
                     **gaps_short(info.get("gaps") or []),
                     "approaches_broken_off": broken.total(),
                     **({"held_upstream": flow.get("held_upstream", 0), "still_held_at_end": flow.get("still_held_at_end", 0),
                         "upstream_minutes": flow.get("upstream_minutes", 0.0)}
                        if (os.environ.get("APPROACH_FLOW_CAP") or "0") != "0"
                        or os.environ.get("APPROACH_CLOSURE_HOLD", "") != "" else {}),
                     **({"stack_steps": len(ctl.steps) + (len(first["ctl"].steps) if first else 0)}
                        if stack_steps else {}),
                     **({"levels_raised": ctl.floored} if ctl.real_floors else {}),
                     **({"guided": ctl.guided} if ctl.guide else {}),
                     **({"stepped_in": ctl.stepped_in} if ctl.guide_steps_in_s else {}),
                     **({"slowed_on_final": ctl.slowed} if ctl.final_room_nm is not None else {}),
                     **({"stalls_taken_in": len(ctl.stalls) + (len(first["ctl"].stalls) if first else 0)}
                        if stall_guard_s else {}),
                     **({"avoiding_actions": len(ctl.avoided) + (len(first["ctl"].avoided) if first else 0)}
                        if avoid else {}),
                     **({"runway_change_min": turned["at_min"] if turned else "",
                         "carried_on_min": turned["carried_on_min"] if turned else "",
                         "in_the_air_at_the_change": turned["carried"] if turned else "",
                         "went_around_at_the_closed_runway": turned["closed_go_arounds"] if turned else "",
                         "minutes_with_no_landing": ("" if not turned or turned["quiet_min"] is None
                                                     else turned["quiet_min"]),
                         **({"cutoff": turned.get("cutoff", "") if turned else "",
                             "old_runway_closed_at_min": turned.get("closed_min", "") if turned else ""}
                            if change_cutoff else {})}
                        if change or any(x.get("change") for x in sessions) else {}),
                     **({"runway_closed_min": round(sum(c["to_s"] - c["from_s"] for c in env.closed) / 60.0, 1),
                         "closed_go_arounds": info["counts"].get("closed_go_arounds", 0)}
                        if closed or any(x.get("closed") for x in sessions) else {}),
                     **({"storm_cells": len(env.storms), "storm_entries": info["counts"].get("storm_entries", 0),
                         **({"weather_deviations": info["counts"].get("weather_deviations", 0)} if crews_avoid else {})}
                        if storms or any(x.get("storms") for x in sessions) else {}),
                     **({"emergency": urgent["cs"], "emergency_nm_out": urgent["nm_out"],
                         "emergency_minutes": "" if urgent["minutes"] is None else urgent["minutes"],
                         "emergency_least_min": urgent["least_min"], "emergency_overtaken": urgent["overtaken"],
                         "emergency_passed_by": urgent["passed_by"], "emergency_holding": int(urgent["holding"])}
                        if urgent else
                        dict.fromkeys(("emergency", "emergency_nm_out", "emergency_minutes", "emergency_least_min",
                                       "emergency_overtaken", "emergency_passed_by", "emergency_holding"), "")
                        if emergency or any(x.get("emergency") for x in sessions) else {}),
                     # stack_order: how many aircraft left a stack, and how many of them while one that was in the
                     # same stack before them was still in it (SpeedEnv.stack_order; an emergency's leaving is in turn)
                     # takeover: the minute the teacher took the traffic over, and how many aircraft were in the air
                     **({"taken_over_min": round(first["at_s"] / 60.0, 1) if first and first.get("takeover") else "",
                         "in_the_air_at_the_takeover": first["carried"] if first and first.get("takeover") else ""}
                        if takeover else {}),
                     **({"stack_exits": (info.get("stacks") or {}).get("exits", ""),
                         "stack_exits_out_of_turn": (info.get("stacks") or {}).get("out_of_turn", ""),
                         "stack_exits_from_above": (info.get("stacks") or {}).get("from_above", ""),
                         # (counted as the real holds are found: env.HELD_TURN_DEG of turn at the fix)
                         "held_stack_exits": (info.get("stacks") or {}).get("held_exits", ""),
                         "held_stack_exits_out_of_turn": (info.get("stacks") or {}).get("held_out_of_turn", ""),
                         "held_stack_exits_from_above": (info.get("stacks") or {}).get("held_from_above", "")}
                        if stack_order else {}),
                     # (with the safety check's stack-order rule on: how many instructions it kept back; after a
                     # change of runway, those of the second part)
                     **({"kept_back_for_stack_order": getattr(env.session.safety, "order_blocks", 0)}
                        if stack_order and getattr(env.session.safety, "stack_order", "") else {}),
                     # (with free levels: how often the pupil was given one after a refused hold or direct)
                     **({"free_levels_given": getattr(ctl, "freed", 0)}
                        if getattr(env.session.safety, "free_levels", False) else {}),
                     # departures (stage 3): how they went (SpeedEnv.departures_done) and losses of separation
                     # between an arrival and a departure on its climb-out
                     **({**(info.get("departures") or {}),
                         "losses_with_departures": info["counts"].get("losses_with_departures", 0)}
                        if departures else {}),
                     # the other traffic (stage 3): losses of separation between an arrival and one of them
                     **({"losses_with_others": info["counts"].get("losses_with_others", 0)} if others else {}),
                     # (and the close calls with them, in the bands of those between arrivals)
                     **({scoring.close_traffic_key(b): info["counts"].get(scoring.close_traffic_key(b), 0)
                          for b in scoring.TRAFFIC_BANDS}
                        if departures or others else {}),
                     # close calls between arrivals (approach.scoring.close_pairs; every loss of separation is one)
                     "close_calls": row.get("close_calls", ""),
                     **{k: row[k] for k in row if k.startswith("close_calls_")},
                     "pupil_aircraft": sum(1 for o in ctl.owner.values() if o == "pupil"),
                     "pupil_instructions": ctl.spoken, "pupil_blocked": ctl.blocked, "disturbed": ctl.disturbed,
                     "pupil_disturbed": ctl.pupil_disturbed, "drills": len(ctl.drilled),
                     **({"looks": tries.stats["looks"], "looks_with_trouble": tries.stats["looks_with_trouble"],
                         "changes_tried_and_made": tries.stats["changes"], "copies": tries.stats["copies"],
                         **({"second_changes": tries.stats["second_changes"]} if tries.second else {}),
                         **({"taken_off_stacks": tries.stats["idle_releases"]} if tries.idle else {}),
                         **({"looks_skipped": tries.stats["looks_skipped"], "looks_soon": tries.stats["looks_soon"]}
                            if tries.judge else {}),
                         **({"sifted_out": tries.stats["sifted_out"]} if tries.sift else {}),
                         **({"looks_for_time": tries.stats["looks_for_time"],
                             "changes_for_time": tries.stats["changes_for_time"],
                             "for_time_turned_down": tries.stats["for_time_turned_down"]} if tries.quicker else {}),
                         **({"looks_for_a_way_in": tries.stats["looks_for_a_way_in"],
                             "ways_in_made": tries.stats["ways_in_made"], "run_ons": tries.stats["run_ons"]}
                            if tries.way_in else {}),
                         **({"looks_for_a_shorter_final": tries.stats["looks_for_a_shorter_final"],
                             "finals_shortened": tries.stats["finals_shortened"]} if tries.shorter else {})}
                        if tries is not None else {})})
        for k in ctl.samples:
            k["sid"] = np.int64(n)
        if looks is not None and tries is not None:
            looks += _looks_of(tries.record, ctl, n, len(samples))
        if not takeover or (first is not None and first.get("takeover")):  # (takeover: the teacher's part only)
            samples += ctl.samples
        log(rows[-1], f"{time.time() - t0:.0f} s")
        if tries is not None:
            log("changes made after trying:", tries.changes)
            if tries.way_in:
                log("ways straight in tried:", tries.ways)
            if tries.shorter:
                log("shorter finals tried:", tries.shorts)
    return rows, ({k: np.stack([s[k] for s in samples]) for k in samples[0]} if samples else {})


CUTOFF_DECIDE_S = 300.0  # change_cutoff: the last aircraft for the old runway is chosen this long before the change's time


CHANGE_TRY_MIN = 20.0  # change_try_on: the minutes after a change of runway that trying looks with the change margin


def change_try_on(changed: bool, t: float, change_at_s: float, after_min: float = CHANGE_TRY_MIN) -> bool:
    """change_try_margin (APPROACH_CHANGE_TRY_MARGIN, off unless set): whether trying looks with the change margin at
    session time ``t``: from when the cutoff is chosen until ``after_min`` minutes of the session carried on on the
    other runway (``changed``). Traced on 18 December 2026, every loss of separation in the change hours but a
    marginal one fell in the first 17 minutes after the change, among two or three arrivals bunched within three miles
    and a thousand feet of each other and re-sequenced at once; a copy's crews are not the real ones, and a change
    that clears a loss there by a little has not cleared it."""
    return margin_paused(changed, t, change_at_s, after_min)


def margin_paused(changed: bool, t: float, change_at_s: float, after_min: float) -> bool:
    """margin_change_min (APPROACH_MARGIN_CHANGE_MIN, off unless set): whether the safety check's level margin is
    paused at session time ``t``: from when the cutoff is chosen (CUTOFF_DECIDE_S before the change's time) until
    the change, and then for ``after_min`` minutes of the session carried on on the other runway (``changed``).
    Over 32 change hours (18 December 2026) the margin and the departure band had 8 losses of separation against
    the standard's 3, though over 312 hours without a change they had 11 against 21."""
    if after_min <= 0.0:
        return False
    if changed:
        return t < 60.0 * after_min
    return t >= change_at_s - CUTOFF_DECIDE_S
CUTOFF_GRACE_S = 60.0  # and is the one reckoned to land last no later than this after it
CUTOFF_FINAL_NM = 11.0  # (cutoff_of: the final an aircraft not yet on it is reckoned to join, as the cues have it)


def cutoff_of(world, t: float, at_s: float) -> dict | None:
    """change_cutoff: the last aircraft to land on the old runway, as a controller chooses it while the aircraft are
    still being vectored: of those not holding (and not going around), the one reckoned to land last no later than
    CUTOFF_GRACE_S after at_s; reckoned as the cues reckon a landing (18 s a mile to the final approach, 23 on it):
    along the final if on it, else straight to it CUTOFF_FINAL_NM out from beyond that, or by way of the end of the
    downwind. {"cs", "est_s"}; None where there is none."""
    best = None
    for v in world.views():
        p = world.pilots.get(v.cs)
        if p is None or v.phase in ("holding", "go_around") or getattr(p, "hold_fix", None):
            continue
        if v.loc:
            est = t + 23.0 * max(v.along, 0.0)
        elif v.along > CUTOFF_FINAL_NM:
            est = t + 18.0 * math.hypot(v.along - CUTOFF_FINAL_NM, v.lateral) + 23.0 * CUTOFF_FINAL_NM
        else:
            est = t + 18.0 * (CUTOFF_FINAL_NM - v.along + abs(v.lateral)) + 23.0 * CUTOFF_FINAL_NM
        if est <= at_s + CUTOFF_GRACE_S and (best is None or est > best["est_s"]):
            best = {"cs": v.cs, "est_s": est}
    return best


CHANGE_TOLD_S = 600.0  # a change of runway is told to the controllers this long before, unless a session says
ADOPT_S = 900.0  # a session carried on: for this long the planner queues aircraft joining a stack by their heights
CHANGE_SETTLE_S = 240.0  # after the change the old runway's last approaches have this long to finish (landed, or
# gone around and back under control) before the session is carried on on the other runway regardless


def change_due(env, turn: dict) -> bool:
    """Whether a session with a change of runway is to be carried on on the other runway now: the change's time
    has come, and no aircraft is still on the old runway's localiser or going around from it (or CHANGE_SETTLE_S
    have passed)."""
    t = env.session.t
    if t < turn["at_s"]:
        return False
    return t >= turn["at_s"] + CHANGE_SETTLE_S or not any(
        p.loc or p.phase == "go_around" for p in env.session.world.pilots.values())


def takeover_minute(seed: int, session: int, between: tuple[float, float]) -> float:
    """The minute the teacher takes the traffic over from a pupil flying alone (teach --takeover): drawn between the
    two for each session by the seed, whatever else is flown."""
    return random.Random(seed * 2971 + 7 * session + 3).uniform(*between)


def after_change(env, runway: str):
    """The scenario that carries a session on on another runway: every aircraft in the air handed over again at
    once where it is, on the track, at the level and at the speed it has (nothing it had been told carries over:
    the controllers start with it afresh, as on any handover), and the arrivals not yet handed over at their
    times from now."""
    from approach.scenarios import Arrival, Scenario

    s = env.session
    ap = s.airport
    out = []
    for v in s.world.views():
        at = ap.grid.to_latlon(v.x, v.y)
        fix = min(FIXES, key=lambda f: math.hypot(*(a - b for a, b in zip(ap.xy(ap.holds[f].position), (v.x, v.y)))))
        out.append(Arrival(callsign=v.cs, actype=v.actype, fix=fix, release_s=0.0,
                           level_ft=int(round(v.alt_ft / 100.0) * 100), speed_kt=0, lat=at.lat, lon=at.lon,
                           track=v.trk, gs_kt=v.gs_kt, vrate_fpm=v.vs_fpm))
    out += [dataclasses.replace(a, release_s=round(a.release_s - s.t, 1)) for a in s.pending[s.released:]]
    # (flow control: those held back before their handover are still to be handed over, at once; the first part
    # counted their minutes to the change, so the second counts them from it)
    out += [dataclasses.replace(a, release_s=0.0) for a in getattr(s, "waiting", [])]
    out += [dataclasses.replace(a, release_s=0.0) for a in getattr(s, "closure_waiting", [])]
    return Scenario(name=f"{s.scenario.name}_then_{runway}", title=f"{s.scenario.title}, then runway {runway}",
                    runway=runway, arrivals=out, duration_s=max(s.scenario.duration_s - s.t, 0.0) + 1800.0,
                    weather=s.scenario.weather,
                    notes=f"Carried on from {s.scenario.name} at {s.t / 60.0:.0f} min after a change of runway.")


def carried_on(p, at: float) -> dict:
    """change_carry: what an aircraft in the air at a change of runway (at ``at`` s) takes on with it (World.carry_on):
    its crew's rates, the time it was handed over and the stack it last left, on the new clock; and, unless it was
    cleared for the old runway's approach (or is on its localiser or glide path), what it had been told: its level
    and speed, and its heading or the fix it was going to or holding at (with where it was in the hold). An aircraft
    going around keeps the level and heading of its missed approach."""
    from approach.sim.world import World

    out = {"crew": {k: getattr(p, k) for k in World.CREW_FIELDS}, "released_t": p.released_t - at,
           "left_fix": p.left_fix, "left_t": p.left_t - at}
    if p.cleared is not None or p.loc or p.gs or p.phase == "established":
        return out
    told = {"altitude": float(p.target_alt), "speed": float(p.target_spd), "expedite": bool(p.expedite)}
    if p.hold_fix:
        told.update(hold=p.hold_fix, hold_state=p.hold_state, hold_t=p.hold_t - at)
    elif p.direct_fix:
        told["direct"] = p.direct_fix
    else:
        told["heading"] = float(p.target_hdg)
    return {**out, "told": told}


def told_on(told: list[int], old: dict, new: dict) -> list[int]:
    """change_carry: the network's record of what an aircraft was told ([mode, heading, level, speed], Standing), in
    the frame of the runway it is now landing on: a heading's class is counted round from the runway's course, so
    it is turned to the same heading counted from the new one's; an approach clearance (the old runway's) is
    dropped."""
    m, h, lvl, spd = told
    return [0 if m == MODES.index("ils") else m, hdg_class(hdg_value(h, old), new) if h else 0, lvl, spd]


def joined(before: dict, after: dict, carried: int) -> dict:
    """The results of a session flown in two parts (a change of runway) as one session's: counts and landing gaps
    added up; the arrivals those of both parts, the ``carried`` aircraft that were in the air at the change
    counted once; minutes per arrival over them all (an aircraft's minutes in the first part and in the second
    both count). The other scores are the second part's."""
    a, b = before["scores"], after["scores"]
    n_a, n_b = int(a.get("arrivals") or 0), int(b.get("arrivals") or 0)
    # (flow control: minutes per arrival is over those handed over and those still held back at the end of a part;
    # those held back at the change are handed over in the second part, and counted once)
    all_a, all_b = int(a.get("minutes_all_n") or n_a), int(b.get("minutes_all_n") or n_b)
    n = max(all_a + all_b - carried - int(a.get("still_held_at_end") or 0), 1)
    minutes = float(a.get("minutes_per_arrival_all") or 0.0) * all_a + float(b.get("minutes_per_arrival_all") or 0.0) * all_b
    counts = dict(after["counts"])
    for k, v in before["counts"].items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            counts[k] = counts.get(k, 0) + v
    stacks = None
    if before.get("stacks") and after.get("stacks"):
        stacks = {k: before["stacks"].get(k, 0) + after["stacks"].get(k, 0)
                  for k in ("exits", "out_of_turn", "from_above", "held_exits", "held_out_of_turn", "held_from_above")}
        stacks["who"] = list(before["stacks"]["who"]) + list(after["stacks"]["who"])
    return {**after, "counts": counts, "gaps": list(before.get("gaps", [])) + list(after.get("gaps", [])),
            "stacks": stacks,
            "scores": {**b, "arrivals": n_a + n_b - carried, "minutes_per_arrival_all": round(minutes / n, 1),
                       **{k: int(a.get(k) or 0) + int(b.get(k) or 0)
                          for k in set(a) | set(b) if k == "close_calls" or k.startswith("close_calls_")},
                       **({"held_upstream": int(a.get("held_upstream") or 0) + int(b.get("held_upstream") or 0),
                           "upstream_minutes": round(float(a.get("upstream_minutes") or 0)
                                                     + float(b.get("upstream_minutes") or 0), 1)}
                          if a.get("held_upstream") or b.get("held_upstream") else {})},
            **({"emergencies": before["emergencies"]} if before.get("emergencies") else {})}


def _looks_of(record: list[dict], ctl: "Flight", session: int, offset: int) -> list[dict]:
    """A session's looks, each tied to the step it was made before (``step``: its place among the flight's steps as
    they are saved) and its aircraft named by their rows in that step (-1: not in it): what each copy showed
    (``ahead``), every change tried as [row, kind of answer, answer, seconds held or None, gain], and the one made."""
    times = [float(k["t"]) for k in ctl.samples]
    out = []
    for rec in record:
        j = next((i for i, x in enumerate(times) if x >= rec["t"]), None)
        if j is None:
            continue
        row = {cs: i for i, cs in enumerate(ctl.orders[j])}
        r = lambda cs: row.get(cs, -1)  # noqa: E731
        ahead = [{**a, "losses": [[r(x), r(y)] for x, y in a["losses"]], "go_arounds": [r(x) for x in a["go_arounds"]],
                  "gaps": [[r(x), r(y)] for x, y in a["gaps"]], "late": [r(x) for x in a["late"]]}
                 for a in rec["ahead"]]
        change = lambda c: [r(c[0]), int(c[1]), int(c[2]), (float(c[3]) if len(c) > 3 else None)]  # noqa: E731
        out.append({"session": session, "step": offset + j, "t": rec["t"], "ahead": ahead,
                    "tried": [change(c) + [g] for c, g in rec.get("tried", [])],
                    "made": change(rec["made"]) if rec.get("made") is not None else None})
    return out


def totals(rows: list[dict]) -> dict:
    a = sum(int(r["arrivals"] or 0) for r in rows)  # (a session with no arrivals has no minutes per arrival)
    out = {k: sum(int(r[k] or 0) for r in rows) for k in ("arrivals", "landed", "separation_losses", "go_arounds",
                                                            "gaps_inside_minimum", "pupil_instructions", "pupil_blocked")}
    if rows and "approaches_broken_off" in rows[0]:
        out["approaches_broken_off"] = sum(int(r["approaches_broken_off"] or 0) for r in rows)
    out["minutes_per_arrival"] = round(sum(float(r["minutes_per_arrival_all"] or 0) * int(r["arrivals"] or 0)
                                           for r in rows) / max(a, 1), 2)
    return out


def save_flight(prefix: Path, rows: list[dict], samples: dict | None, share: float, noise: float = 0.0) -> None:
    """The scores of a flight, a row a session, and its steps to learn from (none: the scores only)."""
    prefix.parent.mkdir(parents=True, exist_ok=True)
    with open(f"{prefix}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    if samples is not None:
        np.savez_compressed(f"{prefix}.npz", share=share, noise=noise, **samples)


# ---- practice ------------------------------------------------------------------------------------------------
def best_of(tries: list[Path], out: Path, log=print) -> dict:
    """Practice against the scores, the simplest way. The pupil has flown the same sessions several times, each time
    trying something a little different (fly --explore, --try). For each session the flight that scored best is kept
    (all landed, then the fewest losses of separation, go-arounds and gaps inside the minimum, then the least time),
    and what the pupil actually did in it becomes the marks to learn from: its own flying, kept where it scored
    well. Nothing of it comes from the teacher."""
    f = lambda r, k: float(r[k] or 0)  # noqa: E731
    rows = [list(csv.DictReader(open(f"{t}.csv"))) for t in tries]
    score = lambda r: (f(r, "arrivals") - f(r, "landed"), f(r, "separation_losses"), f(r, "go_arounds"),  # noqa: E731
                       f(r, "gaps_inside_minimum"), f(r, "minutes_per_arrival_all"))
    best = [min(range(len(tries)), key=lambda k: score(rows[k][n])) for n in range(len(rows[0]))]
    kept = [rows[k][n] for n, k in enumerate(best)]
    keep: dict[str, list] = {}
    for k, t in enumerate(tries):
        z = dict(np.load(f"{t}.npz"))
        mine = np.array([best[int(n)] == k for n in z["sid"]])
        z["y"] = z["did"]
        for name, v in z.items():
            if v.ndim:
                keep.setdefault(name, []).append(v[mine])
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, share=0.0, noise=0.0, **{k: np.concatenate(v) for k, v in keep.items()})
    result = {"sessions": len(best), "each_try": [totals(r) for r in rows], "best_of_each_session": totals(kept)}
    log(result)
    return result


# ---- learning from every change tried --------------------------------------------------------------------------
TRIED_MAX = 8  # the most answers of one kind weighed for one aircraft at one look: the one that stood and those tried
TRIED_TEMP = 2.0  # how sharply a better result is preferred (a loss of separation less in every copy gains 5)
TRIED_HELD_OUT = 6  # every so many-th session of a round's flights is kept out of its lessons, to measure on


def tried(flights: list[Path], out: Path, log=print, around_change_s: float | None = None) -> dict:
    """A round of the pupil's own flying made ready to learn from. The flights were flown trying before speaking
    (fly --trying: a flight's steps in <flight>.npz, its looks in <flight>.looks.jsonl), and at each look that
    showed trouble every change tried was flown in copies and came out with a gain or a loss against doing nothing.
    Trying made one of them, the best, if it gained enough; the rest of what it found out was thrown away. Two
    things are kept here, in one file:

    - the flights' steps, to learn from as any recording (fit --data), the mark at each step being what the aircraft
      had actually been told once it was over: the pupil's own flying with the changes trying made in it, held for
      as long as they were held. Not the teacher's marks. In a flight the pupil flies itself the teacher's answer
      is its own plan's, for an hour it would have run another way (aircraft held that the pupil has brought in),
      and it stays at odds with what stands for as long as the pupil does not follow: in these flights it differed
      from what stood at about half of all aircraft-steps (42% for what the aircraft is doing, 48% its level, 53%
      its speed, against 3 to 8% in a recording the teacher flies), and a network taught them with the round sent
      aircraft back to the stacks in quiet hours (647 losses of separation alone on the 240 practice sessions
      against 211; 3 December). Every TRIED_HELD_OUT-th session is left out, steps and tries, and its tries kept
      apart to measure on;
    - every look's tries (fit --tried): for an aircraft and a kind of answer (heading, level or speed), the answer
      that stood and each answer tried, with what each gained. The pupil is taught to prefer among them as the
      copies came out: not only the one change made, but that the others tried were worse, or as good, and where
      no change gained anything, to leave the aircraft as it is.

    A change of what the aircraft is doing ("not yet": kind 0) is left out of the tries: it says the pupil's next
    change of that came too soon, not which answer is better in this picture. The time a tried answer was held is
    not kept: the lesson is the picture at the look.

    ``around_change_s``: only the steps from so many seconds before a session's change of runway to its end, and
    the tries at looks among them; a session without a change gives none (teaching round 2, 19 December: the
    minutes around and after a change, so that the rest of the network's flying stays as the teacher taught it).
    A session's second part, after the change, counts its time from nought again: that is where the change is."""
    keep: dict[str, list] = {}
    groups = {k: [] for k in ("x", "m", "row", "kind", "cls", "gain", "out")}
    sessions = looks_n = 0
    for f in flights:
        z = dict(np.load(f"{f}.npz"))
        z["x"] = with_day(z["x"])
        z["y"] = z["did"]  # what was flown (see above: not the teacher's marks)
        sid = sessions + np.cumsum(np.r_[0, z["sid"][1:] != z["sid"][:-1]])  # sessions numbered through the round
        sessions = int(sid[-1]) + 1
        z["sid"] = sid.astype(np.int64)
        out_of = sid % TRIED_HELD_OUT == TRIED_HELD_OUT - 1  # kept out of the lessons, steps and tries, to measure on
        late = np.ones(len(z["x"]), dtype=bool)
        if around_change_s is not None:
            late[:] = False
            back = np.r_[False, np.diff(z["t"]) < 0] & np.r_[False, z["sid"][1:] == z["sid"][:-1]]  # second parts
            for k in np.flatnonzero(back):
                first = np.flatnonzero(z["sid"] == z["sid"][k])[0]
                end = np.flatnonzero(z["sid"] == z["sid"][k])[-1] + 1
                late[first:end] = np.r_[z["t"][first:k] >= z["t"][k - 1] - around_change_s, np.ones(end - k, bool)]
        for name in KEPT:
            if name in z:
                keep.setdefault(name, []).append(z[name][~out_of & late])
        with open(f"{f}.looks.jsonl") as fh:
            looks = [json.loads(line) for line in fh]
        for look in looks:
            step = look["step"]
            if not late[step]:
                continue
            by: dict[tuple[int, int], dict[int, float]] = {}
            for row, kind, answer, _, gain in look["tried"]:
                if row >= 0 and kind in (1, 2, 3):
                    mine = by.setdefault((row, kind), {})
                    mine[answer] = max(gain, mine.get(answer, -1e9))  # (tried held for two lengths: the better)
            for (row, kind), answers in by.items():
                stood = int(z["prev"][step, row, kind])
                answers.pop(stood, None)
                best = sorted(answers.items(), key=lambda a: -a[1])[:TRIED_MAX - 1]
                if not best:
                    continue
                pad = TRIED_MAX - 1 - len(best)
                for k, v in zip(groups, (z["x"][step], z["m"][step], row, kind, [stood] + [a for a, _ in best] + [-1] * pad,
                                         [0.0] + [g for _, g in best] + [0.0] * pad, bool(out_of[step]))):
                    groups[k].append(v)
            looks_n += bool(look["tried"])
    data = {k: np.concatenate(v) for k, v in keep.items()}
    types = {"x": np.float32, "m": bool, "row": np.int64, "kind": np.int64, "cls": np.int64, "gain": np.float32, "out": bool}
    shapes = {"x": (N_MAX, N_FEATURES), "m": (N_MAX,), "cls": (TRIED_MAX,), "gain": (TRIED_MAX,)}
    n = len(groups["row"])
    out.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, share=0.0, noise=0.0, **data,
                        **{f"tried_{k}": np.array(v, dtype=types[k]).reshape(n, *shapes.get(k, ())) for k, v in groups.items()})
    gains = np.array(groups["gain"], dtype=np.float32).reshape(n, TRIED_MAX)
    result = {"flights": len(flights), "sessions": sessions, "steps_to_learn_from": int(len(data["x"])),
              "answers_held_after_trying": int(data["held"].any(-1).sum()), "looks_with_changes_tried": looks_n,
              "aircraft_and_kinds_weighed": n, "of_them_with_a_change_worth_making": int((gains.max(1) >= TRY_MIN_GAIN).sum()),
              "of_them_kept_out": int(np.sum(groups["out"]))}
    log(result)
    return result


def load_tried(paths: list[Path]) -> tuple[dict, dict]:
    """The tries of rounds made ready (tried), each with its picture: those to learn from, and those of the sessions
    kept out (every TRIED_HELD_OUT-th of a round), to measure on."""
    sets = []
    for p in paths:
        z = np.load(p)
        sets.append({k: with_day(z[f"tried_{k}"]) if k == "x" else z[f"tried_{k}"]
                     for k in ("x", "m", "row", "kind", "cls", "gain", "out")})
    d = {k: np.concatenate([s[k] for s in sets]) for k in sets[0]}
    out = d.pop("out")
    return {k: v[~out] for k, v in d.items()}, {k: v[out] for k, v in d.items()}


def _tried_logits(model, d: dict, idx):
    """For these tries: the pupil's scores for the answer that stood and the answers tried (those not there: far
    below), and which are there."""
    logits, _, _ = model(torch.from_numpy(d["x"][idx]), torch.from_numpy(d["m"][idx]))
    rows, kinds, cls = torch.from_numpy(d["row"][idx]), d["kind"][idx], torch.from_numpy(d["cls"][idx])
    there = cls >= 0
    z = torch.zeros(cls.shape)
    for j in (1, 2, 3):
        sel = torch.from_numpy(np.nonzero(kinds == j)[0])
        if len(sel):
            z[sel] = logits[HEADS[j][0]][sel, rows[sel]].gather(1, cls[sel].clamp(min=0))
    return z.masked_fill(~there, -1e9), there


def tried_loss(model, d: dict, idx, temp: float = TRIED_TEMP) -> torch.Tensor:
    """How far the pupil's preference among the answer that stood and the answers tried is from how they came out:
    each answer counts as its gain says (a tried answer less the gain any change needs, TRY_MIN_GAIN: a change is
    made only where it is worth it), the better the more, ``temp`` setting how sharply."""
    z, there = _tried_logits(model, d, idx)
    gain = torch.from_numpy(d["gain"][idx]).clone()
    gain[:, 1:] -= TRY_MIN_GAIN
    q = torch.softmax((gain / temp).masked_fill(~there, -1e9), 1)
    return -(q * torch.log_softmax(z, 1)).masked_fill(~there, 0.0).sum(1).mean()


def tried_measure(model, d: dict) -> dict:
    """On tries (those kept out): where a change tried was worth making, how often the pupil by itself prefers such
    a change to the answer that stood; where none was, how often it prefers the answer that stood; and over them
    all, what the answer it prefers gained in the copies (the answer that stood: nothing), beside the best there
    was to gain, and how often it prefers a change that cost more than a change has to gain."""
    model.eval()
    with torch.no_grad():
        z, there = _tried_logits(model, d, np.arange(len(d["x"])))
    model.train()
    pick = z.argmax(1).numpy()
    gain = d["gain"][np.arange(len(pick)), pick]
    worth = d["gain"].max(1) >= TRY_MIN_GAIN
    return {"where_a_change_was_worth_making": int(worth.sum()),
            "prefers_such_a_change_pct": round(100 * float((gain[worth] >= TRY_MIN_GAIN).mean()), 1) if worth.any() else None,
            "where_none_was": int((~worth).sum()),
            "prefers_what_stood_pct": round(100 * float((pick[~worth] == 0).mean()), 1) if (~worth).any() else None,
            "gain_of_what_it_prefers": round(float(gain.mean()), 2) if len(gain) else None,
            "best_there_was": round(float(d["gain"].max(1).mean()), 2) if len(gain) else None,
            "prefers_a_change_that_cost_pct": round(100 * float((gain <= -TRY_MIN_GAIN).mean()), 1) if len(gain) else None}


# ---- learning ------------------------------------------------------------------------------------------------
def with_day(x: np.ndarray) -> np.ndarray:
    """Rows recorded before the day's columns were added (features), with those columns put in as an ordinary
    day's: nothing out of the ordinary."""
    if x.shape[-1] >= N_FEATURES:
        return x
    return np.concatenate([x, np.zeros((*x.shape[:-1], N_FEATURES - x.shape[-1]), dtype=x.dtype)], -1)


KEPT = ("x", "m", "y", "prev", "exp", "stage", "slot", "sid", "held", "risk")  # what is learnt from, of a recording


def load(paths: list[Path], risk: bool = False) -> tuple[dict, dict]:
    """Steps to learn from and steps held out to measure on: every tenth session the teacher flew alone and
    undisturbed. ``risk``: with each aircraft's trouble ahead worked out for every step (trouble_ahead)."""
    train, held = [], []
    for p in paths:
        z = dict(np.load(p))
        share, noise = float(z.pop("share", 0.0)), float(z.pop("noise", 0.0))
        z["x"] = with_day(z["x"])
        z.setdefault("slot", np.full(z["m"].shape, -1.0, dtype=np.float32))
        z.setdefault("held", np.zeros((*z["m"].shape, 4), dtype=bool))  # (recordings from before answers were held)
        if risk:
            z["risk"] = trouble_ahead(z)
        z = {k: v for k, v in z.items() if k in KEPT}
        out = (z["sid"] % 10 == 0) if share >= 1.0 and not noise else np.zeros(len(z["sid"]), dtype=bool)
        train.append({k: v[~out] for k, v in z.items()})
        if out.any():
            held.append({k: v[out] for k, v in z.items()})
    join = lambda sets: {k: np.concatenate([s[k] for s in sets]) for k in sets[0]} if sets else {}  # noqa: E731
    return join(train), join(held)


HOLDING_COL = 19  # features: whether the aircraft's crew is flying a hold
TOLD_STACK = (N_SEEN + 2, N_SEEN + 6)  # features: what it has been told is a direct to, or a hold at, WILLO or TIMBA


def at_a_stack(x: torch.Tensor) -> torch.Tensor:
    """Whether each row's aircraft is of a stack: holding, or told to go direct to a holding fix or to hold there."""
    return (x[..., HOLDING_COL] > 0.5) | (x[..., TOLD_STACK[0]:TOLD_STACK[1]].sum(-1) > 0.5)


def lesson_weights(x: torch.Tensor, changed: torch.Tensor, held: torch.Tensor | None = None,
                   change_weight: float = 10.0, held_weight: float = 1.0, urgent_weight: float = 1.0,
                   stack_weight: float = 1.0) -> torch.Tensor:
    """How much each aircraft's answer of one kind counts in a batch (fit): ``change_weight`` times where it changes
    what the aircraft is doing, ``held_weight`` times on top where it was held after trying (``held``),
    ``urgent_weight`` times on top for an aircraft that has declared an emergency (its row's DAY column), and
    ``stack_weight`` times on top for an aircraft of a stack (at_a_stack): the ladder lesson (7 December, the user's
    choice): the teacher runs each stack as a ladder (a level for each aircraft in the order they came, each stepped
    down as the one below leaves, the lowest out first), and the network learnt it only roughly."""
    w = 1.0 + (change_weight - 1.0) * changed.float()
    if stack_weight != 1.0:
        w = w * (1.0 + (stack_weight - 1.0) * at_a_stack(x).float())
    if held is not None and held_weight != 1.0:
        w = w * (1.0 + (held_weight - 1.0) * held.float())
    if urgent_weight != 1.0:
        w = w * (1.0 + (urgent_weight - 1.0) * (x[..., DAY] > 0.5).float())
    return w


def fit(data: dict, held: dict, out: Path, epochs: int = 12, change_weight: float = 10.0, start: Path | None = None,
        threads: int = 2, log=print, held_weight: float = 1.0, risk_weight: float = 0.0,
        tries: tuple[dict, dict] | None = None, tried_weight: float = 1.0, tried_temp: float = TRIED_TEMP,
        tried_passes: float = 4.0, urgent_weight: float = 1.0, stack_weight: float = 1.0, seed: int = 0) -> Pupil:
    """Teach the pupil the marks: for each aircraft at each step, what it should be doing after it. The steps where
    that changes (an instruction is due) count ``change_weight`` times: they are few, and they are the ones that
    matter. An answer that was held for the aircraft after trying (flights flown with Trying) counts
    ``held_weight`` times on top of that, for as long as it was held: those are the instructions the trying found
    to matter, a few hundred among millions. A pupil that speaks to one aircraft at a time learns each answer from
    the picture as it stands when its turn comes (in_turn). ``risk_weight`` (the steps loaded with risk): how
    much learning to judge each aircraft's trouble ahead counts beside its answers (0: not learnt). ``tries``
    (load_tried: those to learn from, those kept out): among the batches of marks, batches of what trying found
    out, the pupil taught to prefer among the answers tried as they came out (tried_loss), counting
    ``tried_weight`` and gone through ``tried_passes`` times an epoch. ``urgent_weight``: every answer for an
    aircraft that has declared an emergency (its row says so) counts this many times on top of the rest: the
    planner's priority is in a few hundred such answers among hundreds of thousands, and at their own weight a pass
    learns it and the next forgets it (the first teaching round, 6 December). ``seed``: the fit's draws (the network's
    first weights and the order of the lessons); 0, as every network was fitted before 19 December, gives the same
    network again to the last bit."""
    torch.set_num_threads(threads)
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = Pupil() if start is None else load_model(start)
    model.train()
    if model.seq >= TURNS_FROM:
        steps = len(data["x"])
        data, held = in_turn(data), in_turn(held) if held else held
        log(f"one aircraft at a time: {steps} steps are {len(data['x'])} pictures")
    n = len(data["x"])
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1.5e-3 if start is None else 6e-4,
                                                total_steps=epochs * (n // 256 + 1))
    T = torch.from_numpy

    def loss_of(d, idx):
        x, mask, y, prev = T(d["x"][idx]), T(d["m"][idx]), T(d["y"][idx]), T(d["prev"][idx])
        logits, exp, stage = model(x, mask)
        # the aircraft that learn from this picture: all in it, or those whose turn it is (mode: the first pass)
        m, m_mode = T(d.get("w", d["m"])[idx]), T(d.get("wm", d["m"])[idx])
        total = 0.0
        for i, (k, _) in enumerate(HEADS):
            sel = m_mode if k == "mode" else m
            if sel.any():
                w = lesson_weights(x, y[..., i] != prev[..., i],
                                   T(d["held"][idx])[..., i] if held_weight != 1.0 and "held" in d else None,
                                   change_weight, held_weight, urgent_weight, stack_weight)[sel]
                loss = nn.functional.cross_entropy(logits[k][sel], y[..., i][sel], reduction="none")
                total = total + (loss * w).sum() / w.sum()
        if not m.any():
            return total, logits
        total = total + nn.functional.binary_cross_entropy_with_logits(exp[m], T(d["exp"][idx])[m])
        total = total + 0.3 * nn.functional.cross_entropy(stage[m], T(d["stage"][idx])[m])
        if risk_weight and "risk" in d:
            total = total + risk_weight * nn.functional.binary_cross_entropy_with_logits(
                logits["risk"][m], T(d["risk"][idx])[m])
        slot = T(d["slot"][idx])
        known = m & (slot >= 0)
        if known.any():
            total = total + 0.5 * nn.functional.smooth_l1_loss(logits["slot"][known], slot[known], beta=0.1)
        return total, logits

    # the tries: a batch of 64 with every so many-th batch of marks, so that they are gone through tried_passes
    # times an epoch (a few thousand tries beside hundreds of thousands of pictures: every batch would be learning
    # them by heart)
    tried_every = 0
    if tries is not None and len(tries[0]["x"]):
        tried_every = max(1, round((n / 256) / max(tried_passes * len(tries[0]["x"]) / 64, 1e-9)))
    for ep in range(epochs):
        perm, tot, t0 = np.random.permutation(n), 0.0, time.time()
        for i in range(0, n, 256):
            idx = np.sort(perm[i:i + 256])
            loss, _ = loss_of(data, idx)
            if tried_every and (i // 256) % tried_every == 0:
                loss = loss + tried_weight * tried_loss(
                    model, tries[0], np.sort(np.random.choice(len(tries[0]["x"]), 64)), tried_temp)
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += float(loss) * len(idx)
        last = ep + 1 == epochs
        log(f"epoch {ep + 1}: loss {tot / n:.4f} ({time.time() - t0:.0f} s)",
            measure(model, held) if held and (last or ep % 2) else "",
            *([{"tries_kept_out": tried_measure(model, tries[1])}] if tries is not None and len(tries[1]["x"]) else []))
        out.parent.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), out)
    return model


def measure(model: Pupil, d: dict) -> dict:
    """On held-out steps the teacher flew: of those where it changed what an aircraft is doing, the share the pupil
    gets exactly; and of those where it did not, how often the pupil would have spoken."""
    model.eval()
    hit = np.zeros((len(HEADS), 4))
    judged = []
    with torch.no_grad():
        for i in range(0, len(d["x"]), 512):
            sl = slice(i, i + 512)
            logits, _, _ = model(torch.from_numpy(d["x"][sl]), torch.from_numpy(d["m"][sl]))
            if "risk" in d:
                judged.append((logits["risk"].numpy()[d["m"][sl]], d["risk"][sl][d["m"][sl]]))
            for j, (k, _) in enumerate(HEADS):
                m = d.get("wm" if k == "mode" else "w", d["m"])[sl]
                pred, y, prev = logits[k].argmax(-1).numpy(), d["y"][sl][..., j], d["prev"][sl][..., j]
                c = (y != prev) & m
                hit[j] += [(pred[c] == y[c]).sum(), c.sum(), ((pred != prev) & (pred != 0) & ~c & m).sum(), (~c & m).sum()]
    model.train()
    out = {k: {"changes_right_pct": round(100 * hit[j][0] / max(hit[j][1], 1)), "changes": int(hit[j][1]),
               "speaks_unasked_pct": round(100 * hit[j][2] / max(hit[j][3], 1), 2)} for j, (k, _) in enumerate(HEADS)}
    if judged:  # the judge of trouble ahead: how often an aircraft with trouble ahead is ranked above one without
        score, truth = np.concatenate([a for a, _ in judged]), np.concatenate([b for _, b in judged])
        out["trouble_ahead"] = {name: {"ranked_right_pct": _ranked_right(score[:, j], truth[:, j]),
                                       "with_it_pct": round(100 * float(truth[:, j].mean()), 2)}
                                for j, name in enumerate(("loss_of_separation", "go_around"))}
    return out


def _ranked_right(score: np.ndarray, truth: np.ndarray) -> float:
    """Of a pair of aircraft-steps, one with trouble ahead and one without, how often the first is scored higher."""
    pos = truth > 0.5
    if not pos.any() or pos.all():
        return float("nan")
    ranks = np.empty(len(score))
    ranks[np.argsort(score, kind="stable")] = np.arange(1, len(score) + 1)
    return round(100 * float((ranks[pos].sum() - pos.sum() * (pos.sum() + 1) / 2) / (pos.sum() * (~pos).sum())), 1)


def open_eyes(model: Pupil) -> Pupil:
    """The same network with eyes for the traffic (Pupil.eyes), which count for nothing until it is taught to use
    them."""
    from approach.ai.traffic import N_EYES

    out = Pupil(n_cues=model.seq, n_eyes=N_EYES)
    out.load_state_dict(model.state_dict(), strict=False)
    out.judges = getattr(model, "judges", False)
    return out.eval()


def load_model(path: Path) -> Pupil:
    """A saved pupil, with however many order cues it was taught with (told from the width of its first layer)."""
    state = torch.load(path)
    had = int(state.get("n_day", 0))
    if had < N_DAY:
        # Saved before the day's columns were added (6 December 2026), or with fewer of them than there are now:
        # the missing ones are put into its first layer counting for nothing, after the columns it knows and
        # before its cues, so that it answers as it always did. (The cues themselves allow for a landing rate
        # or a closure told, where there is one.)
        w = state["inp.0.weight"]
        state["inp.0.weight"] = torch.cat([w[:, :DAY + had], torch.zeros(w.shape[0], N_DAY - had, dtype=w.dtype),
                                            w[:, DAY + had:]], 1)
        state["n_day"] = torch.tensor(N_DAY)
    model = Pupil(n_cues=state["inp.0.weight"].shape[1] - N_FEATURES,
                  n_eyes=state["eyes.0.weight"].shape[1] - state["inp.0.weight"].shape[0] if "eyes.0.weight" in state else 0)
    model.load_state_dict(state, strict=False)  # (an older pupil has no slot head; it is not used flying)
    model.judges = "risk.weight" in state  # taught to judge trouble ahead (fit --risk-weight): Trying can be paced by it
    model.eval()
    return model


# ---- command line --------------------------------------------------------------------------------------------
def _world_options(a) -> None:
    """teach and fly: the teacher's settings and how the simulated crews fly, where not the usual ones."""
    from approach.sim.world import DESCENTS, PRESSED, SLOWING, STANDARD_WORLD

    a.add_argument("--pressed", default="drawn", choices=PRESSED,
                   help="needed (a trial, 6 December 2026): a crew cleared for the approach or told to expedite, "
                        "whose track meets the final approach line ahead, comes down as fast as its distance asks, "
                        "up to what real crews short of distance reach; drawn: at its drawn rate, as in every "
                        "flight so far")
    a.add_argument("--planner", default=None,
                   help="the teacher's settings as JSON, or a file of them (default, flying: the settings kept "
                        "beside the network's file, <network>.teacher.json, and without one the first network's "
                        "teacher, approach.live.shadow.FIRST_TEACHER; recording: FIRST_TEACHER)")
    a.add_argument("--descents", default=STANDARD_WORLD["descents"], choices=DESCENTS,
                   help="by_speed (the standard from 1 December 2026): the simulated crews' descent rates follow "
                        "their airspeed, as real descents do; by_height: as in every flight before then")
    a.add_argument("--slowing", default=STANDARD_WORLD["slowing"], choices=SLOWING,
                   help="needed (the standard from 1 December 2026): crews slow down on the glide path as hard as "
                        "they have to, as real crews do; drawn: as in every flight before then")


def _planner(args) -> dict | None:
    if args.planner is None:
        return None
    return json.loads(Path(args.planner).read_text() if Path(args.planner).is_file() else args.planner)


def _world(args) -> dict:
    return {"descents": args.descents, "slowing": args.slowing,
            **({"pressed": args.pressed} if getattr(args, "pressed", "drawn") != "drawn" else {})}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("teach", help="the teacher flies training sessions alone; every step is kept")
    a.add_argument("--sessions", type=int, default=100)
    a.add_argument("--seed", type=int, default=3001)
    a.add_argument("--first", type=int, default=0)
    a.add_argument("--noise", type=float, default=0.0, help="the chance of a disturbance, an aircraft a step")
    a.add_argument("--pupil", type=Path, default=None, help="with --noise: a pupil aboard, the disturbances its own")
    a.add_argument("--takeover", type=float, nargs=2, default=None, metavar=("FROM_MIN", "TO_MIN"),
                   help="with --pupil and no --noise: the pupil flies each session alone to a minute drawn between "
                        "these; the teacher then takes the traffic as it stands, and its part is what is recorded: "
                        "the way on from wherever the pupil had got to")
    a.add_argument("--departure-control", action="store_true",
                   help="with --departures: the departure controller in the world (as fly --departure-control)")
    a.add_argument("--from-handover", action="store_true",
                   help="the teacher has every arrival from its handover, and the session is kept from then: the "
                        "openings a network otherwise never sees, the planner having flown them before the first "
                        "arrival came within reach (fly --from-handover)")
    a.add_argument("--departures", action="store_true",
                   help="stage 3: the hour's real Gatwick departures from the runway in use, each taking off when the "
                        "runway allows (as fly --departures); the teacher leaves gaps for them only if its settings "
                        "say so (--planner with departure_gaps)")
    a.add_argument("--busy", type=int, default=3, help="only hours with at least this many real arrivals")
    a.add_argument("--hard", type=int, nargs=2, default=None, metavar=("LOW", "HIGH"),
                   help="harder hours than any real one (learning and practice only): a second real hour on the same "
                        "runway laid over each session's, the two together having this many real arrivals")
    a.add_argument("--splits", default="train",
                   help="the days sessions are drawn from: train (the practice sessions' days), or train,train2 with "
                        "the days added on 2 December 2026 too")
    a.add_argument("--drill", type=float, default=0.0,
                   help="with --noise: the chance, an established aircraft a step, of a go-around called for practice")
    a.add_argument("--emergencies", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions has an aircraft that declares an emergency, half of them two "
                        "(with_surprises); give the teacher priority to see it handled: --planner with "
                        "\"priority\": true")
    a.add_argument("--emergency-picks", type=float, nargs=2, default=(0.0, 1.0), metavar=("FROM", "TO"),
                   help="with --emergencies: how far down the queue the aircraft that declares is drawn from (0: the "
                        "next to land, 1: the last); 0.6 1 draws those with most to gain from priority")
    a.add_argument("--rates", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions has a spell of a lower landing rate (with_surprises)")
    a.add_argument("--closures", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions has the runway closed for some minutes (with_surprises); give "
                        "the teacher \"closures\": true (--planner) to see it handled")
    a.add_argument("--weather", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions has storm cells drifting across it (with_surprises), and "
                        "the crews go round them by themselves; give the teacher \"weather\": true (--planner) "
                        "to see them planned round")
    a.add_argument("--changes", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions has a change of runway at a minute drawn between --change-minutes "
                        "(with_changes; as fly --change); give the teacher \"closures\": true (--planner) to keep "
                        "landings off the old runway's end before it")
    a.add_argument("--change-minutes", type=float, nargs=2, default=(15.0, 40.0), metavar=("FROM", "TO"))
    a.add_argument("--change-holds", action="store_true", help="with --changes: as fly --change-holds")
    a.add_argument("--out", type=Path, required=True)
    _world_options(a)
    a = sub.add_parser("fit", help="teach the pupil the marks")
    a.add_argument("--data", type=Path, nargs="+", required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--start", type=Path, default=None, help="a pupil to go on from")
    a.add_argument("--epochs", type=int, default=12)
    a.add_argument("--change-weight", type=float, default=10.0)
    a.add_argument("--held-weight", type=float, default=1.0,
                   help="how many times an answer held after trying counts (flights flown with fly --trying)")
    a.add_argument("--risk-weight", type=float, default=0.0,
                   help="learn to judge each aircraft's trouble ahead beside its answers, counting this much (0: no)")
    a.add_argument("--urgent-weight", type=float, default=1.0,
                   help="how many times an answer for an aircraft that has declared an emergency counts")
    a.add_argument("--stack-weight", type=float, default=1.0,
                   help="how many times an answer for an aircraft of a stack (holding, or bound for one) counts: the "
                        "ladder lesson (lesson_weights)")
    a.add_argument("--tried", type=Path, nargs="+", default=None,
                   help="rounds of the pupil's own flying made ready (the tried command): learn from every change "
                        "tried in them as well (their steps are learnt from if they are among --data too)")
    a.add_argument("--tried-weight", type=float, default=1.0, help="how much the tries count beside the marks")
    a.add_argument("--tried-passes", type=float, default=4.0, help="how many times an epoch the tries are gone through")
    a.add_argument("--seed", type=int, default=0, help="the fit's draws (first weights, order of the lessons); 0 as before")
    a.add_argument("--tried-temp", type=float, default=TRIED_TEMP,
                   help="how sharply a better result among the answers tried is preferred (lower: more sharply)")
    a = sub.add_parser("tried", help="a round of flights flown trying, made ready to learn every change tried from")
    a.add_argument("--flights", type=Path, nargs="+", required=True,
                   help="the flights (fly --trying --out), without .csv or .npz")
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--around-change-s", type=float, default=None,
                   help="only the steps from so many seconds before each session's change of runway to its end, "
                        "and the tries at looks among them (sessions without a change: none)")
    a = sub.add_parser("fly", help="the pupil flies, the teacher marking every step")
    a.add_argument("--model", type=Path, required=True,
                   help="the network's file, or \"kept\" for the network kept (approach.live.shadow.KEPT_NETWORK)")
    a.add_argument("--sessions", type=int, default=48)
    a.add_argument("--seed", type=int, default=PRACTICE_SEED)
    a.add_argument("--first", type=int, default=0)
    a.add_argument("--share", type=float, default=0.0, help="the share of aircraft the teacher controls itself")
    a.add_argument("--steady", type=float, default=STEADY,
                   help="give a new level, a faster speed or a heading within 15 degrees of the standing one only "
                        "when it is this many times as likely (1: whenever it is the likeliest)")
    a.add_argument("--caution", type=float, default=0.0,
                   help="show the pupil each gap behind the aircraft ahead as this many miles less than it is")
    a.add_argument("--busy", type=int, default=3, help="only hours with at least this many real arrivals")
    a.add_argument("--hard", type=int, nargs=2, default=None, metavar=("LOW", "HIGH"),
                   help="harder hours than any real one (learning and practice only): a second real hour on the same "
                        "runway laid over each session's, the two together having this many real arrivals")
    a.add_argument("--splits", default="train",
                   help="the days sessions are drawn from: train (the practice sessions' days), or train,train2 with "
                        "the days added on 2 December 2026 too")
    a.add_argument("--explore", type=float, default=0.0,
                   help="practising: the chance, an aircraft a look, that an answer is drawn from the likely ones")
    a.add_argument("--try", dest="attempt", type=int, default=0, help="practising: which go at these sessions this is")
    a.add_argument("--trying", type=int, default=0,
                   help="try before speaking (Trying): fly the copies this many at a time (0: no trying)")
    a.add_argument("--gaps", action=argparse.BooleanOptionalAction, default=True,
                   help="with --trying: a landing gap inside the minimum is trouble to try changes for as well "
                        "(--no-gaps, --no-turn-ins and --no-idle together: trying as the test of 29 November "
                        "flew it)")
    a.add_argument("--turn-in", default="heading", choices=("heading", "track"),
                   help="track: the heading given to an aircraft cleared for the approach allows for the wind")
    a.add_argument("--turn-ins", action=argparse.BooleanOptionalAction, default=True,
                   help="with --trying: for an aircraft turning in that a copy shows going around, try other headings")
    a.add_argument("--idle", action=argparse.BooleanOptionalAction, default=True,
                   help="with --trying: look for a runway standing idle with aircraft holding, and take one off its stack")
    a.add_argument("--to-go", action=argparse.BooleanOptionalAction, default=True,
                   help="with --trying: the minutes the aircraft still have to fly when a copy ends count against "
                        "a change as well (--no-to-go: trying as the test of 1 December flew it)")
    a.add_argument("--margin", type=float, default=TRY_MARGIN_NM,
                   help="with --trying: a pair that comes within this many miles of a loss of separation in a copy, "
                        f"closing, counts as one (standard {TRY_MARGIN_NM}, so 3.3 NM; 0: only a loss does)")
    a.add_argument("--catch-up", type=float, default=0.0, metavar="FT",
                   help="with --trying: in a copy, an aircraft coming down faster onto another within three miles and "
                        "less than 1,000 ft plus this apart, cleared down through it, counts as a loss of separation "
                        "(0: only a loss does)")
    a.add_argument("--no-climbs", action="store_true",
                   help="no arrival is told to climb, by the network or by trying (a descent may still be stopped at "
                        "the level just above): real controllers all but never climb an arrival")
    a.add_argument("--rate", type=float, nargs=3, action="append", metavar=("FROM_MIN", "TO_MIN", "NM"),
                   help="a lower landing rate for a spell of every session flown: from FROM_MIN to TO_MIN minutes "
                        "into it every pair on final needs NM of spacing (low visibility, a strong wind, departures "
                        "to fit in). May be given more than once")
    a.add_argument("--emergency", type=float, nargs=2, action="append", metavar=("AT_MIN", "PICK"),
                   help="an aircraft declares an emergency (squawks 7700) AT_MIN minutes into every session flown: "
                        "the one PICK (0 to 1) of the way down the list of those at least 12 NM out and not yet on "
                        "the final approach, least to fly first (1: the last of them). May be given more than once")
    a.add_argument("--closed", type=float, nargs=2, action="append", metavar=("FROM_MIN", "TO_MIN"),
                   help="the runway is closed from FROM_MIN to TO_MIN minutes into every session flown (an inspection, "
                        "something on the runway): no aircraft lands, and one within 2 NM goes around. May be given "
                        "more than once")
    a.add_argument("--closed-told", type=float, default=5.0, metavar="MIN",
                   help="with --closed: how many minutes before it closes the controller is told (0: as it closes)")
    a.add_argument("--storms", type=int, default=None, metavar="N",
                   help="N storm cells drift across every session flown (made up, drawn by the session's seed; never "
                        "over the last 14 NM of the final approach): no aircraft should be taken into one")
    a.add_argument("--emergencies", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions flown has an aircraft that declares an emergency, half of them "
                        "two, each at a drawn minute and place in the queue (with_surprises)")
    a.add_argument("--emergency-picks", type=float, nargs=2, default=(0.0, 1.0), metavar=("FROM", "TO"),
                   help="with --emergencies: how far down the queue the aircraft that declares is drawn from")
    a.add_argument("--weigh-emergency", type=float, default=EMERGENCY_LOOK_WEIGHT, metavar="WEIGHT",
                   help="with --trying: in every copy's score each minute an aircraft in an emergency still has to "
                        "fly counts this much (an aircraft-minute of any other counts 0.1), with nothing forced; and "
                        "an emergency still holding or on its way to its stack is tried taken off it, and is where "
                        "the copies come out better for it (--priority weighs 2 and forces the rest). On (1) as "
                        "standard from 7 December, the user's decision; 0 for off")
    a.add_argument("--emergency-way-in", action="store_true",
                   help="with --weigh-emergency: an emergency already on a heading is also looked for a way straight "
                        "in, made where the copies have it as safe and sooner")
    a.add_argument("--rates", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions flown has a spell of a lower landing rate (with_surprises)")
    a.add_argument("--closures", type=float, default=0.0, metavar="SHARE",
                   help="this share of the sessions flown has the runway closed for some minutes (with_surprises)")
    a.add_argument("--change", type=float, default=None, metavar="AT_MIN",
                   help="a change of runway AT_MIN minutes into every session flown: the runway in use closes for "
                        "good, told ten minutes before, and the session is carried on on the other runway with "
                        "every aircraft where it is")
    a.add_argument("--crews-avoid", action="store_true",
                   help="with --storms: the simulated crews turn away from a storm cell by themselves, as real ones "
                        "do, and turn back onto their way once it is clear; each time one does is counted")
    a.add_argument("--blend", type=Path, nargs="+", default=None,
                   help="more networks fitted alike (other seeds), flown with --model as one: their answers averaged "
                        "(Blend); with a pair, they take --model's place in it")
    a.add_argument("--surprise-model", type=Path, default=None,
                   help="a second network that answers while something is out of the ordinary (an emergency "
                        "declared, a landing rate or a closure told); --model answers the rest (Pair). With --model "
                        "kept and none given, KEPT_SURPRISE (the standard from 7 December, the user's decision)")
    a.add_argument("--no-surprise-model", action="store_true",
                   help="--model alone, with no second network for surprises")
    a.add_argument("--surprise-for-emergencies", action="store_true",
                   help="the second network answers through an emergency too (off as standard: Pair emergencies)")
    a.add_argument("--surprise-for-changes", action="store_true",
                   help="the second network answers through a change of runway too (off as standard: Pair changes)")
    a.add_argument("--surprise-not-for-emergencies", action="store_true",
                   help="with --surprise-model: an emergency is not out of the ordinary for the pair, so --model "
                        "answers through one (Pair emergencies=False; the standard, so this changes nothing now)")
    a.add_argument("--departures", action="store_true",
                   help="stage 3: the hour's real Gatwick departures from the runway in use, each taking off when "
                        "the runway allows from when it really took off (World.departures); the rows say how long "
                        "they waited and any loss of separation with one")
    a.add_argument("--departure-control", action="store_true",
                   help="with --departures: a best guess at the departure controller, who climbs a departure past "
                        "its SID's first altitude (4,000 ft) only when its climb is clear of the arrivals "
                        "(World.departure_control); the rows say how many were held and for how long")
    a.add_argument("--departures-clear", action=argparse.BooleanOptionalAction, default=True,
                   help="stage 3, with --departures: the tower releases a departure only while no arrival that is not "
                        "on this runway's approach is low over its climb-out (World.departures_clear; standard from 11 "
                        "December 2026, the user's decision; --no-departures-clear: released as before)")
    a.add_argument("--others", action="store_true",
                   help="stage 3: the other real traffic near Gatwick with an airline's call sign (Heathrow's, other "
                        "airports', overflights), replayed where it really was (World.others); the safety check and "
                        "trying see it, and the rows count any loss of separation with it")
    a.add_argument("--from-handover", action="store_true",
                   help="the network flies every arrival from its handover: the session is handed to it as soon as "
                        "there is an arrival in it, not when the first comes within reach (SpeedEnv from_handover, "
                        "off: until then the planner flies them alone, a median of 5 minutes into a practice session)")
    a.add_argument("--change-cutoff", action=argparse.BooleanOptionalAction, default=True,
                   help="with --change: the change takes effect when the last aircraft chosen for the old runway, "
                        "chosen five minutes before while the aircraft are being vectored, has landed (fly: "
                        "change_cutoff; standard from 11 December 2026, the user's decision; --no-change-cutoff: the "
                        "change at its time, as before)")
    a.add_argument("--surprise-not-for-changes", action="store_true",
                   help="with --surprise-model: a closure that does not open within half an hour (a change of runway) "
                        "is not out of the ordinary for the pair, so --model answers through it and sees it "
                        "(Pair changes=False)")
    a.add_argument("--change-holds", action="store_true",
                   help="with --change: the aircraft holding at the change keep holding where they are, and the "
                        "planner adopts them as holding (from its first look; with \"adopt_holders\": true it queues "
                        "them by height); off, every aircraft is handed over afresh on its track (fly change_holds)")
    a.add_argument("--change-carry", action=argparse.BooleanOptionalAction, default=True,
                   help="with --change: every aircraft flies on through the change as it was: its crew, its handover "
                        "time and what it had been told carry over (one cleared for the old runway's approach comes on "
                        "its track at its level), and so does the network's record of what it told each; the holders "
                        "are adopted as with --change-holds (fly change_carry; standard from 12 December 2026, the "
                        "user's decision, after 48 fresh hours with a change: 13 losses of separation against 27; "
                        "--no-change-carry: every aircraft handed over afresh at the change, as before)")
    a.add_argument("--change-unseen", action="store_true",
                   help="with --change: the old runway's end is not shown to the network as a closure (the world, "
                        "the copies flown when trying and the planner still have it)")
    a.add_argument("--stack-order", action="store_true",
                   help="three more columns in the scores: how many aircraft left a stack, how many of them left "
                        "while one that was in the same stack before them was still in it (out of turn), and how "
                        "many left while one was still holding below them in it (from above)")
    a.add_argument("--priority", action="store_true",
                   help="with --trying: an aircraft in an emergency (--emergency) is given priority: off its stack at "
                        "once, told to expedite, a way straight in looked for with room made, and its minutes in the "
                        "air weighed heavily in every copy's score")
    a.add_argument("--rate-told", type=float, default=10.0, metavar="MIN",
                   help="with --rate: how many minutes before a spell begins the controller is told of it")
    a.add_argument("--level-margin", type=float, default=None, metavar="FT",
                   help="the safety check's margin with its stack rules: a level is kept back where it would leave "
                        "two aircraft changing height less than 1,000 ft plus this apart, and aircraft at or bound "
                        "for one stack are kept apart by height (300, standard from 18 December 2026, the user's "
                        "decision, with --dep-band, after 344 hours flown both ways: 19 losses of separation against "
                        "24, though 8 against 3 on 32 change hours; 0: off; not given: the environment variable "
                        "APPROACH_LEVEL_MARGIN_FT if set, else LEVEL_MARGIN_FT)")
    a.add_argument("--stack-seen", action="store_true",
                   help="with --level-margin: by a stack a level is judged on what is seen: an aircraft counts as at "
                        "a stack from when it could be there, and one changing height goes on no faster than it is "
                        "seen to be going")
    a.add_argument("--final-levels", action=argparse.BooleanOptionalAction, default=True,
                   help="with --trying: an aircraft on the localiser may be tried at another level "
                        "(--no-final-levels: it is left at its level)")
    a.add_argument("--level-holds", action=argparse.BooleanOptionalAction, default=True,
                   help="with --trying: for an aircraft a copy shows in a loss of separation, try stopping its "
                        "descent at the thousand below or above where it is, for two minutes")
    a.add_argument("--judge", type=float, nargs=2, default=None, metavar=("LOW", "HIGH"),
                   help="with --trying, for a network taught to judge trouble ahead: no look while its highest mark "
                        "is under LOW (one every 90 s all the same); where a mark is HIGH or more, a look as soon as "
                        "10 s after the last, with every set of crews flown to see whether there is trouble")
    a.add_argument("--sift", action="store_true",
                   help="with --trying: try each change with the first set of crews alone, and fly the other sets "
                        "only for the six that helped most there")
    a.add_argument("--advice", nargs="+", default=None, metavar="NETWORK",
                   help="with --trying: networks that tell from the picture what a change will gain "
                        f"(runs/pupil/round3): at a look with trouble the {ADVICE_KEEP} changes they expect the most of "
                        f"are flown, with {ADVICE_DRAWS} sets of crews (Trying advice, off)")
    a.add_argument("--confirm", type=int, default=0, metavar="N",
                   help="with --trying: the changes that came out best at a look, and doing nothing, are flown again with "
                        "this many sets of crews not yet drawn, and the best over those is made if it is still better "
                        "than doing nothing (Trying confirm, off)")
    a.add_argument("--look-soon", action="store_true",
                   help="with --trying: a look with none of the pupil's aircraft about is not counted, so the first "
                        "with some comes at once (after a change of runway too), and a look that finds trouble ahead "
                        "is followed by another LOOK_SOON_S after it (Trying look_soon, off)")
    a.add_argument("--traffic-turns", action="store_true",
                   help="with --trying and --departures or --others: an aircraft a copy shows losing separation with "
                        "a departure or the other traffic is tried on turns of 30 and 60 degrees either way, held for "
                        "as long as the copies fly (Trying traffic_turns, off)")
    a.add_argument("--hold-weight", type=float, default=0.0,
                   help="with --trying and --departure-control: a departure stopped below its climb costs this much "
                        "a minute in a copy (a go-around costs 3), and an arrival it is stopped for is tried on "
                        "changes as one losing separation (Trying hold_weight, off)")
    a.add_argument("--avoid", action="store_true",
                   help="avoiding action: a loss of separation the safety check's look-ahead has coming within 90 s "
                        "on what the aircraft have been told is acted on (SafetyCheck.avoiding_action; off)")
    a.add_argument("--stall-guard", type=float, default=STALL_GUARD_MIN, metavar="MIN",
                   help="an aircraft that has held this many minutes, the lowest holding, with the runway open and "
                        "nothing that is not holding nearer the runway, is handed to the teacher, who brings it in "
                        "(Flight.stall_s; on at 5 minutes as standard from 10 December 2026, the user's decision; 0: off)")
    a.add_argument("--stack-rule", default=None, choices=("built", "ahead", "bottom", "first", "none"),
                   help="the safety check's stack-order rule (APPROACH_STACK_ORDER; SafetyCheck.stack_order): built "
                        "(standard from 11 December 2026, the user's decision): no aircraft taken out of its hold while "
                        "another holds more than 300 ft below it, and none of a stack given a level at or below one "
                        "ahead of it there; ahead: as built, and among those still on their way to a stack, none given a level at or below one more than 2 NM nearer the fix; bottom: the first part only; first: none taken out before one that began to "
                        "hold there earlier; none: no rule, as before. Not given: the environment variable if set, else "
                        "STACK_RULE")
    a.add_argument("--hold-area", type=float, default=None, metavar="NM",
                   help="the safety check's hold area (APPROACH_HOLD_AREA_NM; SafetyCheck.hold_area_nm): an aircraft "
                        "holding at a fix and any other within this distance of the fix are separated by height alone "
                        "(5 NM, standard from 13 December 2026, the user's decision, after 160 fresh hours: 27 losses "
                        "of separation against 39; 0: off, as before). Not given: the environment variable if set "
                        "(empty: off), else HOLD_AREA_NM")
    a.add_argument("--closure-hold", default=None, metavar="MIN|off",
                   help="the world's closure hold (APPROACH_CLOSURE_HOLD; sim.live): with the runway closed, arrivals "
                        "not yet handed over are held back, as area control would, and handed over in turn one every "
                        "90 seconds from this many minutes before it reopens (5, standard from 17 December 2026, the "
                        "user's decision, after 32 fresh closed-runway hours: 7 losses of separation against 18, at "
                        "half a minute more per arrival; off: every arrival handed over at its time, as before). Not "
                        "given: the environment variable if set (empty: off), else CLOSURE_HOLD_MIN")
    a.add_argument("--dep-band", choices=("on", "off"), default=None,
                   help="the safety check's departure band (APPROACH_DEP_BAND; SafetyCheck.dep_band): a departure "
                        "still climbing is taken to be anywhere between where it is and where its climb takes it, as "
                        "the departure controller may stop it once an arrival is in its way (on, standard from 18 "
                        "December 2026, the user's decision, with the level margin; off: as before). Not given: the "
                        "environment variable if set (1: on, anything else off), else DEP_BAND")
    a.add_argument("--handover-clear", choices=("on", "off"), default=None,
                   help="the world's handover clear of storm cells (APPROACH_HANDOVER_CLEAR; with --crews-avoid and "
                        "storms): an arrival whose way ahead at handover runs into a cell is handed over already on the "
                        "heading its crew would take round it, as if it had been deviating before the boundary (on, "
                        "standard from 17 December 2026, the user's decision, after 100 fresh storm hours: no aircraft "
                        "into a cell against 9, losses of separation level at 8; off: handed over on its heading, as "
                        "before). Not given: the environment variable if set (1: on, anything else off), else "
                        "HANDOVER_CLEAR")
    a.add_argument("--no-closer", choices=("on", "off"), default=None,
                   help="the safety check's no-closer rule (APPROACH_NO_DEEPER; SafetyCheck.no_deeper): where the "
                        "look-ahead already has a loss of separation between two aircraft, an instruction that brings "
                        "them closer at their closest is blocked (on, standard from 15 December 2026, the user's "
                        "decision, after 48 fresh surprise hours each flown twice: 36 losses of separation against "
                        "51 on the same draws, and 48 more hours without harm; off: as before). Not given: the environment "
                        "variable if set (1: on, anything else off), else NO_CLOSER")
    a.add_argument("--stack-steps", action="store_true",
                   help="an aircraft holding at a stack is stepped down a thousand feet where the level below it is "
                        "free, the lowest first, one a stack at a look, as a controller works a stack as a ladder "
                        "(Flight.step_stacks; the rows count the steps)")
    a.add_argument("--draws", type=int, default=TRY_DRAWS, metavar="N",
                   help="with --trying: the sets of crews each change is tried with (TRY_DRAWS, 2 as standard)")
    a.add_argument("--foresight", choices=("on", "off"), default=None,
                   help="whether the safety check and trying's copies read where departures and other traffic really "
                        "went next (APPROACH_FORESIGHT; off, standard from 23 December 2026, the user's decision: they "
                        "are known as on radar and their next minutes are guessed from other days, APPROACH_AHEAD and "
                        "APPROACH_SEEN_S; on: as every flight before). Not given: the environment variables where they "
                        "are set, else the standard")
    a.add_argument("--departure-levels", choices=("on", "off"), default=None,
                   help="with --departure-control: a departure is stopped 1,000 ft clear of an arrival, not wherever it "
                        "is (APPROACH_DEP_LEVELS; on, standard from 23 December 2026, the user's decision; off: as "
                        "before). Not given: the environment variable where it is set, else the standard")
    a.add_argument("--guide", choices=("on", "off"), default=None,
                   help="the traffic guide (APPROACH_TRAFFIC_GUIDE, APPROACH_GUIDE_PAIRS_S, _YIELDS, _SPREAD_S, "
                        "_ROOM_NM and _STEPS_IN_S; "
                        "approach.ai.traffic): the smallest change of level or heading that keeps an arrival clear of "
                        "departures, other traffic and other arrivals (on, standard from 23 December 2026, the user's "
                        "decision; off: as before). Not given: the environment variables where they are set, else the "
                        "standard")
    a.add_argument("--gap-cost", type=float, default=None, metavar="N",
                   help="with --trying: a pair landing too close counts for this much more in a copy for each mile it is "
                        "inside its spacing (APPROACH_GAP_COST; GAP_COST, 3, standard from 27 December 2026, the user's "
                        "decision; 0: however close, the same). Not given: the environment variable where it is set, else "
                        "the standard")
    a.add_argument("--traffic-margin", action=argparse.BooleanOptionalAction, default=TRAFFIC_MARGIN_ON,
                   help="with --trying and --departures or --others: an arrival within half a mile and 300 ft of a "
                        "loss of separation with a departure or the other traffic counts as one in a copy (Trying "
                        "traffic_margin; on, standard from 23 December 2026; --no-traffic-margin: off, as before)")
    a.add_argument("--way-in", action="store_true",
                   help="with --trying: a look for a way straight in. Where a look shows no trouble, an arrival on "
                        "its way to a stack from the approach side is tried straight towards the final approach, "
                        "and is brought in so if the copies come out as safe and quicker")
    a.add_argument("--way-slowed", action="store_true",
                   help="with --way-in: each way straight in is also tried slowed towards the final approach line (no "
                        "more than 220 kt from four minutes before it, 180 kt from two and a half) and turned onto it "
                        "and cleared from 3 NM")
    a.add_argument("--shorter", action="store_true",
                   help="with --trying: a look for a shorter final. Where a look shows no trouble, an aircraft on the "
                        "downwind abreast of 9.3 to 11.5 NM out is tried turned towards the final approach line, and "
                        "is turned if the copies come out as safe and quicker")
    a.add_argument("--quicker", action="store_true",
                   help="with --trying: a look for time. Where a look shows no trouble, an aircraft far out that the "
                        "network is slowing is tried left at its speed, and is if the copies come out as safe and "
                        "quicker")
    a.add_argument("--hurry", action="store_true",
                   help="with --trying: the look for time (as --quicker), and an aircraft above 10,000 ft that is left "
                        "at its speed is told to expedite its descent as well (a trial)")
    a.add_argument("--second-change", action=argparse.BooleanOptionalAction, default=False,
                   help="with --trying: try changes for the aircraft in trouble in any of the copies (not only the "
                        "first), and where the change made leaves other aircraft in trouble, try a second change "
                        "for them, flown together with the first")
    a.add_argument("--test", action="store_true",
                   help="fly the hours kept back for testing (--seed 2026 --sessions 120: the 120 test sessions), to "
                        "report only: the scores are saved and the steps are not")
    a.add_argument("--part", type=int, nargs=2, default=None, metavar=("FROM", "TO"),
                   help="only the sessions numbered FROM to TO-1 of the --sessions asked for (counted from 0, after "
                        "--first), with the same crews in their copies as when all are flown: to carry on a flight "
                        "that was cut short")
    a.add_argument("--out", type=Path, required=True)
    _world_options(a)
    a = sub.add_parser("best", help="practising: keep the best flight of each session from several tries")
    a.add_argument("--tries", type=Path, nargs="+", required=True, help="the flights (fly --out), without .csv or .npz")
    a.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    torch.set_num_threads(1)
    if args.cmd == "teach":
        if args.seed == PRACTICE_SEED:
            raise SystemExit("the practice sessions are not learnt from: another seed")
        if args.pupil is not None and not args.noise and not args.takeover:
            raise SystemExit("--pupil goes with --noise or --takeover: without them the pupil aboard does nothing")
        if args.takeover and (args.pupil is None or args.noise):
            raise SystemExit("--takeover goes with --pupil and no --noise")
        aboard = None if args.pupil is None else load_model(args.pupil)
        rows, samples = fly(aboard, with_changes(with_surprises(
            sessions_of(args.seed, args.sessions, args.first, args.busy,
                        hard=tuple(args.hard) if args.hard else None, splits=args.splits),
            args.seed, args.emergencies, args.rates, args.closures, args.weather,
            picks=tuple(args.emergency_picks)), args.seed, args.changes, tuple(args.change_minutes)),
                            0.0 if args.takeover else 1.0,
                            seed=args.seed, noise=args.noise, drill=args.drill, planner=_planner(args),
                            world=_world(args), crews_avoid=args.weather > 0,
                            takeover=tuple(args.takeover) if args.takeover else None,
                            departures=args.departures, departure_control=args.departure_control,
                            from_handover=args.from_handover, change_holds=args.change_holds,
                            change_carry=args.change_carry,
                            **({"steady": 2.0} if args.takeover else {}))
        save_flight(args.out.with_suffix(""), rows, samples, 1.0, args.noise)
        print("TOTAL", totals(rows))
    elif args.cmd == "best":
        best_of(args.tries, args.out)
    elif args.cmd == "tried":
        tried(args.flights, args.out, around_change_s=args.around_change_s)
    elif args.cmd == "fit":
        data, held = load(args.data, risk=bool(args.risk_weight))
        print(len(data["x"]), "steps,", int(data["m"].sum()), "aircraft-steps to learn from;", len(held.get("x", [])),
              "steps held out")
        tries = load_tried(args.tried) if args.tried else None
        if tries is not None:
            print(len(tries[0]["x"]), "aircraft and kinds of answer with changes tried to learn from;",
                  len(tries[1]["x"]), "kept out")
            start = load_model(args.start) if args.start else None
            if start is not None and len(tries[1]["x"]):
                print("before:", {"tries_kept_out": tried_measure(start, tries[1])})
        fit(data, held, args.out, args.epochs, args.change_weight, args.start, held_weight=args.held_weight,
            risk_weight=args.risk_weight, tries=tries, tried_weight=args.tried_weight, tried_temp=args.tried_temp,
            tried_passes=args.tried_passes, urgent_weight=args.urgent_weight, stack_weight=args.stack_weight,
            seed=args.seed)
    else:
        # the safety check's stack rule (SafetyCheck reads APPROACH_STACK_ORDER; copies flown when trying inherit it)
        # (an environment variable set, even empty, is kept when --stack-rule is not given: empty is no rule)
        if args.stack_rule is not None:
            rule = args.stack_rule
        elif "APPROACH_STACK_ORDER" in os.environ:
            rule = os.environ["APPROACH_STACK_ORDER"] or "none"
        else:
            rule = STACK_RULE
        os.environ["APPROACH_STACK_ORDER"] = "" if rule == "none" else rule
        # the safety check's hold area, the same way (SafetyCheck reads APPROACH_HOLD_AREA_NM)
        if args.hold_area is not None:
            hold_nm = args.hold_area
        elif "APPROACH_HOLD_AREA_NM" in os.environ:
            hold_nm = float(os.environ["APPROACH_HOLD_AREA_NM"] or 0)
        else:
            hold_nm = HOLD_AREA_NM
        os.environ["APPROACH_HOLD_AREA_NM"] = f"{max(0.0, hold_nm):g}"
        # the safety check's no-closer rule, the same way (SafetyCheck reads APPROACH_NO_DEEPER)
        if args.no_closer is not None:
            no_closer = args.no_closer == "on"
        elif "APPROACH_NO_DEEPER" in os.environ:
            no_closer = os.environ["APPROACH_NO_DEEPER"] == "1"
        else:
            no_closer = NO_CLOSER
        os.environ["APPROACH_NO_DEEPER"] = "1" if no_closer else ""
        # the world's closure hold, the same way (LiveSession reads APPROACH_CLOSURE_HOLD; empty is off)
        if args.closure_hold is not None:
            hold = "" if args.closure_hold == "off" else f"{max(0.0, float(args.closure_hold)):g}"
        elif "APPROACH_CLOSURE_HOLD" in os.environ:
            hold = os.environ["APPROACH_CLOSURE_HOLD"]
        else:
            hold = f"{CLOSURE_HOLD_MIN:g}"
        os.environ["APPROACH_CLOSURE_HOLD"] = hold
        # the world's handover clear of storm cells, the same way (env.py reads APPROACH_HANDOVER_CLEAR)
        if args.handover_clear is not None:
            clear = args.handover_clear == "on"
        elif "APPROACH_HANDOVER_CLEAR" in os.environ:
            clear = os.environ["APPROACH_HANDOVER_CLEAR"] == "1"
        else:
            clear = HANDOVER_CLEAR
        os.environ["APPROACH_HANDOVER_CLEAR"] = "1" if clear else ""
        # the safety check's level margin and departure band, the same way (SafetyCheck reads APPROACH_LEVEL_MARGIN_FT
        # where it is given none, and APPROACH_DEP_BAND)
        if args.level_margin is None:
            args.level_margin = (float(os.environ["APPROACH_LEVEL_MARGIN_FT"] or 0)
                                 if "APPROACH_LEVEL_MARGIN_FT" in os.environ else LEVEL_MARGIN_FT)
        os.environ["APPROACH_LEVEL_MARGIN_FT"] = f"{max(0.0, args.level_margin):g}"
        if args.dep_band is not None:
            band = args.dep_band == "on"
        elif "APPROACH_DEP_BAND" in os.environ:
            band = os.environ["APPROACH_DEP_BAND"] == "1"
        else:
            band = DEP_BAND
        os.environ["APPROACH_DEP_BAND"] = "1" if band else ""
        # foresight, the departure rule and the traffic guide, the same way (the world and the Flight read them)
        for given, of in ((args.foresight, lambda on: {k: v for k, v in world_settings(foresight=on).items()
                                                       if k != "APPROACH_DEP_LEVELS"}),
                          (args.departure_levels, lambda on: {"APPROACH_DEP_LEVELS": "1" if on else ""}),
                          (args.guide, guide_settings)):
            if given is not None:
                os.environ.update(of(given == "on"))
        if os.environ.get("APPROACH_FORESIGHT", "0") == "0":  # (with foresight asked for, nothing is guessed)
            for k in ("APPROACH_FORESIGHT", "APPROACH_AHEAD", "APPROACH_SEEN_S"):
                os.environ.setdefault(k, world_settings()[k])
        if args.gap_cost is not None:  # (trying's copies read it)
            os.environ.update(look_settings(args.gap_cost))
        for k, v in {"APPROACH_DEP_LEVELS": world_settings()["APPROACH_DEP_LEVELS"], **guide_settings(),
                     **look_settings()}.items():
            os.environ.setdefault(k, v)
        if args.explore and (args.seed == PRACTICE_SEED or args.test):
            raise SystemExit("the practice and test sessions are not learnt from: another seed to practise on")
        if args.test and args.share:
            raise SystemExit("the test sessions are flown by the pupil alone")
        from approach.live.shadow import network, teacher_of

        model_file = network(args.model)
        looks = [] if args.trying and not args.test else None
        surprise = (None if args.no_surprise_model
                    else args.surprise_model or (KEPT_SURPRISE if str(args.model) == "kept" else None))
        first = (Blend([load_model(model_file)] + [load_model(b) for b in args.blend]) if args.blend
                 else load_model(model_file))
        rows, samples = fly(first if surprise is None
                            else Pair(first, load_model(surprise),
                                      emergencies=args.surprise_for_emergencies and not args.surprise_not_for_emergencies,
                                      changes=args.surprise_for_changes and not args.surprise_not_for_changes),
                            with_surprises(
                                sessions_of(args.seed, args.sessions, args.first, args.busy, test=args.test,
                                            hard=tuple(args.hard) if args.hard else None, splits=args.splits),
                                args.seed, args.emergencies, args.rates, args.closures,
                                picks=tuple(args.emergency_picks)),
                            args.share, seed=args.seed * 7919 + args.first + 1000003 * args.attempt,
                            steady=args.steady, caution=args.caution, explore=args.explore, trying=args.trying,
                            trying_gaps=args.gaps, trying_idle=args.idle, turn_in=args.turn_in,
                            trying_turn_ins=args.turn_ins, part=tuple(args.part) if args.part else None,
                            planner=_planner(args) or teacher_of(model_file), world=_world(args),
                            trying_to_go=args.to_go,
                            trying_margin_nm=args.margin, trying_level_holds=args.level_holds,
                            trying_catch_ft=args.catch_up,
                            trying_second=args.second_change, looks=looks,
                            trying_judge=tuple(args.judge) if args.judge else None, trying_sift=args.sift,
                            trying_quicker="hurry" if args.hurry else args.quicker, trying_way_in=args.way_in,
                            trying_traffic_turns=args.traffic_turns, trying_hold_weight=args.hold_weight,
                            trying_look_soon=args.look_soon, trying_confirm=args.confirm,
                            trying_advice=[load_model(p) for p in args.advice] if args.advice else None,
                            trying_traffic_margin=TRAFFIC_MARGIN if args.traffic_margin else None,
                            stall_guard_s=args.stall_guard * 60.0, avoid=args.avoid, trying_draws=args.draws,
                            stack_steps=args.stack_steps,
                            trying_shorter=args.shorter, level_margin_ft=args.level_margin,
                            trying_way_slowed=args.way_slowed,
                            stack_seen=True if args.stack_seen else None, trying_final_levels=args.final_levels,
                            no_climbs=args.no_climbs,
                            rate=[{"from_s": a * 60.0, "to_s": b * 60.0, "nm": nm,
                                   "told_s": a * 60.0 - args.rate_told * 60.0} for a, b, nm in args.rate or []],
                            emergency=[{"at_s": at * 60.0, "pick": pick} for at, pick in args.emergency or []],
                            trying_priority=args.priority, trying_urgent_weight=args.weigh_emergency,
                            trying_urgent_way=args.emergency_way_in,
                            closed=[{"from_s": a * 60.0, "to_s": b * 60.0, "told_s": a * 60.0 - args.closed_told * 60.0}
                                    for a, b in args.closed or []],
                            storms=args.storms, crews_avoid=args.crews_avoid, stack_order=args.stack_order,
                            change_unseen=args.change_unseen, change_cutoff=args.change_cutoff,
                            change_holds=args.change_holds, change_carry=args.change_carry,
                            departures=args.departures, others=args.others,
                            departure_control=args.departure_control, from_handover=args.from_handover,
                            departures_clear=args.departures_clear,
                            change={"at_s": args.change * 60.0} if args.change is not None else None)
        save_flight(args.out, rows, None if args.test else samples, args.share)
        if looks:  # every look and every change tried, beside the steps (for learning from all that was tried)
            with open(f"{args.out}.looks.jsonl", "w") as f:
                f.writelines(json.dumps(x, separators=(",", ":")) + "\n" for x in looks)
        print("TOTAL", totals(rows))


if __name__ == "__main__":
    main()
