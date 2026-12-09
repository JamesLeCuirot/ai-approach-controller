import sys, ast, glob
T = [0] * 7
for a in [35, 17, 6, 7, 10, 20, 28, 24]:
    for l in open(f"{sys.argv[1]}_{a}.log"):
        if l.startswith("{'session'"):
            d = ast.literal_eval(l.rsplit("}", 1)[0] + "}")
            v = [d['landed'], d['separation_losses'], d.get('losses_with_departures', 0), d.get('losses_with_others', 0), d['go_arounds'], d['gaps_inside_minimum']]
            print(d['session'], v, d['minutes_per_arrival_all'])
            T = [x + y for x, y in zip(T, v + [d['minutes_per_arrival_all'] * d['landed']])]
print('total', T[:6], round(T[6] / max(T[0], 1), 2))
