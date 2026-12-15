"""The 120 test hours flown three ways (the 12 December record, reseeds 1 and 2): totals of each, and the spread."""
import csv, glob, os, statistics as st
SC = "/tmp/claude-0/s/673045013810/scratchpad"
REC = "/home/user/aac-order/runs/pupil/test120_44_standard_12_december.csv"
def tot(rows):
    g = lambda r, k: int(r.get(k) or 0)
    n = sum(g(r, "landed") for r in rows)
    return {"hours": len(rows), "arrivals": sum(g(r, "arrivals") for r in rows), "landed": n,
            "between": sum(g(r, "separation_losses") for r in rows), "dep": sum(g(r, "losses_with_departures") for r in rows),
            "other": sum(g(r, "losses_with_others") for r in rows), "ga": sum(g(r, "go_arounds") for r in rows),
            "pairs": sum(g(r, "gaps_inside_minimum") for r in rows),
            "hours_with_loss": sum((g(r, "separation_losses") + g(r, "losses_with_departures") + g(r, "losses_with_others")) > 0 for r in rows),
            "min": round(sum(float(r["minutes_per_arrival_all"] or 0) * g(r, "arrivals") for r in rows) / max(sum(g(r, "arrivals") for r in rows), 1), 2)}
runs = {"record (r0)": list(csv.DictReader(open(REC)))}
for r in (1, 2):
    rows = []
    for p in sorted(glob.glob(f"{SC}/test120_r{r}/test_session_*.csv")):
        rows += list(csv.DictReader(open(p)))
    runs[f"reseed {r}"] = rows
for k, rows in runs.items():
    print(f"{k:12}", tot(rows))
