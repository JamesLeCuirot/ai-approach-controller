"""The recorded live hours flown again with today's standard, beside the network of early December flown again
(runs/shadow/flown_again/<hour>_as_it_stands.json) and the real controllers (each hour's compare.json; close calls
from its real_session.json where kept)."""
import json, os, statistics as st, sys
from pathlib import Path
SC = Path("/tmp/claude-0/s/673045013810/scratchpad"); H = SC / "shadow_hours"; N = SC / "shadow_refly"
OLD = Path("/home/user/aac-order/runs/shadow/flown_again")
sys.path.insert(0, "/home/user/aac-order")
from approach import scoring
from approach.airports import egkk
from approach.session import SessionLog
airport = egkk.load()
rows = []
for h in sorted(os.listdir(H)):
    if not (N / f"{h}.json").exists():
        continue
    new = json.load(open(N / f"{h}.json"))
    newcc = json.load(open(N / f"{h}.session.json"))["scores"].get("close_calls")
    old = json.load(open(OLD / f"{h}_as_it_stands.json")) if (OLD / f"{h}_as_it_stands.json").exists() else None
    cmp = json.load(open(H / h / "compare.json")) if (H / h / "compare.json").exists() else None
    real_cc = None
    if (H / h / "real_session.json").exists():
        log = SessionLog.load(H / h / "real_session.json") if hasattr(SessionLog, "load") else None
        if log is not None:
            real_cc = scoring.score(log, airport, log.meta.get("runway") or new["runway"]).get("close_calls")
    real_min = None
    if cmp:
        by = {a["callsign"]: a for a in cmp["aircraft"]}
        mins = [by[cs.split("_")[0]]["real_minutes"] for cs in new["aircraft"] if cs.split("_")[0] in by and by[cs.split("_")[0]]["real_minutes"] is not None]
        ai = [new["aircraft"][cs] for cs in new["aircraft"] if cs.split("_")[0] in by and by[cs.split("_")[0]]["real_minutes"] is not None]
        real_min = (round(st.mean(mins), 2), round(st.mean(ai), 2), len(mins)) if mins else None
    rows.append({"hour": h, "runway": new["runway"], "handed_over": new["handed_over"], "landed": new["landed"],
                 "losses": new["separation_losses"], "go_arounds": new["go_arounds"], "gaps": new["gaps_inside_minimum"],
                 "close_calls": newcc, "minutes": new["minutes_per_arrival"],
                 "old": None if old is None else {k: old[k] for k in ("landed", "separation_losses", "go_arounds", "gaps_inside_minimum", "minutes_per_arrival")},
                 "real": None if cmp is None else {"landed": cmp["real"]["landed"], "separation_losses": cmp["real"]["separation_losses"],
                                                   "go_arounds": cmp["real"]["go_arounds"], "close_calls": real_cc,
                                                   "same_aircraft_minutes": real_min}})
print(f"{'hour':16} {'rw':4} {'in':>3} {'land':>4} {'loss':>4} {'GA':>3} {'gap':>3} {'cc':>3} {'min':>6} | old: land loss GA gap min | real: loss GA cc  real-min ai-min (n)")
for r in rows:
    o = r["old"]; q = r["real"]
    os_ = f"{o['landed']:>4} {o['separation_losses']:>4} {o['go_arounds']:>3} {o['gaps_inside_minimum']:>3} {o['minutes_per_arrival']:>6}" if o else " " * 24
    qs = (f"{q['separation_losses']:>4} {q['go_arounds']:>3} {str(q['close_calls']):>3} " + (f"{q['same_aircraft_minutes'][0]:>6} {q['same_aircraft_minutes'][1]:>6} ({q['same_aircraft_minutes'][2]})" if q['same_aircraft_minutes'] else "")) if q else ""
    print(f"{r['hour']:16} {r['runway']:4} {r['handed_over']:>3} {r['landed']:>4} {r['losses']:>4} {r['go_arounds']:>3} {r['gaps']:>3} {str(r['close_calls']):>3} {r['minutes']:>6} | {os_} | {qs}")
tot = lambda k: sum(r[k] or 0 for r in rows)
print("TOTAL new:", {k: tot(k) for k in ("handed_over", "landed", "losses", "go_arounds", "gaps", "close_calls")})
withold = [r for r in rows if r["old"]]
print("hours with old:", len(withold), "old totals:", {k: sum(r["old"][k] for r in withold) for k in ("landed", "separation_losses", "go_arounds", "gaps_inside_minimum")},
      "new on same:", {k: sum(r[k] or 0 for r in withold) for k in ("landed", "losses", "go_arounds", "gaps")})
w = lambda rs, f: round(sum(f(r)[0] * f(r)[1] for r in rs) / sum(f(r)[1] for r in rs), 2)
print("minutes per arrival on the hours with old (weighted by arrivals): new", w(withold, lambda r: (r["minutes"], r["landed"])), "old", w(withold, lambda r: (r["old"]["minutes_per_arrival"], r["old"]["landed"])))
withreal = [r for r in rows if r["real"] and r["real"]["same_aircraft_minutes"]]
print("hours with real:", len(withreal), "real losses", sum(r["real"]["separation_losses"] for r in withreal), "GA", sum(r["real"]["go_arounds"] for r in withreal),
      "| same aircraft minutes: real", w(withreal, lambda r: (r["real"]["same_aircraft_minutes"][0], r["real"]["same_aircraft_minutes"][2])),
      "AI", w(withreal, lambda r: (r["real"]["same_aircraft_minutes"][1], r["real"]["same_aircraft_minutes"][2])),
      "| new losses on these", sum(r["losses"] for r in withreal), "GA", sum(r["go_arounds"] for r in withreal))
json.dump(rows, open(N / "table.json", "w"), indent=1)
