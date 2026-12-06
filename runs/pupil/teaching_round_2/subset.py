"""The first share of a recording's sessions, as a recording: python subset.py <in.npz> <out.npz> <share>"""
import sys
import numpy as np
z = dict(np.load(sys.argv[1]))
share = float(sys.argv[3])
sid = z["sid"]
keep = sid < share * (int(sid.max()) + 1)
out = {k: (v[keep] if getattr(v, "ndim", 0) and len(v) == len(sid) else v) for k, v in z.items()}
np.savez_compressed(sys.argv[2], **out)
print(sys.argv[2], int(keep.sum()), "of", len(sid), "steps;", len(set(sid[keep].tolist())), "sessions")
