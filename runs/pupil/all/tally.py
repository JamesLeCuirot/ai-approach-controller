"""The twelve hard hours flown with every safeguard (fly.sh), set beside the network as it stands:
python runs/pupil/all/tally.py [folder]

For each set of draws, hour by hour and in all: the network kept trying before it speaks as it stands (the records
in runs/pupil), with the safeguards alone, and with the three options and the safeguards. Each column counts
losses of separation / go-arounds / gaps inside the minimum, and the minutes per arrival. Only the hours flown
all three ways are added up, so the totals are like for like. ``folder``: where the hours' files are, if not here
(before_the_level_change, say)."""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WHERE = HERE / sys.argv[1] if len(sys.argv) > 1 else HERE
RECORDS = {"": HERE.parent / "hard_hours_12_first_hard_hours_pass_trying.csv",
           "_other_draws": HERE.parent / "hard_hours_12_network_kept_trying_other_draws.csv"}
WAYS = [("as it stands", None), ("safeguards alone", "safeguards"), ("options + safeguards", "options_safeguards")]


def row(r: dict) -> dict:
    return {"arrivals": int(r["arrivals"]), "landed": int(r["landed"]), "losses": int(r["separation_losses"]),
            "go_arounds": int(r["go_arounds"]), "gaps": int(r["gaps_inside_minimum"]),
            "minutes": float(r["minutes_per_arrival_all"]), "blocked": int(r["pupil_blocked"])}


def total(rows: list[dict]) -> dict:
    landed = sum(r["landed"] for r in rows)
    return {**{k: sum(r[k] for r in rows) for k in ("arrivals", "landed", "losses", "go_arounds", "gaps", "blocked")},
            "minutes": sum(r["minutes"] * r["landed"] for r in rows) / landed if landed else 0.0}


def cell(r: dict | None) -> str:
    return f"{'':>24}" if r is None else f"{r['losses']}/{r['go_arounds']}/{r['gaps']:<2} {r['minutes']:5.2f} {r['landed']:>3}/{r['arrivals']:<3} b{r['blocked']:<4}"


everything = {name: [] for name, _ in WAYS}
for draws, record in RECORDS.items():
    with open(record) as f:
        stands = {int(r["session"]) - 2: row(r) for r in csv.DictReader(f)}  # sessions 2..13 are hard hours 0..11
    print(f"\n{'first draws' if not draws else 'other draws'}: losses / go-arounds / gaps, minutes, landed, blocked")
    print(f"{'hour':>4}  " + "  ".join(f"{name:>24}" for name, _ in WAYS))
    flown = {name: [] for name, _ in WAYS}
    for hour in range(12):
        cells = {"as it stands": stands.get(hour)}
        for name, stem in WAYS[1:]:
            p = WHERE / f"hard_hour_{hour}_{stem}{draws}.csv"
            if p.is_file():
                with open(p) as f:
                    cells[name] = row(next(csv.DictReader(f)))
        print(f"{hour:>4}  " + "  ".join(f"{cell(cells.get(name)):>24}" for name, _ in WAYS))
        if all(cells.get(name) for name, _ in WAYS):
            for name, _ in WAYS:
                flown[name].append(cells[name])
                everything[name].append(cells[name])
    if flown["as it stands"]:
        print(f"{len(flown['as it stands']):>2} h  " + "  ".join(f"{cell(total(flown[name])):>24}" for name, _ in WAYS))
if everything["as it stands"]:
    print(f"\nboth sets of draws, the {len(everything['as it stands'])} hours flown all three ways:")
    for name, _ in WAYS:
        t = total(everything[name])
        print(f"  {name:22} {t['landed']} of {t['arrivals']} landed, {t['losses']} losses of separation, "
              f"{t['go_arounds']} go-arounds, {t['gaps']} gaps inside the minimum, {t['minutes']:.2f} minutes per arrival, "
              f"{t['blocked']} instructions kept back")
