import csv, sys
for label, pat in [("trial, no holds (s46d)", "/tmp/claude-0/s/673045013810/scratchpad/s46d/trial_change_{}.csv"),
                   ("trial, holds", "/tmp/claude-0/s/673045013810/scratchpad/chg_holds/trial_change_holds_{}.csv"),
                   ("change lesson, holds", "/tmp/claude-0/s/673045013810/scratchpad/chg_lesson/change_holds_{}.csv")]:
    T = [0] * 6; m = 0; n = 0
    for a in [35, 17, 6, 7, 10, 20, 28, 24]:
        try:
            r = list(csv.DictReader(open(pat.format(a))))[0]
        except FileNotFoundError:
            continue
        n += 1
        v = [int(r["landed"]), int(r["separation_losses"]), int(r.get("losses_with_departures") or 0), int(r.get("losses_with_others") or 0), int(r["go_arounds"]), int(r["gaps_inside_minimum"])]
        T = [x + y for x, y in zip(T, v)]; m += float(r["minutes_per_arrival_all"]) * v[0]
    print(f"{label:24} n={n} landed {T[0]} losses {T[1]} w_dep {T[2]} w_oth {T[3]} GA {T[4]} gaps {T[5]} min/arr {m / max(T[0], 1):.2f}")
