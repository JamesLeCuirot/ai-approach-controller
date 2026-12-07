"""Why aircraft leave a stack out of turn: flown alone with the count's every out-of-turn exit explained.
PYTHONPATH=<worktree> python why.py <fly arguments...>"""
import sys
from approach.ai import env as E

held_before, log = {}, []
orig = E.SpeedEnv.stack_order


def stack_order(self, views):
    holders = getattr(self, "holders", None)
    if holders is None:
        return orig(self, views)
    now = {cs: v.fix for cs, v in views.items() if v.phase == "holding" and v.fix}
    t = float(self.session.t)
    for cs in [c for c in holders if now.get(c) != holders[c][0]]:
        fix, since = holders[cs]
        v = views.get(cs)
        ahead = [(c, s) for c, (f, s) in holders.items() if f == fix and s < since and c != cs]
        if ahead and not (v is not None and getattr(v, "emergency", False)):
            mine = v.alt_ft if v is not None else -1
            them = [(c, round(views[c].alt_ft) if c in views else -1, round(since - s), held_before.get(c, 0)) for c, s in ahead]
            lower = sum(1 for c, a, _, _ in them if a < mine - 300)
            log.append(f"t={t / 60:5.1f} {cs} left {fix} at {mine:6.0f} ft after {(t - since) / 60:4.1f} min there (times held before: {held_before.get(cs, 0)}), "
                       f"gone={'landed/gone' if v is None else v.phase}; ahead of it still: "
                       + ", ".join(f"{c} {a} ft (+{d}s earlier, held before {hb})" for c, a, d, hb in them)
                       + (f" | {lower} of them BELOW it" if lower else " | all above it"))
    for cs in [c for c in holders if now.get(c) != holders[c][0]]:
        held_before[cs] = held_before.get(cs, 0) + 1
    return orig(self, views)


E.SpeedEnv.stack_order = stack_order
from approach.ai import pupil  # noqa: E402

sys.argv = ["pupil"] + sys.argv[1:]
try:
    pupil.main()
finally:
    print("\n".join(log))
    print(f"OUT OF TURN: {len(log)}; the leaver had held before in {sum('(times held before: 0)' not in x for x in log)}; from above in {sum('BELOW it' in x for x in log)}")
