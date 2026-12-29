"""The Gatwick approach-control benchmark: fly any controller on the 120 test hours of real traffic, in the world our AI
is tested in, and score it against the real controllers on the same hours by the same code.

    python -m approach.benchmark fly --entrant rules --out runs/benchmark/rules --workers 4
    python -m approach.benchmark fly --entrant mypackage.mymodule:MyController --out runs/benchmark/mine
    python -m approach.benchmark real                      (once: the real controllers' rows, kept in the repo)
    python -m approach.benchmark table runs/benchmark/rules.csv runs/benchmark/mine.csv

An entrant is a class derived from approach.controllers.base.Controller whose constructor takes the airport and the
runway in use (approach.controllers.rules.RulesController is a worked example). Every 5 seconds the session calls its
decide(t, views) with what the radar shows and passes on the instructions it returns. Each session is one real hour:
the arrivals handed over in it, each at its real time, place, level and speed, with the crews drawn as in every test
flight; Gatwick's real departures released between the landings and stopped by a departure controller; the other real
traffic near Gatwick replayed (TEST below). Everything an entrant says goes through the same safety check as our AI's
instructions (approach.controllers.safety.SafetyCheck, with the rules standard on 18 December 2026: SAFETY), which
refuses an instruction that would lead to a loss of separation in the next two minutes.

What is scored, for each session and in total: arrivals landed, losses of separation (between arrivals, with a
departure, with other traffic), go-arounds, pairs that landed inside the spacing, minutes per arrival from handover to
touchdown, and how long departures waited. The real controllers' figures come from the real tracks of the same hours,
scored by the same code (approach.ai.evaluate.real_rows; approach.data.other_traffic.real_losses_with_traffic): a count
of closeness, which knows nothing of how two aircraft were kept apart (visual separation, the tower).
"""

from __future__ import annotations

import argparse
import csv
import importlib
import json
import os
import time
from datetime import datetime, timezone
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL_CSV = ROOT / "runs" / "benchmark" / "real_controllers.csv"
OUR_AI_CSV = ROOT / "runs" / "pupil" / "test120_47_standard_21_december.csv"  # our AI, the standard of 21 December

# The test hours: 120 sessions drawn from the test days with seed 2026 (approach.ai.pupil.sessions_of), never used to
# teach or choose anything; each an hour of real traffic from a drawn start minute, with its crews.
TEST = {"seed": 2026, "count": 120}
# The world: crews that descend and slow down as real ones do, and come down as fast as their distance asks when cleared
# for the approach (the trial world); Gatwick's departures and the departure controller; the other traffic; every
# arrival in the controller's hands from its handover (approach.ai.pupil.fly, as the AI's test run is flown).
WORLD = {"descents": "by_speed", "slowing": "needed", "pressed": "needed"}
SESSION_OPTIONS = {"departures": True, "departure_control": True, "departures_clear": True, "others": True,
                   "from_handover": True}
COLUMNS = ["session", "runway", "arrivals", "landed", "separation_losses", "losses_with_departures",
           "losses_with_others", "close_calls", "close_calls_120", "close_calls_133", "close_calls_150", "go_arounds",
           "gaps_inside_minimum", "minutes_per_arrival_all", "departures_due", "departures_gone", "departure_wait_min",
           "instructions", "blocked", "seconds"]


def safety_settings() -> dict[str, str]:
    """The safety check's rules and the world's as the standard has them (the wake spacing as of 29 December 2026) (environment variables read
    by approach.controllers.safety.SafetyCheck and the world), the same for every entrant and for our AI: without
    foresight of where departures and other traffic go next, and departures stopped clear of the arrivals."""
    from approach.ai import pupil as P

    return {"APPROACH_STACK_ORDER": P.STACK_RULE, "APPROACH_HOLD_AREA_NM": f"{P.HOLD_AREA_NM:g}",
            "APPROACH_NO_DEEPER": "1" if P.NO_CLOSER else "", "APPROACH_CLOSURE_HOLD": f"{P.CLOSURE_HOLD_MIN:g}",
            "APPROACH_HANDOVER_CLEAR": "1" if P.HANDOVER_CLEAR else "",
            "APPROACH_LEVEL_MARGIN_FT": f"{P.LEVEL_MARGIN_FT:g}", "APPROACH_DEP_BAND": "1" if P.DEP_BAND else "",
            "APPROACH_WAKE_OFFICIAL": "1",  # (approach.wake.official)
            **P.world_settings()}


def _all_test_sessions() -> list[dict]:
    from approach.ai.pupil import sessions_of

    return sessions_of(TEST["seed"], TEST["count"], test=True)


def test_sessions() -> list[dict]:
    return _all_test_sessions()


def load_entrant(spec: str):
    """The entrant's class from "module:Class", or "rules" for the rules controller (a worked example)."""
    if spec == "rules":
        from approach.controllers.rules import RulesController

        return RulesController
    module, _, name = spec.partition(":")
    if not name:
        raise SystemExit(f"--entrant {spec!r}: give it as package.module:ClassName (or rules)")
    return getattr(importlib.import_module(module), name)


def fly_session(entrant, session: dict) -> dict:
    """Fly one test session with the entrant in charge of every arrival, and score it."""
    import numpy as np

    from approach.ai.lookahead import N_MAX, LookAheadEnv
    from approach.ai.train import episode_row
    from approach.live.shadow import FIRST_TEACHER
    from approach.ai.pupil import LEVEL_MARGIN_FT

    os.environ.update(safety_settings())
    t0 = time.time()
    env = LookAheadEnv(hours=[session["hour"]], planner=FIRST_TEACHER, pilots="drifting_handover",
                       go_arounds="no_descent", level_margin_ft=LEVEL_MARGIN_FT, stack_seen=None, **WORLD)
    env.reset(options={"hour": session["hour"], "offset_s": session["offset_s"], "teacher": True,
                       "pilot_seed": session["pilot_seed"], **SESSION_OPTIONS})
    sess = env.session
    runway = sess.log.meta.get("runway")
    sess.controller = entrant(env.airport, runway)

    def silent(action, env=env) -> float:  # the training world's own planner says nothing: the entrant controls all
        env._downwind = set()
        return 0.0

    env._act = silent
    done, info = False, {}
    while not done:
        _, _, done, _, info = env.step(np.zeros(3 * N_MAX, dtype=np.int64))
    row = episode_row(info)
    dep = info.get("departures") or {}
    return {"session": session["id"], "runway": runway,
            **{k: row[k] for k in ("arrivals", "landed", "separation_losses", "go_arounds", "gaps_inside_minimum",
                                   "minutes_per_arrival_all")},
            "close_calls": row.get("close_calls", ""),
            **{k: row.get(k, "") for k in ("close_calls_120", "close_calls_133", "close_calls_150")},
            "losses_with_departures": info["counts"].get("losses_with_departures", 0),
            "losses_with_others": info["counts"].get("losses_with_others", 0),
            "departures_due": dep.get("departures_due", ""), "departures_gone": dep.get("departures_gone", ""),
            "departure_wait_min": dep.get("departure_wait_min", ""),
            "instructions": sum(1 for e in sess.log.events if e.get("kind") == "instruction"),
            "blocked": sum(1 for e in sess.log.events if e.get("kind") == "blocked"),
            "seconds": round(time.time() - t0)}


def _fly_one(job: tuple[str, dict]) -> dict:
    spec, session = job
    return fly_session(load_entrant(spec), session)


def take_lock(path: Path) -> Path:
    """<out>.lock with this process's number in it, so that no two runs write to one file: refused while the process
    named in an existing lock is alive; a lock left by one that is not is taken over."""
    lock = path.with_suffix(".lock")
    if lock.exists():
        try:
            pid = int(lock.read_text().strip() or 0)
            os.kill(pid, 0)
        except (ValueError, ProcessLookupError, PermissionError):
            lock.unlink(missing_ok=True)
        else:
            raise SystemExit(f"another run (process {pid}) is writing to {path}")
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)
    return lock


def fly(spec: str, out: Path, workers: int = 1, part: tuple[int, int] | None = None, log=print) -> list[dict]:
    """Fly the entrant on the test sessions (``part``: only those numbered from..to-1), writing <out>.csv as each
    session finishes, so that a run cut short carries on where it stopped."""
    sessions = test_sessions()
    if part:
        sessions = sessions[part[0]:part[1]]
    path = out.with_suffix(".csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = take_lock(path)
    try:
        return _fly(spec, path, sessions, workers, log)
    finally:
        lock.unlink(missing_ok=True)


def _fly(spec: str, path: Path, sessions: list[dict], workers: int, log) -> list[dict]:
    done = {}
    if path.exists():
        done = {int(r["session"]): r for r in csv.DictReader(open(path))}
    todo = [s for s in sessions if s["id"] not in done]
    load_entrant(spec)  # (fails here, not in a worker, if it can't be loaded)
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        if new:
            w.writeheader()
        with Pool(max(1, workers)) as pool:
            for row in pool.imap_unordered(_fly_one, [(spec, s) for s in todo]):
                w.writerow(row)
                f.flush()
                done[int(row["session"])] = row
                log(f"session {row['session']}: landed {row['landed']}/{row['arrivals']}, losses "
                    f"{row['separation_losses']}+{row['losses_with_departures']}+{row['losses_with_others']}, "
                    f"go-arounds {row['go_arounds']}, {row['minutes_per_arrival_all']} min ({len(done)} done)")
    return list(done.values())


def real(out: Path = REAL_CSV, log=print) -> list[dict]:
    """The real controllers on the test sessions, scored by the same code, written to ``out``."""
    from datetime import date

    from approach.airports import egkk
    from approach.data import other_traffic
    from approach.data.arrivals import load_day
    from approach.data.real_sessions import real_session

    sessions, airport, days = test_sessions(), egkk.load(), {}
    rows = []
    for s in sessions:  # (as approach.ai.evaluate.real_rows scores them, with the close calls and the other traffic)
        d, h = s["hour"]
        if d not in days:
            days[d] = load_day(date.fromisoformat(d), "EGKK")
        start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + s["offset_s"]
        rlog = real_session(days[d], airport, start, start + 3600)
        sc = rlog.scores
        traffic = other_traffic.real_losses_with_traffic(d, airport, start, start + 3600)
        rows.append({"session": s["id"], "runway": rlog.meta.get("runway", ""), "arrivals": traffic.get("arrivals", ""),
                     "landed": sc.get("landed", 0), "separation_losses": sc.get("separation_losses", 0),
                     "losses_with_departures": traffic.get("losses_with_departures", 0),
                     "losses_with_others": traffic.get("losses_with_others", 0),
                     "close_calls": sc.get("close_calls", 0),
                     **{k: sc.get(k, 0) for k in ("close_calls_120", "close_calls_133", "close_calls_150")},
                     "go_arounds": sum(1 for e in rlog.events if e.get("kind") == "go_around"),
                     "gaps_inside_minimum": "", "minutes_per_arrival_all": sc.get("minutes_per_arrival", ""),
                     "departures_due": "", "departures_gone": "", "departure_wait_min": "", "instructions": "",
                     "blocked": "", "seconds": ""})
        log(f"session {s['id']}: {rows[-1]}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    return rows


def totals(rows: list[dict]) -> dict:
    """A run's totals: sums, minutes per arrival over every arrival, departures' mean wait over every departure."""
    def num(r, k):
        v = r.get(k, "")
        return float(v) if v not in ("", None) else None

    out = {"sessions": len(rows)}
    for k in ("arrivals", "landed", "separation_losses", "losses_with_departures", "losses_with_others", "close_calls",
              "go_arounds", "gaps_inside_minimum"):
        vals = [num(r, k) for r in rows]
        out[k] = int(sum(v for v in vals if v is not None)) if any(v is not None for v in vals) else None
    weights = [(num(r, "minutes_per_arrival_all"), num(r, "arrivals") or num(r, "landed")) for r in rows]
    weights = [(m, n) for m, n in weights if m is not None and n]
    out["minutes_per_arrival"] = round(sum(m * n for m, n in weights) / sum(n for _, n in weights), 2) if weights else None
    deps = [(num(r, "departure_wait_min"), num(r, "departures_gone")) for r in rows]
    deps = [(m, n) for m, n in deps if m is not None and n]
    out["departure_wait_min"] = round(sum(m * n for m, n in deps) / sum(n for _, n in deps), 2) if deps else None
    return out


def table(paths: list[Path], log=print) -> list[tuple[str, dict]]:
    """The runs given, with our AI and the real controllers, on the sessions all of them flew."""
    runs = []
    for name, p in [("Real controllers", REAL_CSV), ("Our AI (21 December, with foresight)", OUR_AI_CSV)] + [(Path(p).stem, Path(p))
                                                                                              for p in paths]:
        if Path(p).exists():
            runs.append((name, {int(r["session"]): r for r in csv.DictReader(open(p))}))
        elif name == "Real controllers":
            log(f"(no {REAL_CSV}: python -m approach.benchmark real)")
    common = sorted(set.intersection(*(set(r) for _, r in runs))) if runs else []
    head = ("| Controller | Sessions | Landed | Losses of separation (arrivals / departures / other traffic) | "
            "Close calls | Go-arounds | Pairs inside the spacing | Minutes per arrival | Departure wait (min) |")
    log(head)
    log("| " + " | ".join(["---"] * 9) + " |")
    out = []
    for name, rows in runs:
        t = totals([rows[k] for k in common])
        dash = lambda v: "" if v is None else v  # noqa: E731
        log(f"| {name} | {t['sessions']} | {dash(t['landed'])} of {dash(t['arrivals']) or '?'} | "
            f"{dash(t['separation_losses'])} / {dash(t['losses_with_departures'])} / {dash(t['losses_with_others'])} | "
            f"{dash(t['close_calls'])} | {dash(t['go_arounds'])} | {dash(t['gaps_inside_minimum'])} | {dash(t['minutes_per_arrival'])} | "
            f"{dash(t['departure_wait_min'])} |")
        out.append((name, t))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("fly", help="fly an entrant on the 120 test hours")
    a.add_argument("--entrant", required=True, help="package.module:ClassName, or rules")
    a.add_argument("--out", type=Path, required=True, help="where its rows go (<out>.csv)")
    a.add_argument("--workers", type=int, default=1)
    a.add_argument("--part", type=int, nargs=2, default=None, metavar=("FROM", "TO"))
    a = sub.add_parser("real", help="the real controllers' rows on the test hours (kept in the repo)")
    a.add_argument("--out", type=Path, default=REAL_CSV)
    a = sub.add_parser("table", help="compare runs with our AI and the real controllers")
    a.add_argument("runs", type=Path, nargs="*")
    args = ap.parse_args()
    if args.cmd == "fly":
        rows = fly(args.entrant, args.out, args.workers, tuple(args.part) if args.part else None)
        print(json.dumps(totals(rows)))
    elif args.cmd == "real":
        rows = real(args.out)
        print(json.dumps(totals(rows)))
    else:
        table(args.runs)


if __name__ == "__main__":
    main()
