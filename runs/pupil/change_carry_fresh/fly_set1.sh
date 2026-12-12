#!/bin/bash
# The fresh change hours (round 1's seed 9302, training days, 16 hours) flown with an option, against the standard as
# round 1 flew them ($SC/round1/change_<s>). From /home/user/aac-built-fly (b1c76fa). bash fly_fresh.sh <name> "<flags>" <sessions...>
cd /home/user/aac-built-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/fresh
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
name=$1; flags=$2; shift 2
for a in "$@"; do
  out=$E/${name}_change_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed 9302 --sessions 16 --change 25 $flags --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $name change $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; o=list(csv.DictReader(open('$SC/round1/change_$a.csv')))[0]
print(r['landed'], r['separation_losses'], r['losses_with_departures'], r.get('losses_with_others'), r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'], '| standard', o['landed'], o['separation_losses'], o['losses_with_departures'], o.get('losses_with_others'), o['go_arounds'], o['gaps_inside_minimum'], o['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
