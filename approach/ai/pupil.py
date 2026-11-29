"""The training stage: a network (the pupil) that gives every instruction itself, taught by the planner.

Until now a hand-written planner gave the instructions and the AI adjusted them. Here a network gives them all:
headings, levels, speeds, direct to a stack, hold, cleared for the approach, expedite. It learns from the planner
(the teacher), which is not the end of it: the plan is to copy first, be corrected while flying next, and then
practise against the scores (docs/project-plan.md, "The training stage").

What the pupil learns is each aircraft's STANDING INSTRUCTIONS: what the teacher has it doing after each 10 s step
(on a heading, direct to a stack, holding, cleared for the approach; its cleared level; its speed), not only the
moments an instruction is given. Flying, it speaks whenever what it wants an aircraft to be doing differs from what
that aircraft has been told. So a turn it gives one step late is still the right answer one step later; and when
the pupil flies into a situation the teacher never would, the teacher can still say what each aircraft there should
be doing, which is what the pupil then learns from (correction while flying).

What it sees: one row for each aircraft a controller can see (place relative to the runway and the two stacks,
height, speeds, what it has been told, flags), with attention between the rows. Nothing of the teacher's plan.

    PYTHONPATH=. python -m approach.ai.pupil teach --sessions 100 --seed 3001 --out runs/pupil/teacher.npz
    PYTHONPATH=. python -m approach.ai.pupil fit --data runs/pupil/teacher.npz --out runs/pupil/p0.pt
    PYTHONPATH=. python -m approach.ai.pupil fly --model runs/pupil/p0.pt --sessions 48 --out runs/pupil/p0_practice
    PYTHONPATH=. python -m approach.ai.pupil rounds --dir runs/pupil --rounds 8      # correction while flying

``teach``: the teacher flies training hours alone and every step is kept. ``fly``: the pupil flies, the teacher
beside it marking every step (``--share``: the share of aircraft the teacher controls itself, the pupil having the
rest); scored as the planner alone is scored. Sessions are training hours only: seed 2028's first 48 are the
practice sessions every controller is compared on, and are never learnt from.
"""

from __future__ import annotations

import argparse
import csv
import dataclasses
import math
import random
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn

from approach import wake
from approach.airports import egkk
from approach.instructions import Instruction

FIXES = ("WILLO", "TIMBA")  # the two stacks
N_MAX = 24  # aircraft the pupil can see and instruct at once
MODES = ("none", "heading", "direct WILLO", "direct TIMBA", "hold WILLO", "hold TIMBA", "ils")
N_MODE, N_HDG, N_ALT, N_SPD = len(MODES), 73, 15, 11  # class 0 everywhere: nothing told yet
HEADS = (("mode", N_MODE), ("hdg", N_HDG), ("alt", N_ALT), ("spd", N_SPD))
STAGES = (None, "inbound", "downwind", "base", "cleared")  # the teacher's stage for an aircraft: an extra thing to predict
N_SEEN = 34
N_FEATURES = N_SEEN + N_MODE + 6
PRACTICE_SEED = 2028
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


# ---- what the pupil sees -------------------------------------------------------------------------------------
def features(a: dict, t: float, geo: dict, s: list[int]) -> list[float]:
    """One aircraft's row. ``a``: what a controller sees of it (AircraftView's fields, and ``holding``: whether its
    crew is flying a hold); ``s``: what it has been told."""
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
    return out


N_CUES = 4


def cues(x: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """Four more numbers for each aircraft, worked out from the places in the rows alone (nothing of the teacher's
    plan): its distance to go to the runway by the usual way round (along the final if it is on it; else to the end
    of a downwind 6 NM out on its side, the base leg and an 11 NM final, or straight to the base leg from beyond it);
    how many aircraft have less to go; and the gap in miles to go to the one ahead of it and to the one behind.
    A controller reads the order and the gaps off the screen; without them the first copy turned aircraft in too
    close behind one another (242 go-arounds on the 48 practice sessions, 119 with them)."""
    along, lat, on_loc = x[..., 0] * 40.0, x[..., 1] * 40.0, x[..., 16] > 0.5
    side = torch.where(lat >= 0, 1.0, -1.0)
    via_d = torch.hypot(along - 14.6, lat - 6.0 * side) + 4.61 + 14.0
    via_b = torch.hypot(along - 13.6, lat - 1.5 * side) + 14.0
    togo = torch.where(along >= 13.6, torch.minimum(via_d, via_b), via_d)
    togo = torch.where(on_loc, along.clamp(min=0.0), togo)
    big = torch.full_like(togo, 1e6)
    t = torch.where(mask, togo, big)
    diff = t.unsqueeze(-1) - t.unsqueeze(-2)  # [.., i, j]: how much further i has to go than j
    valid = mask.unsqueeze(-1) & mask.unsqueeze(-2)
    ahead, behind = (diff > 0) & valid, (diff < 0) & valid
    far = big.unsqueeze(-1).expand_as(diff)
    out = torch.stack([togo / 50.0, ahead.sum(-1).float() / 10.0,
                       torch.where(ahead, diff, far).amin(-1).clamp(max=20.0) / 10.0,
                       torch.where(behind, -diff, far).amin(-1).clamp(max=20.0) / 10.0], -1)
    return torch.where(mask.unsqueeze(-1), out, torch.zeros_like(out))


class Pupil(nn.Module):
    """A row for each aircraft in (and the order cues worked out from them), attention between the rows, and for
    each aircraft out: what it should be doing (mode, heading, level, speed), whether to expedite, and (to help it
    learn) the teacher's stage for it."""

    def __init__(self, d: int = 128, layers: int = 3, heads: int = 4, with_cues: bool = True):
        super().__init__()
        self.with_cues = with_cues
        self.inp = nn.Sequential(nn.Linear(N_FEATURES + (N_CUES if with_cues else 0), d), nn.ReLU(), nn.Linear(d, d))
        layer = nn.TransformerEncoderLayer(d, heads, 2 * d, dropout=0.0, batch_first=True, norm_first=True)
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.out = nn.ModuleDict({k: nn.Linear(d, n) for k, n in HEADS})
        self.exp = nn.Linear(d, 1)
        self.stage = nn.Linear(d, len(STAGES))

    def forward(self, x: torch.Tensor, mask: torch.Tensor):
        if self.with_cues:
            x = torch.cat([x, cues(x, mask)], -1)
        h = self.enc(self.inp(x), src_key_padding_mask=~mask)
        return {k: head(h) for k, head in self.out.items()}, self.exp(h).squeeze(-1), self.stage(h)


# ---- flying --------------------------------------------------------------------------------------------------
class Flight:
    """A session's controller: the pupil's instructions for its aircraft, the teacher's for the rest, and the
    teacher's standing instructions for every aircraft kept as the marks of each step. ``model`` None: the teacher
    controls every aircraft."""
    name = "pupil"

    def __init__(self, model, teacher, runway: str, session, share: float, rng: random.Random):
        self.model, self.teacher, self.session, self.rng = model, teacher, session, rng
        self.share = 1.0 if model is None else share
        self.geo = geometry(runway)
        self.done, self.want = Standing(self.geo), Standing(self.geo)  # as told; as the teacher would have it
        self.owner: dict[str, str] = {}
        self.expediting: dict[str, bool] = {}  # the teacher has it expediting
        self.marked: dict[int, tuple] = {}  # an instruction of the teacher's this look -> what it changed in its marks
        self.undo: dict[int, tuple] = {}  # an instruction sent this look -> what its aircraft had been told before
        self.mine: set[int] = set()  # the pupil's instructions sent this look
        self.open = None  # the step whose marks are still to be set
        self.samples: list[dict] = []
        self.blocked = self.spoken = 0
        for e in session.log.events:  # a session's first minutes are the planner's (until an aircraft is in the
            if e.get("kind") == "instruction":  # sequence): what it told the aircraft then is standing too
                self.done.apply(e["cs"], e["instr"], e["value"])
                self.want.apply(e["cs"], e["instr"], e["value"])
                if e["instr"] == "expedite":
                    self.expediting[e["cs"]] = True

    def owned_by(self, cs: str) -> str:
        if cs not in self.owner:
            self.owner[cs] = "teacher" if self.rng.random() < self.share else "pupil"
        return self.owner[cs]

    def teacher_says(self, instr: Instruction) -> None:
        """An instruction of the teacher's given outside its looks (the training world gives the planner's speeds
        and its turns at each step): a mark for every aircraft, passed on for those the teacher controls."""
        self._mark(instr)
        if self.owned_by(instr.callsign) == "teacher":
            ok, _ = self.session.instruct(instr)
            if ok:
                self.done.apply(instr.callsign, instr.kind, instr.value)

    def _mark(self, instr: Instruction) -> None:
        self.marked[id(instr)] = self.want.apply(instr.callsign, instr.kind, instr.value)
        if instr.kind == "expedite":
            self.expediting[instr.callsign] = True

    def on_event(self, event: dict) -> None:
        if event.get("kind") == "blocked":  # not passed on: what it changed is taken back
            instr = event["instruction"]
            if id(instr) in self.undo:
                self.done.take_back(instr.callsign, self.undo.pop(id(instr)))
            if id(instr) in self.mine:
                self.blocked += 1
                return  # the pupil's own: nothing for the teacher to know
            if id(instr) in self.marked:
                self.want.take_back(instr.callsign, self.marked.pop(id(instr)))
        self.teacher.on_event(event)

    def decide(self, t: float, views: list) -> list[Instruction]:
        step = int(t) % 10 == 0
        if step and self.open is not None:  # the last step's marks: what the teacher has each aircraft doing now
            k, callsigns = self.open
            for i, cs in enumerate(callsigns):
                k["y"][i] = self.want.get(cs)
                k["exp"][i] = float(self.expediting.get(cs, False))
            self.samples.append(k)
            self.open = None
        told = self.teacher.decide(t, views)
        out: list[Instruction] = []
        self.undo, self.mine, self.marked = {}, set(), {}
        if step and views:
            vs = views[:N_MAX]
            pilots = self.session.world.pilots
            k = {"x": np.zeros((N_MAX, N_FEATURES), dtype=np.float32), "m": np.zeros(N_MAX, dtype=bool),
                 "y": np.zeros((N_MAX, 4), dtype=np.int64), "prev": np.zeros((N_MAX, 4), dtype=np.int64),
                 "exp": np.zeros(N_MAX, dtype=np.float32), "stage": np.zeros(N_MAX, dtype=np.int64),
                 "own": np.zeros(N_MAX, dtype=bool)}
            for i, v in enumerate(vs):
                self.done.seen(v.cs, v.phase)
                self.want.seen(v.cs, v.phase)
                a = dataclasses.asdict(v)
                a["holding"] = getattr(pilots.get(v.cs), "hold_fix", None) is not None
                s = self.done.get(v.cs)
                k["x"][i], k["m"][i], k["prev"][i] = features(a, t, self.geo, s), True, s
                k["own"][i] = self.owned_by(v.cs) == "pupil"
                plan = self.teacher.plans.get(v.cs)
                k["stage"][i] = STAGES.index(plan.stage) if plan is not None and plan.stage in STAGES else 0
                level = self.want.get(v.cs)[2]
                if self.expediting.get(v.cs) and level and v.alt_ft <= (level + 1) * 1000 + 300:
                    self.expediting[v.cs] = False  # down at the level the teacher gave it
            if self.model is not None:
                with torch.no_grad():
                    logits, exp, _ = self.model(torch.from_numpy(k["x"][None]), torch.from_numpy(k["m"][None]))
                for i, v in enumerate(vs):
                    if self.owner[v.cs] != "pupil":
                        continue
                    want = [int(logits[h][0, i].argmax()) for h, _ in HEADS]
                    for kind, value in instructions(want, bool(exp[0, i] > 0), self.done.get(v.cs), v, self.geo):
                        instr = Instruction(v.cs, kind, value)
                        out.append(instr)
                        self.mine.add(id(instr))
            self.open = (k, [v.cs for v in vs])
        for instr in told:  # the teacher's: its marks for every aircraft, and passed on for those it controls
            self._mark(instr)
            if self.owned_by(instr.callsign) == "teacher":
                out.append(instr)
        for instr in out:
            self.undo[id(instr)] = self.done.apply(instr.callsign, instr.kind, instr.value)
        self.spoken += len(self.mine)
        return out


def sessions_of(seed: int, count: int, first: int = 0) -> list[dict]:
    """Training sessions drawn as every other run draws them (approach.ai.lookahead): an hour of real traffic, where
    in it to start, and the crews."""
    from approach.ai.env import training_hours

    rng, hours = random.Random(seed), training_hours()
    return [{"id": k, "hour": rng.choice(hours), "offset_s": rng.uniform(0, 3600), "pilot_seed": rng.randrange(1 << 30)}
            for k in range(first + count)][first:]


def fly(model, sessions: list[dict], share: float = 0.0, seed: int = 0, planner: dict | None = None,
        log=print) -> tuple[list[dict], dict]:
    """Fly sessions (``model`` None: the teacher alone) and return each one's scores, counted as the planner alone's
    are (approach.ai.lookahead.fly_session), and every step with the teacher's marks."""
    from approach.ai.lookahead import N_MAX as ENV_N_MAX, LookAheadEnv
    from approach.ai.train import episode_row
    from approach.live.shadow import PLANNER

    env = LookAheadEnv(hours=[s["hour"] for s in sessions], planner=PLANNER if planner is None else planner,
                       pilots="drifting_handover", go_arounds="no_descent")
    rows, samples, rng = [], [], random.Random(seed)
    for n, s in enumerate(sessions):
        t0 = time.time()
        env.reset(options={"hour": s["hour"], "offset_s": s["offset_s"], "pilot_seed": s["pilot_seed"], "teacher": True})
        sess = env.session
        ctl = Flight(model, sess.controller, sess.log.meta.get("runway"), sess, share, rng)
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
        done = False
        while not done:
            _, _, done, _, info = env.step(np.zeros(3 * ENV_N_MAX, dtype=np.int64))
        row = episode_row(info)
        rows.append({"session": s["id"], "runway": ctl.geo["runway"],
                     **{k: row[k] for k in ("arrivals", "landed", "separation_losses", "go_arounds",
                                            "gaps_inside_minimum", "minutes_per_arrival_all")},
                     "pupil_aircraft": sum(1 for o in ctl.owner.values() if o == "pupil"),
                     "pupil_instructions": ctl.spoken, "pupil_blocked": ctl.blocked})
        for k in ctl.samples:
            k["sid"] = np.int64(n)
        samples += ctl.samples
        log(rows[-1], f"{time.time() - t0:.0f} s")
    return rows, {k: np.stack([s[k] for s in samples]) for k in samples[0]}


def totals(rows: list[dict]) -> dict:
    a = sum(int(r["arrivals"] or 0) for r in rows)  # (a session with no arrivals has no minutes per arrival)
    out = {k: sum(int(r[k] or 0) for r in rows) for k in ("arrivals", "landed", "separation_losses", "go_arounds",
                                                            "gaps_inside_minimum", "pupil_instructions", "pupil_blocked")}
    out["minutes_per_arrival"] = round(sum(float(r["minutes_per_arrival_all"] or 0) * int(r["arrivals"] or 0)
                                           for r in rows) / max(a, 1), 2)
    return out


def save_flight(prefix: Path, rows: list[dict], samples: dict, share: float) -> None:
    prefix.parent.mkdir(parents=True, exist_ok=True)
    with open(f"{prefix}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    np.savez_compressed(f"{prefix}.npz", share=share, **samples)


# ---- learning ------------------------------------------------------------------------------------------------
def load(paths: list[Path]) -> tuple[dict, dict]:
    """Steps to learn from and steps held out to measure on: every tenth session the teacher flew alone."""
    train, held = [], []
    for p in paths:
        z = dict(np.load(p))
        share = float(z.pop("share", 0.0))
        out = (z["sid"] % 10 == 0) if share >= 1.0 else np.zeros(len(z["sid"]), dtype=bool)
        train.append({k: v[~out] for k, v in z.items()})
        if out.any():
            held.append({k: v[out] for k, v in z.items()})
    join = lambda sets: {k: np.concatenate([s[k] for s in sets]) for k in sets[0]} if sets else {}  # noqa: E731
    return join(train), join(held)


def fit(data: dict, held: dict, out: Path, epochs: int = 12, change_weight: float = 10.0, start: Path | None = None,
        threads: int = 2, log=print) -> Pupil:
    """Teach the pupil the marks: for each aircraft at each step, what it should be doing after it. The steps where
    that changes (an instruction is due) count ``change_weight`` times: they are few, and they are the ones that
    matter."""
    torch.set_num_threads(threads)
    torch.manual_seed(0)
    np.random.seed(0)
    model = Pupil() if start is None else load_model(start)
    model.train()
    n = len(data["x"])
    opt = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=1.5e-3 if start is None else 6e-4,
                                                total_steps=epochs * (n // 256 + 1))
    T = torch.from_numpy

    def loss_of(d, idx):
        x, m, y, prev = T(d["x"][idx]), T(d["m"][idx]), T(d["y"][idx]), T(d["prev"][idx])
        logits, exp, stage = model(x, m)
        total = 0.0
        for i, (k, _) in enumerate(HEADS):
            w = (1.0 + (change_weight - 1.0) * (y[..., i] != prev[..., i]).float())[m]
            total = total + (nn.functional.cross_entropy(logits[k][m], y[..., i][m], reduction="none") * w).sum() / w.sum()
        total = total + nn.functional.binary_cross_entropy_with_logits(exp[m], T(d["exp"][idx])[m])
        return total + 0.3 * nn.functional.cross_entropy(stage[m], T(d["stage"][idx])[m]), logits

    for ep in range(epochs):
        perm, tot, t0 = np.random.permutation(n), 0.0, time.time()
        for i in range(0, n, 256):
            idx = np.sort(perm[i:i + 256])
            loss, _ = loss_of(data, idx)
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            tot += float(loss) * len(idx)
        last = ep + 1 == epochs
        log(f"epoch {ep + 1}: loss {tot / n:.4f} ({time.time() - t0:.0f} s)",
            measure(model, held) if held and (last or ep % 2) else "")
        out.parent.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), out)
    return model


def measure(model: Pupil, d: dict) -> dict:
    """On held-out steps the teacher flew: of those where it changed what an aircraft is doing, the share the pupil
    gets exactly; and of those where it did not, how often the pupil would have spoken."""
    model.eval()
    hit = np.zeros((len(HEADS), 4))
    with torch.no_grad():
        for i in range(0, len(d["x"]), 512):
            sl = slice(i, i + 512)
            logits, _, _ = model(torch.from_numpy(d["x"][sl]), torch.from_numpy(d["m"][sl]))
            m = d["m"][sl]
            for j, (k, _) in enumerate(HEADS):
                pred, y, prev = logits[k].argmax(-1).numpy(), d["y"][sl][..., j], d["prev"][sl][..., j]
                c = (y != prev) & m
                hit[j] += [(pred[c] == y[c]).sum(), c.sum(), ((pred != prev) & (pred != 0) & ~c & m).sum(), (~c & m).sum()]
    model.train()
    return {k: {"changes_right_pct": round(100 * hit[j][0] / max(hit[j][1], 1)), "changes": int(hit[j][1]),
                "speaks_unasked_pct": round(100 * hit[j][2] / max(hit[j][3], 1), 2)} for j, (k, _) in enumerate(HEADS)}


def load_model(path: Path) -> Pupil:
    """A saved pupil, with or without the order cues (told from the width of its first layer)."""
    state = torch.load(path)
    model = Pupil(with_cues=state["inp.0.weight"].shape[1] > N_FEATURES)
    model.load_state_dict(state)
    model.eval()
    return model


# ---- command line --------------------------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("teach", help="the teacher flies training sessions alone; every step is kept")
    a.add_argument("--sessions", type=int, default=100)
    a.add_argument("--seed", type=int, default=3001)
    a.add_argument("--first", type=int, default=0)
    a.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("fit", help="teach the pupil the marks")
    a.add_argument("--data", type=Path, nargs="+", required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--start", type=Path, default=None, help="a pupil to go on from")
    a.add_argument("--epochs", type=int, default=12)
    a.add_argument("--change-weight", type=float, default=10.0)
    a = sub.add_parser("fly", help="the pupil flies, the teacher marking every step")
    a.add_argument("--model", type=Path, required=True)
    a.add_argument("--sessions", type=int, default=48)
    a.add_argument("--seed", type=int, default=PRACTICE_SEED)
    a.add_argument("--first", type=int, default=0)
    a.add_argument("--share", type=float, default=0.0, help="the share of aircraft the teacher controls itself")
    a.add_argument("--out", type=Path, required=True)
    a = sub.add_parser("rounds", help="correction while flying: fly, be marked, learn, again")
    a.add_argument("--dir", type=Path, required=True, help="holds teacher.npz and p0.pt; rounds are added to it")
    a.add_argument("--rounds", type=int, default=8)
    a.add_argument("--sessions", type=int, default=50)
    a.add_argument("--shares", type=float, nargs="*", default=[0.3, 0.2, 0.1])
    a.add_argument("--epochs", type=int, default=6)
    a.add_argument("--practice-every", type=int, default=2)
    args = ap.parse_args()
    torch.set_num_threads(1)
    if args.cmd == "teach":
        if args.seed == PRACTICE_SEED:
            raise SystemExit("the practice sessions are not learnt from: another seed")
        rows, samples = fly(None, sessions_of(args.seed, args.sessions, args.first))
        save_flight(args.out.with_suffix(""), rows, samples, 1.0)
        print("TOTAL", totals(rows))
    elif args.cmd == "fit":
        data, held = load(args.data)
        print(len(data["x"]), "steps,", int(data["m"].sum()), "aircraft-steps to learn from;", len(held.get("x", [])),
              "steps held out")
        fit(data, held, args.out, args.epochs, args.change_weight, args.start)
    elif args.cmd == "fly":
        rows, samples = fly(load_model(args.model), sessions_of(args.seed, args.sessions, args.first), args.share,
                            seed=args.seed * 7919 + args.first)
        save_flight(args.out, rows, samples, args.share)
        print("TOTAL", totals(rows))
    else:
        d = args.dir
        for i in range(1, args.rounds + 1):
            share = args.shares[i - 1] if i <= len(args.shares) else 0.0
            if not (d / f"f{i}.npz").exists():
                rows, samples = fly(load_model(d / f"p{i - 1}.pt"), sessions_of(5000 + i, args.sessions), share, seed=i)
                save_flight(d / f"f{i}", rows, samples, share)
                print(f"round {i}: flown with the teacher on {share:.0%} of aircraft:", totals(rows), flush=True)
            if not (d / f"p{i}.pt").exists():
                data, held = load([d / "teacher.npz"] + [d / f"f{k}.npz" for k in range(1, i + 1)])
                fit(data, held, d / f"p{i}.tmp.pt", args.epochs, start=d / f"p{i - 1}.pt")
                (d / f"p{i}.tmp.pt").rename(d / f"p{i}.pt")
            if i % args.practice_every == 0 and not (d / f"e{i}.csv").exists():
                rows, samples = fly(load_model(d / f"p{i}.pt"), sessions_of(PRACTICE_SEED, 48), seed=PRACTICE_SEED)
                save_flight(d / f"e{i}", rows, samples, 0.0)
                print(f"round {i}: the 48 practice sessions, alone:", totals(rows), flush=True)


if __name__ == "__main__":
    main()
