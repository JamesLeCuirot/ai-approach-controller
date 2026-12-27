"""Which of round 7's 78 hours are on RECAT-EU days (the only ones the wake correction can change)."""
import json, os, sys
SC = "/tmp/claude-0/s/673045013810/scratchpad"; sys.path.insert(0, SC + "/r3"); os.environ.setdefault("ROOT", "/home/user/aac-wake-fly")
from common import *
sys.path.insert(0, os.environ["ROOT"])
from approach import wake
S = dev_sessions(600, 1); J = [(a, b) for a, b in json.load(open(SC + "/r6/surprises98.json"))] + [("none", h) for h in json.load(open(SC + "/r6/newhours.json"))]
R = [(k, h) for k, h in J if wake.scheme_for(S[h]["hour"][0]) == "RECAT-EU"]; json.dump(R, open(SC + "/r6/recat78.json", "w")); print(len(R), "of", len(J), "hours on RECAT-EU days:", sum(k != "none" for k, _ in R), "surprises,", sum(k == "none" for k, _ in R), "ordinary")
