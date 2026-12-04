"""The response model's prediction (approach.response.ResponseModel.predict), compiled.

The safety check asks for a prediction twice for every instruction it reviews, and the look-ahead copies review
thousands. The prediction steps a few dozen aircraft through 48 short steps, and written with numpy nearly all of
its time went on the overhead of some 3,000 calls on arrays of a dozen numbers: 17 ms a prediction, two fifths of a
copy's whole time. This is the same arithmetic written out one aircraft and one step at a time and compiled with
numba (optional: without it the numpy version runs, as before). The two agree to the last few bits (the compiled
sines and powers are the C library's, numpy's are its own), which is far inside anything the safety check can
tell apart; tests/test_response.py holds them together.
"""

from __future__ import annotations

import math
import os

import numpy as np

try:  # numba is optional
    from numba import njit
except Exception:  # noqa: BLE001  (not installed, or not for this Python)
    njit = None

RAD, DEG = math.pi / 180.0, 180.0 / math.pi


def _clip(a, lo, hi):
    return min(max(a, lo), hi)


def _rate(mids, profile, d, alt):
    """approach.response._rate_by_height for one draw and one height."""
    out = profile[d, 0]
    for k in range(len(mids) - 1):
        if alt > mids[k]:
            f = _clip((alt - mids[k]) / (mids[k + 1] - mids[k]), 0.0, 1.0)
            out = profile[d, k] + f * (profile[d, k + 1] - profile[d, k])
    return out


def _speed_factor(bands, lo, hi, alt, cas):
    """approach.response.speed_factors for one height and one airspeed. bands: rows of (height, speed, power)."""
    n = bands.shape[0]
    if n == 0:
        return 1.0
    c = max(cas, 1.0)
    out = (c / bands[0, 1]) ** bands[0, 2]
    for k in range(n - 1):
        if alt > bands[k, 0]:
            f = _clip((alt - bands[k, 0]) / (bands[k + 1, 0] - bands[k, 0]), 0.0, 1.0)
            a = (c / bands[k, 1]) ** bands[k, 2]
            b = (c / bands[k + 1, 1]) ** bands[k + 1, 2]
            out = a + f * (b - a)
    return _clip(out, lo, hi)


def _kernel(x0, y0, alt0, cas0, hdg0, thdg0, talt0, tspd0, loc0, gsp0, cleared, hold, exp0, we0, wn0, appr, tas_k,
            delay, speed_err, wind_e_err, wind_n_err, bank_max, tan_bank, desc0, decel, decel_d, accel,
            by_height, mids, profile, exp_profile, by_speed, bands, sf_lo, sf_hi, new_i, new_kind, new_value,
            tx, ty, ux, uy, course, slope, gp0, elevation, steps, sub, dt,
            bank_per_deg, min_bank, g_kt_deg, max_capture, final_kt, final_nm, approach_nm, out):
    any_cleared = False
    for m in range(len(x0)):
        any_cleared = any_cleared or cleared[m]
    for d in range(len(delay)):
        for m in range(len(x0)):
            x, y, alt, cas, hdg = x0[m], y0[m], alt0[m], cas0[m], hdg0[m]
            thdg, talt, tspd = thdg0[m], talt0[m], tspd0[m]
            loc, gsp, expd = loc0[m], gsp0[m], exp0[m]
            we, wn = we0[m] + wind_e_err[d], wn0[m] + wind_n_err[d]
            applied = False
            t = 0.0
            for j in range(steps):
                for _ in range(sub):
                    t += dt
                    if new_i == m and not applied and t >= delay[d]:
                        if new_kind == 0:
                            thdg = new_value
                        elif new_kind == 1:
                            talt = new_value
                        elif new_kind == 2:
                            tspd = new_value
                        else:
                            expd = True
                        applied = True
                    dx, dy = x - tx, y - ty
                    lateral = dx * uy - dy * ux
                    # Speed: towards the assigned speed at the pilot's own rate (slower while descending).
                    slow = decel_d[d] if alt > talt + 100 else decel[d]
                    cas += _clip(tspd + speed_err[d] - cas, -slow * dt, accel[d] * dt)
                    sigma = _clip(1.0 - 6.8756e-6 * alt, 0.2, 1.2) ** 4.2559
                    tas = max(cas / math.sqrt(sigma) * tas_k[m], 80.0)
                    # On the localiser the pilot steers to the centreline, correcting for the wind.
                    if loc:
                        track = course - _clip(lateral * 60.0, -30.0, 30.0)
                        tr = track * RAD
                        cross = we * math.cos(tr) - wn * math.sin(tr)
                        on_loc = track - math.asin(_clip(cross / max(tas, 100.0), -0.9, 0.9)) * DEG
                        thdg = on_loc % 360.0
                    # Heading: at the rate of turn its bank gives at this true airspeed.
                    to_turn = (thdg - hdg + 180.0) % 360.0 - 180.0
                    bank = _clip(bank_per_deg * abs(to_turn), min_bank, bank_max[d])
                    rate = g_kt_deg * math.tan(bank * RAD) / max(tas, 100.0)
                    turn = _clip(to_turn, -rate * dt, rate * dt)
                    mid = (hdg + turn / 2.0) * RAD
                    hdg = (hdg + turn) % 360.0
                    vx = tas * math.sin(mid) + we
                    vy = tas * math.cos(mid) + wn
                    if not hold[m]:
                        x = x + vx * dt / 3600.0
                        y = y + vy * dt / 3600.0
                    # Height: to the cleared level at the pilot's rate for its height (climbs too); the glide path
                    # once on it.
                    if by_height:
                        desc = _rate(mids, profile, d, alt) / 60.0
                        if expd:
                            expd = alt > talt + 200.0  # until it reaches its cleared level
                            if expd:
                                desc = _rate(mids, exp_profile, d, alt) / 60.0
                        if by_speed:
                            desc = desc * _speed_factor(bands, sf_lo, sf_hi, alt, cas)
                    else:
                        desc = desc0[d]
                    alt = alt + _clip(talt - alt, -desc * dt, desc * dt)
                    dx, dy = x - tx, y - ty
                    along, lateral = -(dx * ux + dy * uy), dx * uy - dy * ux
                    gp = gp0 + max(along, 0.0) * slope
                    if any_cleared:
                        angle = (math.atan2(vx, vy) * DEG - course + 180.0) % 360.0 - 180.0
                        radius = (tas * 0.514444) ** 2 / (9.80665 * tan_bank[d]) / 1852.0
                        lead = radius * (1 - math.cos(abs(angle) * RAD)) + 0.05
                        converging = (lateral < 0 and angle > 0) or (lateral > 0 and angle < 0) or abs(lateral) < 0.05
                        if (cleared[m] and not loc and converging and abs(angle) <= max_capture and abs(lateral) <= lead
                                and along > 1.0):
                            loc = True
                        if loc and alt >= gp - 30.0:
                            gsp = True
                        if gsp:
                            alt = max(gp, elevation)
                        if loc and along < final_nm:
                            tspd = min(tspd, final_kt)
                        if loc and along < approach_nm:
                            tspd = min(tspd, appr[m])
                out[d, m, j, 0], out[d, m, j, 1], out[d, m, j, 2] = x, y, alt


KINDS = {"heading": 0, "altitude": 1, "speed": 2, "expedite": 3}
kernel = None
if njit is not None and os.environ.get("APPROACH_FAST_PREDICT", "1") != "0":
    try:
        _clip = njit(cache=True, inline="always")(_clip)
        _rate = njit(cache=True)(_rate)
        _speed_factor = njit(cache=True)(_speed_factor)
        kernel = njit(cache=True)(_kernel)
    except Exception:  # noqa: BLE001  (a numba that cannot compile here: the numpy version runs)
        kernel = None


def arrays(values, dtype=np.float64) -> np.ndarray:
    return np.ascontiguousarray(values, dtype=dtype)
