#!/bin/bash
# Carry-over's fresh change hours that lost separation (set 2: seed 9305, training days, --change-carry), flown again
# every position kept, to trace the losses. From /home/user/aac-built-fly (b1c76fa). bash trace_change.sh <sessions...>
cd /home/user/aac-built-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/ctrace2
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for a in "$@"; do
  out=$E/change_$a
  [ -f $out.csv ] && continue
  KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed 9305 --sessions 32 --change 25 --change-carry --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') change $a traced: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; o=list(csv.DictReader(open('$SC/fresh2/carry_change_$a.csv')))[0]
print(r['arrivals'], r['separation_losses'], r['go_arounds'], r['minutes_per_arrival_all'], '| as flown:', o['arrivals'], o['separation_losses'], o['go_arounds'], o['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
