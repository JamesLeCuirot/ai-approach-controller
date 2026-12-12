#!/bin/bash
# The surprise network flying through a change (--surprise-for-changes), with carry-over standard, on the
# second set of fresh change hours (seed 9305, 32 hours); against the standard (carry-over, the ordinary network
# through a change: $SC/fresh2/carry_change_<s>). From /home/user/aac-carry12-fly (b5f3cd6). bash fly_spec.sh <sessions...>
cd /home/user/aac-carry12-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/spec
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG

unset APPROACH_STACK_LEVELS
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-for-changes"
for a in "$@"; do
  out=$E/spec_change_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed 9305 --sessions 32 --change 25 --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') spec change $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; o=list(csv.DictReader(open('$SC/fresh2/carry_change_$a.csv')))[0]
f=lambda r: int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['landed'], f(r), r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'], '| carry-over:', o['landed'], f(o), o['go_arounds'], o['gaps_inside_minimum'], o['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
