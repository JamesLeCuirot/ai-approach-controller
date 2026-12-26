"""Score a session log with the plan's measures (the same for every controller)."""

from __future__ import annotations

import math
from collections import defaultdict

from approach import wake
from approach.airports.model import Airport
from approach.session import SessionLog

LABELS = {
    "arrivals": "Arrivals",
    "landed": "Landed",
    "separation_losses": "Losses of separation",
    "close_calls": "Close calls (pairs within 4 NM, 3.3 on final, and under 1,000 ft)",
    "wake_violations": "Wake spacing below minimum",
    "min_spacing_nm": "Closest spacing at runway (NM)",
    "mean_spacing_nm": "Average spacing at runway (NM)",
    "track_miles_per_arrival": "Track miles per arrival",
    "minutes_per_arrival": "Minutes from release to landing",
    "minutes_per_arrival_all": "Minutes from release to landing, or to the end for those still flying",
    "instructions": "Instructions",
    "instructions_per_arrival": "Instructions per arrival",
    "safety_blocks": "Blocked by safety check",
    "go_arounds": "Go-arounds",
    "left_rma": "Aircraft that left the RMA",
    "minutes_outside_rma": "Minutes outside the RMA after entering it",
    "below_minimum_altitude": "Aircraft below the minimum altitude",
    "stable_at_1000ft_pct": "Stable at 1,000 ft (%)",
}


RADAR_MIN_NM = 3.0
FINAL_MIN_NM = 2.5  # same final approach track within 10 NM of the threshold (UK/EASA AMC1 ATS.TR.210(c)(2))
FINAL_RANGE_NM = 10.0
VERTICAL_MIN_FT = 1000
VERTICAL_TOLERANCE_FT = 100  # ADS-B altitudes come in 25 ft steps and aircraft settle onto a level: allow for it
HORIZONTAL_TOLERANCE_NM = 0.1  # ADS-B positions and 4-second frames: a pair at 2.95 NM is at the limit, not under it
RUNWAY_ZONE_NM = 2.0  # inside this on final (or past the threshold) the tower's runway rules apply, not radar separation
RMA_TOLERANCE_NM = 1.0  # outside the RMA by more than this counts as leaving it
# A close call: a pair of arrivals less than the vertical minimum apart (as a loss of separation is counted) that came
# within this many times its horizontal minimum, 3.3 NM (2.75 NM when both are established on final within 10 NM),
# away from the runway. Every pair that lost separation is one. Chosen on 21 December 2026 among four bands (1.1,
# 1.2, 4/3 and 1.5 of the minimum) on the 32 change hours (runs/pupil/yardstick): with the AI's look-ahead and
# without it (losses of separation 6 against 121), this band told the two apart most clearly (40 close calls against
# 151; t 7.1 hour by hour, against 5.5 for the losses themselves), went with the losses most closely (correlation
# 0.80 hour by hour) and moved little on chance alone (40 against 52 with the look-ahead's draws changed).
CLOSE_CALL_RATIO = 1.1
# The wider bands, counted beside it (score's close_calls_<band>, the band in hundredths of the minimum).
CLOSE_CALL_BANDS = (1.2, 4.0 / 3.0, 1.5)
# Close calls between an arrival and a departure or the other traffic (stage 3), in the same bands of 3 NM.
TRAFFIC_BANDS = (CLOSE_CALL_RATIO, *CLOSE_CALL_BANDS)


def close_traffic_key(band: float) -> str:
    """The name a band's close calls with other traffic are counted under: close_traffic, close_traffic_120 ..."""
    return "close_traffic" if band == CLOSE_CALL_RATIO else f"close_traffic_{round(100 * band)}"



def _near_runway(a: dict, airport: Airport, runway: str) -> bool:
    along, lateral = airport.runway_frame(runway, a["x"], a["y"])
    return along < RUNWAY_ZONE_NM and abs(lateral) < 1.0 and a["alt"] < airport.runways[runway].elevation_ft + 1000


def _minimum_nm(a: dict, b: dict, airport: Airport, runway: str) -> float:
    if a.get("phase") == "established" and b.get("phase") == "established":
        if all(0 <= airport.runway_frame(runway, p["x"], p["y"])[0] <= FINAL_RANGE_NM for p in (a, b)):
            return FINAL_MIN_NM
    return RADAR_MIN_NM


def _losses_in(f: dict, airport: Airport, runway: str) -> list[tuple[tuple[str, str], float, float]]:
    """The pairs in a loss of separation in one frame, each with its distance and height apart (score's rule)."""
    ac, out = f["ac"], []
    for i in range(len(ac)):
        for j in range(i + 1, len(ac)):
            a, b = ac[i], ac[j]
            h = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
            v = abs(a["alt"] - b["alt"])
            if (h < 3.0 and v < VERTICAL_MIN_FT - VERTICAL_TOLERANCE_FT
                    and h < _minimum_nm(a, b, airport, runway) - HORIZONTAL_TOLERANCE_NM
                    and not (_near_runway(a, airport, runway) or _near_runway(b, airport, runway))):
                out.append((tuple(sorted((a["cs"], b["cs"]))), h, v))
    return out


def close_pairs(frames: list[dict], airport: Airport, runway: str, ratio: float = CLOSE_CALL_RATIO
                ) -> set[tuple[str, str]]:
    """The pairs of a session that came within ``ratio`` of their horizontal minimum while less than the vertical
    minimum apart (as _losses_in judges them), away from the runway: its close calls, each pair once."""
    return {p for p, r in closest_ratios(frames, airport, runway, ratio).items() if r < ratio}


def closest_ratios(frames: list[dict], airport: Airport, runway: str, within: float = 1.5) -> dict:
    """For each pair that came within ``within`` of its horizontal minimum while less than the vertical minimum apart,
    away from the runway: the least distance it came to, as a share of its minimum."""
    out: dict[tuple[str, str], float] = {}
    for f in frames:
        ac = f["ac"]
        for i in range(len(ac)):
            for j in range(i + 1, len(ac)):
                a, b = ac[i], ac[j]
                if abs(a["alt"] - b["alt"]) >= VERTICAL_MIN_FT - VERTICAL_TOLERANCE_FT:
                    continue
                h = math.hypot(a["x"] - b["x"], a["y"] - b["y"])
                if h >= RADAR_MIN_NM * within:
                    continue
                r = h / _minimum_nm(a, b, airport, runway)
                if r < within and not (_near_runway(a, airport, runway) or _near_runway(b, airport, runway)):
                    pair = tuple(sorted((a["cs"], b["cs"])))
                    out[pair] = min(r, out.get(pair, r))
    return out


def pairs_in_loss(log: SessionLog, airport: Airport, runway: str) -> list[list[str]]:
    """The pairs in a loss of separation in a session's last frame (for meta "in_loss_from" of the session carried
    on from it at a change of runway)."""
    return [list(p) for p, _, _ in _losses_in(log.frames[-1], airport, runway)] if log.frames else []


def score(log: SessionLog, airport: Airport, runway: str) -> dict:
    events, frames = log.events, log.frames
    kinds = defaultdict(list)
    for e in events:
        kinds[e["kind"]].append(e)

    # Separation losses: episodes where a pair is closer than the radar minimum (3 NM, or 2.5 NM when both are
    # established on final within 10 NM) and less than 1,000 ft apart, allowing 0.1 NM and 100 ft for how precisely
    # ADS-B reports them. Inside 2 NM of the threshold the tower's runway rules apply instead.
    # A session carried on from another (a change of runway) starts with the pairs that were already in a loss
    # when it was carried on (meta "in_loss_from", pairs_in_loss): that loss goes on, and is not counted again.
    in_loss: set[tuple[str, str]] = {tuple(p) for p in (log.meta or {}).get("in_loss_from", [])}
    losses = 0
    new_events = []
    for f in frames:
        now = set()
        for pair, h, v in _losses_in(f, airport, runway):
            now.add(pair)
            if pair not in in_loss:
                losses += 1
                new_events.append({"t": f["t"], "kind": "separation_loss", "cs": pair[0],
                                   "text": f"Separation lost: {pair[0]} and {pair[1]}, {h:.1f} NM and {v:,.0f} ft"})
        in_loss = now

    # The RMA: aircraft-minutes spent more than 1 NM outside it after first entering it (going around excluded),
    # and aircraft that went below the minimum altitude for where they were while not established on final.
    rma = airport.rma(runway)
    entered: set[str] = set()
    left: set[str] = set()
    low: set[str] = set()
    outside_s = 0.0
    for f, nxt in zip(frames, frames[1:] + frames[-1:]):
        dt = max(0.0, nxt["t"] - f["t"])
        for a in f["ac"]:
            if a.get("phase") in ("established", "go_around"):
                continue
            if (a["alt"] < airport.minimum_altitude_ft(a["x"], a["y"]) - VERTICAL_TOLERANCE_FT
                    and not _near_runway(a, airport, runway)):
                low.add(a["cs"])
            if rma is None:
                continue
            if rma.contains(a["x"], a["y"]):
                entered.add(a["cs"])
            elif a["cs"] in entered and rma.distance_nm(a["x"], a["y"]) > RMA_TOLERANCE_NM:
                left.add(a["cs"])
                outside_s += dt

    # Spacing at the runway: where each follower is on final when its leader lands. A follower that is not
    # yet established on final (still being vectored, or going around) is not counted.
    landings = sorted(kinds["landed"], key=lambda e: e["t"])
    spacings, wake_violations = [], 0
    for lead, follow in zip(landings, landings[1:]):
        frame = max((f for f in frames if f["t"] <= lead["t"]), key=lambda f: f["t"], default=None)
        pos = next((a for a in frame["ac"] if a["cs"] == follow["cs"]), None) if frame else None
        if pos is None or pos.get("phase", "established") != "established":
            continue
        along, _ = airport.runway_frame(runway, pos["x"], pos["y"])
        spacings.append(along)
        # Only pairs with a wake distance of their own count here; for the rest the radar minimum applies,
        # and that is checked as separation above (2.5 NM on final where allowed).
        need = wake.separation_nm(lead["actype"], follow["actype"])
        if need > wake.RADAR_MINIMUM_NM and along < need - HORIZONTAL_TOLERANCE_NM:
            wake_violations += 1

    # Track miles and time from release to landing.
    last: dict[str, tuple[float, float]] = {}
    miles: dict[str, float] = defaultdict(float)
    for f in frames:
        for a in f["ac"]:
            if a["cs"] in last:
                px, py = last[a["cs"]]
                miles[a["cs"]] += math.hypot(a["x"] - px, a["y"] - py)
            last[a["cs"]] = (a["x"], a["y"])
    # (flow control, live.LiveSession.flow_cap: an arrival held back before its handover counts its minutes from
    # when it was due, "due_t")
    released = {e["cs"]: e.get("due_t", e["t"]) for e in kinds["takeover"]}
    landed_cs = [e["cs"] for e in landings]
    track = [miles[c] for c in landed_cs]
    minutes = [(e["t"] - released[e["cs"]]) / 60 for e in landings if e["cs"] in released]
    # Every arrival handed over, landed or not: an aircraft still flying when the session ends counts its minutes
    # to the end. Minutes per arrival above counts only those that landed, so a controller that leaves aircraft
    # in the air looks quicker than it is.
    end_t = max([f["t"] for f in frames] + [e["t"] for e in events], default=0.0)
    landed_t = {e["cs"]: e["t"] for e in landings}
    all_minutes = [(landed_t.get(cs, end_t) - t0) / 60 for cs, t0 in released.items()]
    # flow control: one held back and still waiting at the end counts its minutes from when it was due to the end
    still_held = {e["cs"]: e.get("due_t", e["t"]) for e in kinds["held_upstream"] if e["cs"] not in released}
    all_minutes += [(end_t - t0) / 60 for t0 in still_held.values()]
    held_back = {e["cs"] for e in kinds["held_upstream"]}
    checks = kinds["stable_check"]
    arrivals = len(kinds["takeover"])

    log.events = sorted(events + new_events, key=lambda e: e["t"])
    ratios = closest_ratios(frames, airport, runway, max(CLOSE_CALL_BANDS + (CLOSE_CALL_RATIO,)))
    return {
        "arrivals": arrivals,
        "landed": len(landings),
        "separation_losses": losses,
        "close_calls": sum(1 for r in ratios.values() if r < CLOSE_CALL_RATIO),
        **{f"close_calls_{round(100 * b)}": sum(1 for r in ratios.values() if r < b) for b in CLOSE_CALL_BANDS},
        "wake_violations": wake_violations,
        "min_spacing_nm": round(min(spacings), 1) if spacings else "",
        "mean_spacing_nm": round(sum(spacings) / len(spacings), 1) if spacings else "",
        "track_miles_per_arrival": round(sum(track) / len(track), 1) if track else "",
        "minutes_per_arrival": round(sum(minutes) / len(minutes), 1) if minutes else "",
        "minutes_per_arrival_all": round(sum(all_minutes) / len(all_minutes), 1) if all_minutes else "",
        **({"held_upstream": len(held_back), "still_held_at_end": len(still_held), "minutes_all_n": len(all_minutes),
            "upstream_minutes": round(sum(e.get("due_t") is not None and (e["t"] - e["due_t"]) or 0.0
                                          for e in kinds["takeover"]) / 60, 1)} if held_back else {}),
        "instructions": len(kinds["instruction"]),
        "instructions_per_arrival": round(len(kinds["instruction"]) / arrivals, 1) if arrivals else "",
        "safety_blocks": len(kinds["blocked"]),
        "go_arounds": len(kinds["go_around"]),
        "stable_at_1000ft_pct": round(100 * sum(c["stable"] for c in checks) / len(checks)) if checks else "",
        "left_rma": len(left) if rma is not None else "",
        "minutes_outside_rma": round(outside_s / 60.0, 1) if rma is not None else "",
        "below_minimum_altitude": len(low),
    }
