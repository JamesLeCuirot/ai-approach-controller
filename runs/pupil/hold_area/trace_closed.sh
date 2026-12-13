#!/bin/bash
# The fresh closed-runway hours that lost separation (seed 9401, training days), flown again by the standard of 12
# December with every position kept, to trace the losses. From /home/user/aac-carry12-fly (b5f3cd6, main).
# bash trace_closed2.sh <sessions...>
cd /home/user/aac-carry12-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/ctrace3
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for a in "$@"; do
  out=$E/closed_$a
  [ -f $out.csv ] && continue
  KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly $m --busy 13 --splits train,train2 --sessions 16 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed 9401 --closures 1 --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') closed $a traced: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; o=list(csv.DictReader(open('$SC/stock2/closed_$a.csv')))[0]
print(r['arrivals'], r['landed'], r['separation_losses'], r['go_arounds'], r['minutes_per_arrival_all'], '| as flown:', o['arrivals'], o['landed'], o['separation_losses'], o['go_arounds'], o['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
