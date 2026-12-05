"""How real aircraft respond to instructions, measured from the real arrivals.

The ADS-B data has no instructions in it, but it shows what aircraft do once they have one:
how fast they turn, how fast they descend and level off, and how fast they slow down. Those
are what the simulated pilots and the model of how aircraft respond need (stage 2).

* Turns: the rate of turn through the air (the heading, worked out from the track and the GFS
  wind), and the bank angle it implies at that true airspeed, for every turn of 10 degrees or more.
* Descents: the rate while descending between 11,000 and 3,500 ft, and how far above its new
  level an aircraft starts to level off; by height, and by height while short of distance (higher than a
  3 degree path to touchdown along the track it went on to fly), which is how fast arrivals descend when they
  must: the "expedite descent" rates.
* Speed changes: how fast the indicated airspeed (from the ground speed, the wind and the
  altitude) falls or rises, level and descending.

Only the training days are measured, so the test days stay unseen for checking the model.
Every track is first put on an even 5 s grid (gaps over 15 s split it).

    python -m approach.data.response        # writes data/real/egkk/response.json
    python -m approach.data.response --drift 12   # how steady a crew's descent rate is (12 training days)
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np

from approach import wake
from approach.data.arrivals import REAL_DIR, load_day
from approach.data.gfs import CACHE_DIR, WindProfile

STEP_S = 5.0
MAX_GAP_S = 15.0
G_KT_DEG = 1092.6  # rate of turn (deg/s) = G_KT_DEG * tan(bank) / true airspeed (kt)

TURN_MIN_RATE = 0.6  # deg/s: slower than this is not a turn
TURN_MIN_DEG = 10.0
DESCENT_MIN_FPM = 300.0
DESCENT_BAND_FT = (3500.0, 11000.0)
# The same, by height: real arrivals descend faster higher up (at higher true airspeeds, often from handover)
DESCENT_BANDS_FT = ((3500.0, 7000.0), (7000.0, 11000.0), (11000.0, 16000.0))
# Short of distance: higher above the airfield than this many ft for every NM still to fly to touchdown (a 3 degree
# path is 318 ft/NM), so the aircraft must descend faster than usual: what an "expedite descent" gets
SHORT_FT_PER_NM = 300.0
# Short of distance well before the final approach (5 December 2026): steeper than a 3 degree path to touchdown along
# the track it went on to fly, with this many NM or more still to fly. Without the distance, most of the lowest
# band's "short" aircraft are already on the final approach, where every aircraft is on a 3 degree path and slowing
# down, and their rates say nothing of how a crew comes down when it has to: between 3,500 and 7,000 ft real arrivals
# 16 NM or more out descend faster the shorter they are (16 training days: a median 810 ft/min when not short, 925 at
# 320 to 340 ft per NM still to fly, 1,000 at 340 to 360 and 1,170 at 360 to 380), where the measure above gives 734
SHORT_FAR_FT_PER_NM = 320.0
SHORT_FAR_NM = 16.0
FAST_AT_5NM_KT = 40.0  # final_slowing_when_fast: this far above the approach speed at 5 NM is fast
FIELD_FT = 200.0
SPEED_MIN_RATE = 0.2  # kt/s
SPEED_MIN_CHANGE = 8.0  # kt


def cas_from_tas(tas_kt: np.ndarray, alt_ft: np.ndarray) -> np.ndarray:
    """Indicated (calibrated) airspeed from true airspeed, in the standard atmosphere. Below 11,000 ft the
    difference between equivalent and calibrated airspeed is under 2 kt, so the density ratio is enough."""
    sigma = np.clip(1.0 - 6.8756e-6 * np.asarray(alt_ft, dtype=float), 0.2, 1.2) ** 4.2559
    return tas_kt * np.sqrt(sigma)


def tas_from_cas(cas_kt: np.ndarray, alt_ft: np.ndarray) -> np.ndarray:
    sigma = np.clip(1.0 - 6.8756e-6 * np.asarray(alt_ft, dtype=float), 0.2, 1.2) ** 4.2559
    return cas_kt / np.sqrt(sigma)


class Winds:
    """GFS winds by hour, from the cache only (never downloads)."""

    def __init__(self, icao: str = "egkk"):
        self.icao = icao.lower()
        self._hours: dict[str, WindProfile | None] = {}

    def at(self, t: float) -> WindProfile | None:
        key = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y%m%d%H")
        if key not in self._hours:
            path = CACHE_DIR / f"{self.icao}_{key}.json"
            self._hours[key] = WindProfile.load(path) if path.is_file() else None
        return self._hours[key]


def _to_go(track: list[list]) -> tuple[np.ndarray, np.ndarray]:
    """Times and the track miles still to fly from each point to the last (touchdown)."""
    pts = [p for p in track if p[1] is not None]
    t = np.array([p[0] for p in pts], dtype=float)
    lat = np.radians([p[1] for p in pts])
    lon = np.radians([p[2] for p in pts])
    step = np.hypot(np.diff(lon) * np.cos(lat[:-1]), np.diff(lat)) * (180.0 / math.pi) * 60.0
    return t, np.r_[np.cumsum(step[::-1])[::-1], 0.0] if len(pts) else np.array([])


def _segments(track: list[list], winds: Winds, airport) -> list[dict[str, np.ndarray]]:
    """The track on an even 5 s grid, split at gaps, with the air vector worked out from the wind."""
    pts = [p for p in track if p[1] is not None and p[3] not in (None, "ground") and p[4] is not None
           and p[5] is not None]
    to_go = _to_go(track)
    out, cur = [], []
    for p in pts:
        if cur and p[0] - cur[-1][0] > MAX_GAP_S:
            out.append(cur)
            cur = []
        cur.append(p)
    out.append(cur)
    segs = []
    for c in out:
        if len(c) < 6:
            continue
        a = np.array([[p[0], p[1], p[2], float(p[3]), p[4], p[5], p[6] if p[6] is not None else np.nan] for p in c])
        t0, t1 = a[0, 0], a[-1, 0]
        t = np.arange(t0, t1 + 1e-6, STEP_S)
        trk = np.degrees(np.unwrap(np.radians(a[:, 5])))
        lat, lon = np.interp(t, a[:, 0], a[:, 1]), np.interp(t, a[:, 0], a[:, 2])
        alt, gs = np.interp(t, a[:, 0], a[:, 3]), np.interp(t, a[:, 0], a[:, 4])
        trk_t = np.interp(t, a[:, 0], trk)
        ok = ~np.isnan(a[:, 6])
        vr = np.interp(t, a[ok, 0], a[ok, 6]) if ok.sum() >= 2 else np.full_like(t, np.nan)
        wind = winds.at(t0)
        if wind is None:
            continue
        u = np.empty_like(t)
        v = np.empty_like(t)
        for i in range(0, len(t), 3):  # the wind changes slowly: every 15 s is plenty
            u[i:i + 3], v[i:i + 3] = wind.uv(lat[i], lon[i], alt[i])
        ve = gs * np.sin(np.radians(trk_t)) - u
        vn = gs * np.cos(np.radians(trk_t)) - v
        tas = np.hypot(ve, vn)
        hdg = np.degrees(np.unwrap(np.arctan2(ve, vn)))
        xy = np.array([airport.grid.to_xy(la, lo) for la, lo in zip(lat, lon)])
        segs.append({"t": t, "x": xy[:, 0], "y": xy[:, 1], "alt": alt, "gs": gs, "trk": trk_t, "vr": vr,
                     "tas": tas, "hdg": hdg, "cas": cas_from_tas(tas, alt),
                     "to_go_nm": np.interp(t, to_go[0], to_go[1]) if len(to_go[0]) >= 2 else np.full_like(t, np.nan)})
    return segs


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """(start, end) index pairs, end exclusive, of each run of True."""
    runs, start = [], None
    for i, m in enumerate(mask):
        if m and start is None:
            start = i
        elif not m and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(mask)))
    return runs


def turns(s: dict[str, np.ndarray], holding: tuple[float, float] | None) -> list[dict]:
    rate = np.gradient(s["hdg"], STEP_S)
    out = []
    for sign in (1, -1):
        for a, b in _runs(sign * rate >= TURN_MIN_RATE):
            if b - a < 3:
                continue
            total = abs(s["hdg"][min(b, len(rate) - 1)] - s["hdg"][max(a - 1, 0)])
            if total < TURN_MIN_DEG:
                continue
            r = np.abs(rate[a:b])
            plateau = r[r >= 0.7 * r.max()]
            sustained = float(np.median(plateau))
            tas = float(np.mean(s["tas"][a:b]))
            bank = math.degrees(math.atan(sustained * tas / G_KT_DEG))
            mid_t = float(s["t"][(a + b) // 2])
            out.append({"rate": sustained, "bank": bank, "tas": tas, "alt": float(np.mean(s["alt"][a:b])),
                        "turn_deg": float(total), "hold": bool(holding and holding[0] <= mid_t <= holding[1])})
    return out


def descents(s: dict[str, np.ndarray], by_band: dict | None = None,
             short_by_band: dict | None = None, samples: dict | None = None,
             far_by_band: dict | None = None) -> tuple[list[float], list[float]]:
    """Each descent's typical rate (ft/min, positive), and for those that end in level flight, the height
    above the new level at which the rate had fallen to half. With ``by_band``, each descent's typical rate in each
    of DESCENT_BANDS_FT is added to the list under that band; with ``short_by_band``, its typical rate there while
    short of distance (SHORT_FT_PER_NM). With ``samples``, every sample's (rate, indicated airspeed) in each band
    is added under (band, False), and those short of distance under (band, True). With ``far_by_band``, its
    typical (rate, indicated airspeed) in each band while short of distance well before the final approach
    (SHORT_FAR_FT_PER_NM with SHORT_FAR_NM or more still to fly)."""
    vr = s["vr"]
    if np.isnan(vr).all():
        return [], []
    vr = np.convolve(np.nan_to_num(vr), np.ones(3) / 3, mode="same")
    rates, captures = [], []
    for a, b in _runs(vr <= -DESCENT_MIN_FPM):
        if b - a < 6:
            continue
        band = (s["alt"][a:b] >= DESCENT_BAND_FT[0]) & (s["alt"][a:b] <= DESCENT_BAND_FT[1])
        if band.sum() >= 4:
            rates.append(float(-np.median(vr[a:b][band])))
        if by_band is not None:
            for lo, hi in DESCENT_BANDS_FT:
                inside = (s["alt"][a:b] >= lo) & (s["alt"][a:b] < hi)
                if inside.sum() >= 4:
                    by_band.setdefault((lo, hi), []).append(float(-np.median(vr[a:b][inside])))
                    if samples is not None:
                        samples.setdefault(((lo, hi), False), []).extend(zip(-vr[a:b][inside], s["cas"][a:b][inside]))
                if short_by_band is not None:
                    go = np.maximum(s["to_go_nm"][a:b], 1.0)
                    short = inside & ((s["alt"][a:b] - FIELD_FT) / go >= SHORT_FT_PER_NM)
                    if short.sum() >= 4:
                        short_by_band.setdefault((lo, hi), []).append(float(-np.median(vr[a:b][short])))
                        if samples is not None:
                            samples.setdefault(((lo, hi), True), []).extend(zip(-vr[a:b][short], s["cas"][a:b][short]))
                if far_by_band is not None:
                    go = s["to_go_nm"][a:b]
                    far = inside & (go >= SHORT_FAR_NM) & ((s["alt"][a:b] - FIELD_FT) / np.maximum(go, 1.0)
                                                           >= SHORT_FAR_FT_PER_NM)
                    if far.sum() >= 4:
                        far_by_band.setdefault((lo, hi), []).append(
                            (float(-np.median(vr[a:b][far])), float(np.median(s["cas"][a:b][far]))))
        after = vr[b:b + 4]
        if len(after) == 4 and np.all(np.abs(after) < 200) and s["alt"][b] >= DESCENT_BAND_FT[0]:
            level = float(np.mean(s["alt"][b:b + 4]))
            typical = -np.median(vr[a:b])
            k = next((i for i in range(a, b) if -vr[i] < 0.5 * typical and i > (a + b) // 2), b - 1)
            captures.append(float(s["alt"][k] - level))
    return rates, captures


def on_final(s: dict[str, np.ndarray], airport, runway: str) -> np.ndarray:
    """True where the aircraft is established on final: within 15 NM, near the centreline, heading in."""
    if runway not in airport.runways:
        return np.zeros(len(s["t"]), dtype=bool)
    frame = np.array([airport.runway_frame(runway, x, y) for x, y in zip(s["x"], s["y"])])
    course = airport.runways[runway].course_true
    heading_in = np.abs((s["trk"] - course + 180.0) % 360.0 - 180.0) < 20.0
    return (frame[:, 0] > 0.5) & (frame[:, 0] < 15.0) & (np.abs(frame[:, 1]) < 0.4) & heading_in


def final_slowing(s: dict[str, np.ndarray], airport, runway: str, with_speed: bool = False):
    """How fast an aircraft established on final slows between 5 and 3 NM from the threshold (kt/s), where pilots
    reduce from 160 kt to their approach speed. ``with_speed``: (that, its indicated airspeed at 5 NM)."""
    if runway not in airport.runways:
        return None
    frame = np.array([airport.runway_frame(runway, x, y) for x, y in zip(s["x"], s["y"])])
    cas = np.convolve(s["cas"], np.ones(3) / 3, mode="same")

    def at(nm: float):
        k = np.where((np.abs(frame[:, 1]) < 0.3) & (np.abs(frame[:, 0] - nm) < 0.25))[0]
        return (float(cas[k[0]]), float(s["t"][k[0]])) if len(k) else None

    p5, p3 = at(5.0), at(3.0)
    if p5 is None or p3 is None or p3[1] <= p5[1]:
        return None
    rate = (p5[0] - p3[0]) / (p3[1] - p5[1])
    return (rate, p5[0]) if with_speed else rate


def speed_changes(s: dict[str, np.ndarray], final: np.ndarray | None = None) -> list[dict]:
    cas = np.convolve(s["cas"], np.ones(3) / 3, mode="same")
    rate = np.gradient(cas, STEP_S)
    vr = np.nan_to_num(s["vr"])
    out = []
    for sign in (-1, 1):
        for a, b in _runs(sign * rate[1:-1] >= SPEED_MIN_RATE):
            a, b = a + 1, b + 1
            if b - a < 3:
                continue
            change = float(cas[min(b, len(cas) - 2)] - cas[max(a - 1, 1)])
            is_final = bool(final is not None and final[a:b].mean() > 0.5)
            if abs(change) < SPEED_MIN_CHANGE or (s["alt"][a] < 2000 and not is_final):
                continue
            out.append({"rate": float(np.median(rate[a:b])), "change": change, "from": float(cas[max(a - 1, 1)]),
                        "level": bool(np.median(np.abs(vr[a:b])) < 300), "alt": float(np.mean(s["alt"][a:b])),
                        "final": is_final})
    return out


def _pct(xs, qs=(0.1, 0.25, 0.5, 0.75, 0.9)) -> dict[str, float]:
    xs = np.asarray(xs, dtype=float)
    return {f"p{int(q * 100)}": round(float(np.quantile(xs, q)), 3) for q in qs} if len(xs) else {}


def _rate_speed(usual: list[tuple[float, float]], short: list[tuple[float, float]]) -> dict:
    """One height band's descent rate against indicated airspeed, across flights (see by_speed's note)."""
    out: dict = {}
    for name, pairs in (("", usual), ("short_", short)):
        if len(pairs) < 100:
            continue
        a = np.array(pairs)
        ok = (a[:, 0] > 0) & (a[:, 1] > 100)
        rate, cas = a[ok, 0], a[ok, 1]
        power, _ = np.polyfit(np.log(cas), np.log(rate), 1)
        mid = float(np.median(cas))
        out.update({f"{name}flights": int(ok.sum()), f"{name}cas_kt": round(mid, 1), f"{name}power": round(float(power), 3),
                    f"{name}correlation": round(float(np.corrcoef(np.log(cas), np.log(rate))[0, 1]), 3),
                    f"{name}at_median_speed_fpm": _pct(list(rate * (mid / cas) ** power))})
    return out


def _short_far(pairs: list[tuple[float, float]], fit: dict) -> dict:
    """One height band's rates while short of distance well before the final approach (short_far_note)."""
    if not pairs:
        return {"flights": 0}
    a = np.array(pairs)
    out = {"flights": len(a), "cas_kt": round(float(np.median(a[:, 1])), 1), **_pct(a[:, 0])}
    if "power" in fit:
        ok = a[:, 1] > 100
        out["at_usual_speed_fpm"] = _pct(a[ok, 0] * (fit["cas_kt"] / a[ok, 1]) ** fit["power"])
    return out


def measure(days: list[str], airport) -> dict:
    winds = Winds(airport.icao)
    all_turns, all_speed = [], []
    descent_by_type: dict[str, list[float]] = defaultdict(list)
    flight_descent, captures = [], []
    flight_by_band: dict[tuple, list[float]] = defaultdict(list)
    short_by_band: dict[tuple, list[float]] = defaultdict(list)
    far_by_band: dict[tuple, list[tuple[float, float]]] = defaultdict(list)  # band -> (ft/min, kt) per flight
    slowing_by_approach: dict[int, list[float]] = defaultdict(list)
    slowing_when_fast: list[float] = []
    rate_speed: dict[tuple, list[tuple[float, float]]] = defaultdict(list)  # (band, short) -> (ft/min, kt) per flight
    flights = 0
    for d in days:
        for arr in load_day(date.fromisoformat(d))["arrivals"]:
            flights += 1
            hold = tuple(arr["hold_t"]) if arr.get("hold_t") else None
            mine, mine_by_band, mine_short, mine_samples, mine_far = [], {}, {}, {}, {}
            for s in _segments(arr["track"], winds, airport):
                all_turns += turns(s, hold)
                r, c = descents(s, mine_by_band, mine_short, mine_samples, mine_far)
                mine += r
                captures += c
                all_speed += speed_changes(s, on_final(s, airport, arr["runway"]))
                slow = final_slowing(s, airport, arr["runway"], with_speed=True)
                if slow is not None:
                    slowing_by_approach[wake.approach_speed(arr["type"])].append(slow[0])
                    if slow[1] - wake.approach_speed(arr["type"]) >= FAST_AT_5NM_KT:
                        slowing_when_fast.append(slow[0])
            for band, rates in mine_by_band.items():
                flight_by_band[band].append(float(np.median(rates)))
            for band, rates in mine_short.items():
                short_by_band[band].append(float(np.median(rates)))
            for band, pairs in mine_far.items():
                far_by_band[band].append((float(np.median([r for r, _ in pairs])),
                                          float(np.median([c for _, c in pairs]))))
            for key, pairs in mine_samples.items():
                if len(pairs) >= 8:
                    a = np.array(pairs)
                    rate_speed[key].append((float(np.median(a[:, 0])), float(np.median(a[:, 1]))))
            if mine:
                flight_descent.append(float(np.median(mine)))
                descent_by_type[arr["type"]].append(float(np.median(mine)))

    vectored = [t for t in all_turns if not t["hold"]]
    by_size = {}
    for lo, hi in [(10, 15), (15, 25), (25, 45), (45, 90), (90, 360)]:
        sel = [t["bank"] for t in vectored if lo <= t["turn_deg"] < hi]
        by_size[f"{lo}-{hi}"] = {"turns": len(sel), **_pct(sel)}
    by_tas = {}
    for lo in range(140, 300, 20):
        sel = [t for t in vectored if lo <= t["tas"] < lo + 20 and t["turn_deg"] >= 20]
        if len(sel) >= 30:
            by_tas[f"{lo}-{lo + 20}"] = {"turns": len(sel), "rate": _pct([t["rate"] for t in sel]),
                                         "bank": _pct([t["bank"] for t in sel])}
    decel = [s for s in all_speed if s["rate"] < 0]
    accel = [s for s in all_speed if s["rate"] > 0]
    speed_fit = {(lo, hi): _rate_speed(rate_speed[((lo, hi), False)], rate_speed[((lo, hi), True)])
                 for lo, hi in DESCENT_BANDS_FT}
    return {
        "source": "Training days of real Gatwick arrivals (adsb.lol, ODbL 1.0), winds from NOAA GFS",
        "days": len(days), "flights": flights,
        "turns": {
            "count": len(vectored), "held_count": len(all_turns) - len(vectored),
            "note": "Turns of 10 degrees or more outside holds; bank is the angle that gives the sustained rate of turn "
                    "at the true airspeed. Small turns are flown with less bank (by_turn_size_deg), as autopilots bank "
                    "in proportion to the heading still to turn up to a limit: bank_deg, from turns of 45 degrees or "
                    "more, is that limit. by_true_airspeed uses turns of 20 degrees or more.",
            "rate_deg_s": _pct([t["rate"] for t in vectored]),
            "bank_deg": _pct([t["bank"] for t in vectored if t["turn_deg"] >= 45]),
            "by_turn_size_deg": by_size,
            "by_true_airspeed_kt": by_tas,
            "in_holds_rate_deg_s": _pct([t["rate"] for t in all_turns if t["hold"]]),
        },
        "descent": {
            "note": "Typical rate per flight while descending between 3,500 and 11,000 ft (ft/min), and the height "
                    "above the new level at which the rate has halved (ft)",
            "flights": len(flight_descent),
            "rate_fpm": _pct(flight_descent),
            "by_type": {k: {"flights": len(v), **_pct(v)} for k, v in sorted(descent_by_type.items())
                        if len(v) >= 40},
            "level_off_start_ft": _pct(captures),
            "by_height_ft": {f"{lo:.0f}-{hi:.0f}": {"flights": len(flight_by_band[(lo, hi)]), **_pct(flight_by_band[(lo, hi)])}
                             for lo, hi in DESCENT_BANDS_FT},
            "short_note": f"by height while short of distance: higher above the airfield than {SHORT_FT_PER_NM:.0f} ft "
                          "for every NM of track it went on to fly to touchdown (a 3 degree path is 318 ft/NM), "
                          "how fast arrivals descend when they must (expedite descent)",
            "short_by_height_ft": {f"{lo:.0f}-{hi:.0f}": {"flights": len(short_by_band[(lo, hi)]),
                                                          **_pct(short_by_band[(lo, hi)])}
                                   for lo, hi in DESCENT_BANDS_FT},
            "by_speed": {
                "note": "How the rate goes with indicated airspeed: across flights, in each height band, the rate "
                        "follows the airspeed to the power given (a straight line through log rate against log "
                        "airspeed), about the band's median airspeed cas_kt; at_median_speed_fpm is each flight's "
                        "rate brought to that airspeed. short_*: the same while short of distance.",
                "by_height_ft": {f"{lo:.0f}-{hi:.0f}": speed_fit[(lo, hi)] for lo, hi in DESCENT_BANDS_FT},
            },
            "short_far_note": f"by height while short of distance well before the final approach: higher above the "
                              f"airfield than {SHORT_FAR_FT_PER_NM:.0f} ft for every NM of track it went on to fly "
                              f"to touchdown, with {SHORT_FAR_NM:.0f} NM or more still to fly (short_by_height_ft's "
                              "lowest band is mostly aircraft already on the final approach). cas_kt is the median "
                              "airspeed of those flights; at_usual_speed_fpm is each flight's rate brought to the "
                              "band's usual median airspeed (by_speed), for pilots whose rate follows their airspeed",
            "short_far_by_height_ft": {f"{lo:.0f}-{hi:.0f}": _short_far(far_by_band[(lo, hi)], speed_fit[(lo, hi)])
                                       for lo, hi in DESCENT_BANDS_FT},
        },
        "speed": {
            "note": "Rates of change of indicated airspeed (kt/s) in speed changes of 8 kt or more: above 2,000 ft, "
                    "and separately on final (established within 15 NM), where flaps and gear slow aircraft faster",
            "decelerations": len(decel), "accelerations": len(accel),
            "decel_level_kt_s": _pct([-s["rate"] for s in decel if s["level"] and not s["final"]]),
            "decel_descending_kt_s": _pct([-s["rate"] for s in decel if not s["level"] and not s["final"]]),
            "decel_final_kt_s": _pct([-s["rate"] for s in decel if s["final"]]),
            "final_decelerations": sum(1 for s in decel if s["final"]),
            "accel_kt_s": _pct([s["rate"] for s in accel]),
            "final_slowing_5_to_3_nm_kt_s": {
                "note": "Slowing between 5 and 3 NM out on final, by approach speed (kt): pilots reduce from 160 kt "
                        "to their approach speed from about 5 NM",
                **{str(k): {"flights": len(v), **_pct(v)} for k, v in sorted(slowing_by_approach.items())
                   if len(v) >= 40}},
            "final_slowing_when_fast_kt_s": {
                "note": f"Slowing between 5 and 3 NM out of arrivals {FAST_AT_5NM_KT:.0f} kt or more above their "
                        "approach speed at 5 NM: how hard crews slow down on final when they have to",
                "flights": len(slowing_when_fast), **_pct(slowing_when_fast)},
        },
    }


DRIFT_WINDOW_S = 60.0
DRIFT_LAGS_S = (60, 90, 120, 180, 240, 360)


def measure_descent_drift(days: list[str], airport) -> dict:
    """How steady a crew's descent rate is: within real descents (at least 300 ft/min, between 3,500 and 16,000 ft),
    the crew's place in the spread of descent rates for its height (u, as approach.sim.world draws a pilot's) from
    the height lost over 60 s windows ending every 30 s, and the correlation of those places, as normal scores,
    between windows 60 to 360 s apart. Then the drifting pilot that fits them: a place that drifts back to the middle
    with time constant tau, plus a lasting part, averaged over the same windows (approach.sim.world, "drifting")."""
    from statistics import NormalDist

    from approach.sim.world import descent_by_height, descent_profile, descent_rate_at

    icao = airport.icao
    grid = np.linspace(0.0, 1.0, 201)
    profiles = [descent_profile(icao, float(u)) for u in grid]
    winds = Winds(icao)
    w = int(round(DRIFT_WINDOW_S / STEP_S))
    pairs: dict[int, list[tuple[float, float]]] = {lag: [] for lag in DRIFT_LAGS_S}
    descents = 0
    for d in days:
        for arr in load_day(date.fromisoformat(d))["arrivals"]:
            for s in _segments(arr["track"], winds, airport):
                vr = s["vr"]
                if np.isnan(vr).all():
                    continue
                alt = s["alt"]
                for a, b in _runs(np.convolve(np.nan_to_num(vr), np.ones(3) / 3, mode="same") <= -300):
                    places = {}
                    for i in range(a + w, b - w, 6):  # windows inside the descent, ending 60 s or more before it does
                        mid, rate = 0.5 * (alt[i - w] + alt[i]), (alt[i - w] - alt[i]) * 60.0 / DRIFT_WINDOW_S
                        if 3500 <= mid <= 16000 and rate > 0:
                            at = np.maximum.accumulate([descent_rate_at(icao, pr, mid) for pr in profiles])
                            places[i] = float(np.interp(rate, at, grid))
                    descents += len(places) >= 5
                    for i, u in places.items():
                        for lag in DRIFT_LAGS_S:
                            j = i + int(lag / STEP_S)
                            if j in places:
                                pairs[lag].append((u, places[j]))
    nd = NormalDist()
    lags, corr = [], []
    for lag in DRIFT_LAGS_S:
        x = np.clip(np.array(pairs[lag]), 0.005, 0.995)
        if len(x) < 50:
            continue
        z = np.vectorize(nd.inv_cdf)(x)
        lags.append(lag)
        corr.append(float(np.corrcoef(z[:, 0], z[:, 1])[0, 1]))
    lag_a, corr_a, wd = np.array(lags, float), np.array(corr), DRIFT_WINDOW_S

    def model(tau: float, lasting: float) -> np.ndarray:
        var = 2 * tau / wd * (1 - tau / wd * (1 - np.exp(-wd / tau)))
        cov = tau ** 2 / wd ** 2 * np.exp(-lag_a / tau) * (np.exp(wd / tau) + np.exp(-wd / tau) - 2)
        return (lasting + (1 - lasting) * cov) / (lasting + (1 - lasting) * var)

    err, tau, lasting = min((float(np.sum((model(t, p) - corr_a) ** 2)), float(t), float(p))
                            for t in np.arange(10, 600, 5) for p in np.arange(0, 0.4, 0.01))
    return {"days": len(days), "descents": descents, "pairs": {str(lag): len(pairs[lag]) for lag in lags},
            "correlation_by_lag_s": {str(lag): round(c, 3) for lag, c in zip(lags, corr)},
            "fit": {"tau_s": tau, "lasting": round(lasting, 2), "rms": round(float(np.sqrt(err / len(lags))), 3),
                    "model": {str(lag): round(float(m), 3) for lag, m in zip(lags, model(tau, lasting))}}}


# How fast crews come down when they are short of distance (measure_pressed). A crew's rate through a band of height
# goes with how short of distance it is when it comes into the band: on the 46 training days, from 7,000 ft down to
# 3,500 ft, a median 716 ft/min for arrivals 200 to 250 ft above the airfield for each NM of track still to fly,
# 903 at 275 to 300 ft, 1,075 at 325 to 350 ft and 1,201 at 350 to 400 ft, at much the same airspeed (195 to 205 kt);
# from 11,000 ft to 7,000 ft, 977, 1,337, 1,666 and 1,906. Each flies about the rate its distance asks (its height
# for each NM, times its speed over the ground). "Pressed" here: PRESSED_FT_PER_NM or more at the top of the band.
PRESSED_FT_PER_NM = 350.0
PRESSED_BANDS = ((7000.0, 3500.0), (11000.0, 7000.0))  # from the top of each to its bottom
PRESSED_MIN_TO_GO_NM = 8.0  # (with at least this much still to fly at the top)


def crossings(track: list[list], winds: "Winds", airport, field_ft: float) -> list[dict]:
    """A real arrival's passages through the PRESSED_BANDS, top to bottom: for each, how short of distance it was at
    the top (its height above the airfield for each NM of track still to fly), the rate at which it came down to
    the bottom (ft/min), and its airspeed and speed over the ground on the way."""
    out = []
    for s in _segments(track, winds, airport):
        alt, t, to_go = s["alt"], s["t"], s["to_go_nm"]
        for top, bottom in PRESSED_BANDS:
            above = np.where(alt >= top)[0]
            if not len(above):
                continue
            i = int(above[-1])  # the last time it was at or above the top
            below = np.where(alt[i:] <= bottom)[0]
            if not len(below):
                continue
            j = i + int(below[0])
            if j - i < 6 or np.isnan(to_go[i]) or to_go[i] < PRESSED_MIN_TO_GO_NM or alt[i] > top + 400.0:
                continue
            out.append({"band": f"{bottom:.0f}-{top:.0f}", "ft_per_nm": float((alt[i] - field_ft) / to_go[i]),
                        "rate_fpm": float((alt[i] - alt[j]) / (t[j] - t[i]) * 60.0),
                        "cas_kt": float(np.mean(s["cas"][i:j + 1])), "gs_kt": float(np.mean(s["gs"][i:j + 1]))})
    return out


def measure_pressed(days: list[str], airport) -> dict:
    """descent.pressed_by_height_ft: for each band, the rates of the arrivals that came into it PRESSED_FT_PER_NM or
    more above the airfield for each NM still to fly (go-arounds left out), and the middle rate by how short of
    distance the others were, for comparison."""
    winds = Winds(airport.icao.lower())
    rows = []
    for day in days:
        f = REAL_DIR / airport.icao.lower() / "arrivals" / f"{day}.json.gz"
        if not f.is_file():
            continue
        for a in json.loads(gzip.open(f, "rt").read())["arrivals"]:
            if a.get("go_arounds") or not a.get("track") or a.get("runway") not in airport.runways:
                continue
            rows += crossings(a["track"], winds, airport, airport.runways[a["runway"]].elevation_ft)
    out = {"note": f"Rate from the top of a height band to its bottom (ft/min) of arrivals that came into it "
                   f"{PRESSED_FT_PER_NM:.0f} ft or more above the airfield for every NM of track they went on to "
                   f"fly to touchdown, with {PRESSED_MIN_TO_GO_NM:.0f} NM or more still to fly: how fast crews come "
                   "down when they are short of distance. by_ft_per_nm: the median rate of all arrivals by how short "
                   "of distance they were at the top of the band (a crew flies about the rate its distance asks)",
           "days": len(days)}
    edges = (0, 200, 250, 275, 300, 325, 350, 400, 1000)
    for top, bottom in PRESSED_BANDS:
        key = f"{bottom:.0f}-{top:.0f}"
        band = [r for r in rows if r["band"] == key]
        pressed = [r for r in band if r["ft_per_nm"] >= PRESSED_FT_PER_NM]
        out[key] = {"flights": len(pressed), "cas_kt": round(float(np.median([r["cas_kt"] for r in pressed])), 1),
                    **_pct([r["rate_fpm"] for r in pressed]),
                    "by_ft_per_nm": {f"{lo}-{hi}": {"flights": len(g), "p50": round(float(np.median([r["rate_fpm"] for r in g])), 1),
                                                    "cas_kt": round(float(np.median([r["cas_kt"] for r in g])), 1)}
                                     for lo, hi in zip(edges, edges[1:])
                                     for g in [[r for r in band if lo <= r["ft_per_nm"] < hi]] if len(g) >= 10}}
    return out


def split_days(split: str, airport_icao: str = "egkk") -> list[str]:
    rows = csv.DictReader((REAL_DIR / airport_icao / "days.csv").open())
    return [r["day"] for r in rows if r["split"] == split]


def main() -> None:
    ap = argparse.ArgumentParser(description="Measure how real arrivals turn, descend and change speed")
    ap.add_argument("--split", default="train")
    ap.add_argument("--out", default=str(REAL_DIR / "egkk" / "response.json"))
    ap.add_argument("--drift", type=int, default=0,
                    help="instead, measure how steady a crew's descent rate is on this many training days (printed)")
    ap.add_argument("--pressed", action="store_true",
                    help="instead, measure how fast crews short of distance come down (descent.pressed_by_height_ft) "
                         "and add it to the file, every other figure in it left as it is")
    args = ap.parse_args()
    from approach.airports import egkk

    if args.pressed:
        result = json.loads(Path(args.out).read_text())
        result["descent"]["pressed_by_height_ft"] = measure_pressed(split_days(args.split), egkk.load())
        Path(args.out).write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result["descent"]["pressed_by_height_ft"], indent=1))
        return

    if args.drift:
        import random

        days = split_days("train")
        random.Random(1).shuffle(days)
        print(json.dumps(measure_descent_drift(days[:args.drift], egkk.load()), indent=1))
        return
    result = measure(split_days(args.split), egkk.load())
    Path(args.out).write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
