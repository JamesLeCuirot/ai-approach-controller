import json, os, random, sys
SC = "/tmp/claude-0/s/673045013810/scratchpad"; R = SC + "/r3"
ROOT = os.environ.get("ROOT", "/home/user/aac-live-fly"); sys.path.insert(0, ROOT); os.chdir(ROOT)
STD = "/home/user/aac-order/runs/pupil/pupil_64_trial.pt"
def dev_days():
    """Sixteen training days kept out of round 3's lessons altogether: every network is judged on their hours."""
    from approach.ai.env import training_hours
    a = sorted({d for d, _ in training_hours("train", min_arrivals=13)}); b = sorted({d for d, _ in training_hours("train2", min_arrivals=13)})
    r = random.Random(311); return set(r.sample(a, 10)) | set(r.sample([d for d in b if d not in a], 6))
def practice_hours():
    from approach.ai import pupil as P
    return {s["hour"] for s in P.sessions_of(P.PRACTICE_SEED, 48)}
def dev_sessions(n, seed=1):
    """Dev sessions: hours of 13 arrivals or more on the dev days, not practice hours; each its start and crews."""
    from approach.ai.env import training_hours
    days, prac = dev_days(), practice_hours()
    hours = [h for h in training_hours("train,train2", min_arrivals=13) if h[0] in days and h not in prac]
    r = random.Random(7000 + seed); out = []
    while len(out) < n:
        batch = hours[:]; r.shuffle(batch); out += batch
    return [{"id": k, "hour": h, "offset_s": r.uniform(0, 3600), "pilot_seed": r.randrange(1 << 30)} for k, h in enumerate(out[:n])]
