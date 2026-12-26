"""Ordinary sessions that share no real traffic with any judging or fresh hour flown so far, nor with one another: the first 48 of them."""
import json, os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3"); os.environ.setdefault("ROOT", "/home/user/aac-close-fly")
from common import *
A, C = dev_sessions(600, 1), dev_sessions(600, 2)
used = [A[j] for j in [*range(24), 31, 67, 91, 136, 151, 159, 188, 201, 210, 212, 217, 223, *range(300, 324), *range(400, 424)]] + [C[j] for j in range(324, 330)]
span = lambda s: (s["hour"][0], s["hour"][1] * 60 + s["offset_s"] / 60)
def clear(s, others): d, a = span(s); return all(d != e or abs(a - b) >= 60 for e, b in map(span, others))
take = []
for k in range(424, 600):
    if clear(A[k], used + [A[j] for j in take]): take.append(k)
print(len(take), take); json.dump(take[:48], open("/tmp/claude-0/s/673045013810/scratchpad/r6/newhours.json", "w"))
from collections import Counter; print(Counter(A[k]["hour"][0] for k in take[:48]))
