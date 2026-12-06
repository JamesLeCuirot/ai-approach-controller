"""The twelve hard hours in the trial world (fly.sh), set beside the same hours with crews as they are drawn now:
python runs/pupil/pressed_needed/tally.py

For each set of draws, hour by hour and in all: the network kept, trying before it speaks as it stands, with crews
as drawn (the records in runs/pupil) and with crews that come down as their distance asks (--pressed needed). Each
cell: losses of separation / go-arounds / gaps inside the minimum, minutes per arrival, landed of arrivals,
instructions kept back. Only the hours flown both ways are added up."""
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORDS = {"": HERE.parent / "hard_hours_12_first_hard_hours_pass_trying.csv",
           "_other_draws": HERE.parent / "hard_hours_12_network_kept_trying_other_draws.csv"}


def row(r: dict) -> dict:
    return {"arrivals": int(r["arrivals"]), "landed": int(r["landed"]), "losses": int(r["separation_losses"]),
            "go_arounds": int(r["go_arounds"]), "gaps": int(r["gaps_inside_minimum"]),
            "minutes": float(r["minutes_per_arrival_all"]), "blocked": int(r["pupil_blocked"])}


def total(rows: list[dict]) -> dict:
    landed = sum(r["landed"] for r in rows)
    return {**{k: sum(r[k] for r in rows) for k in ("arrivals", "landed", "losses", "go_arounds", "gaps", "blocked")},
            "minutes": sum(r["minutes"] * r["landed"] for r in rows) / landed if landed else 0.0}


def cell(r: dict | None) -> str:
    return f"{'':>27}" if r is None else f"{r['losses']}/{r['go_arounds']}/{r['gaps']:<2} {r['minutes']:5.2f} {r['landed']:>3}/{r['arrivals']:<3} b{r['blocked']:<4}"


both = {"as drawn": [], "as needed": []}
for draws, record in RECORDS.items():
    with open(record) as f:
        drawn = {int(r["session"]) - 2: row(r) for r in csv.DictReader(f)}  # sessions 2..13 are hard hours 0..11
    print(f"\n{'first draws' if not draws else 'other draws'}: losses / go-arounds / gaps, minutes, landed, kept back")
    print(f"{'hour':>4}  {'crews as drawn':>27}  {'crews as needed':>27}")
    for hour in range(12):
        p = HERE / f"hard_hour_{hour}_as_it_stands{draws}.csv"
        needed = None
        if p.is_file():
            with open(p) as f:
                needed = row(next(csv.DictReader(f)))
        print(f"{hour:>4}  {cell(drawn.get(hour)):>27}  {cell(needed):>27}")
        if needed and hour in drawn:
            both["as drawn"].append(drawn[hour])
            both["as needed"].append(needed)
print(f"\nboth sets of draws, the {len(both['as drawn'])} hours flown both ways:")
for name, rows in both.items():
    t = total(rows)
    print(f"  crews {name:10} {t['landed']} of {t['arrivals']} landed, {t['losses']} losses of separation, "
          f"{t['go_arounds']} go-arounds, {t['gaps']} gaps inside the minimum, {t['minutes']:.2f} minutes per arrival, "
          f"{t['blocked']} instructions kept back")
slower = sum(n["minutes"] > d["minutes"] for d, n in zip(both["as drawn"], both["as needed"]))
quicker = sum(n["minutes"] < d["minutes"] for d, n in zip(both["as drawn"], both["as needed"]))
print(f"  crews as needed slower in {slower} hours, quicker in {quicker}")
