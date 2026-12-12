"""Keep, of a round made ready (pupil tried), only the steps and tries the ordinary network would have answered: drop
those the pair gave its surprise network (a landing rate or a closure in the row, not an emergency, not a change's
lasting closure; as fly --surprise-not-for-emergencies --surprise-not-for-changes). python ordinary_only.py in out"""
import sys
from types import SimpleNamespace
import numpy as np, torch
from approach.ai import pupil as P
src, dst = sys.argv[1], sys.argv[2]
z = dict(np.load(src))
me = SimpleNamespace(first=P.DAY + 1, changes=False)
def surprise(x, m):
    return np.array([P.Pair.out_of_the_ordinary(me, torch.from_numpy(x[i:i+1]), torch.from_numpy(m[i:i+1].astype(np.float32)))
                     for i in range(len(x))])
s = surprise(z["x"], z["m"])
t = surprise(z["tried_x"], z["tried_m"])
print(f"steps {len(s)}: {int(s.sum())} the surprise network's; tries {len(t)}: {int(t.sum())}")
out = {}
for k, v in z.items():
    if k in ("share", "noise"):
        out[k] = v
    elif k.startswith("tried_"):
        out[k] = v[~t]
    else:
        out[k] = v[~s]
np.savez_compressed(dst, **out)
