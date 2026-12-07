"""What the safety check refuses, and why, in a flight: the reasons counted (aircraft names taken out).
PYTHONPATH=<worktree> python reasons.py <fly arguments...>"""
import re, sys
from collections import Counter
from approach.controllers import safety as S

why = Counter()
kinds = Counter()
orig = S.SafetyCheck.review


def review(self, instr, views):
    ok, reason = orig(self, instr, views)
    if not ok:
        r = re.sub(r"\b[A-Z]{2,3}\d\w*\b", "X", reason)
        r = re.sub(r"\d+(\.\d+)?", "N", r)
        why[r] += 1
        if "level at" in r:
            by = {v.cs: v for v in views}
            me = by.get(instr.callsign)
            mine = "holding" if getattr(me, "phase", "") == "holding" else ("bound" if getattr(me, "fix", None) else "out")
            other = re.search(r"^(\S+) ", reason).group(1)
            o = by.get(other)
            theirs = "holding" if getattr(o, "phase", "") == "holding" else ("bound" if getattr(o, "fix", None) else "out")
            kinds[(instr.kind, mine, theirs, "not left" if "not left" in r else "has")] += 1
    return ok, reason


S.SafetyCheck.review = review
from approach.ai import pupil  # noqa: E402

sys.argv = ["pupil"] + sys.argv[1:]
try:
    pupil.main()
finally:
    for r, n in why.most_common(12):
        print(f"{n:5d}  {r}")
    print("-- level refusals: (instruction, the aircraft, the other, which)")
    for k, n in kinds.most_common(12):
        print(f"{n:5d}  {k}")
