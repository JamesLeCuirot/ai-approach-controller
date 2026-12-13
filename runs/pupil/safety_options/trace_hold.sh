#!/bin/bash
# The fresh hours that lost separation with the hold area (standard from 13 December), flown again by the standard
# (5e3a1b4, hold area 5 by default) with every position kept, to trace what is left. From /home/user/aac-hold13-fly.
# bash trace_hold.sh "<set> <sessions...>" ...   sets: c9401 c9411 c9421 x9305 x9306 m9301
cd /home/user/aac-hold13-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/htrace
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for spec in "$@"; do
  set -- $spec; set_=$1; shift
  case $set_ in
    c9401|c9411|c9421) more="--seed ${set_#c} --sessions 16 --closures 1" ;;
    x9305|x9306) more="--seed ${set_#x} --sessions 32 --change 25" ;;
    m9301) more="--seed 9301 --sessions 32 --emergencies 0.3 --rates 0.3 --closures 0.3" ;;
    *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${set_}_$a
    [ -f $out.csv ] && continue
    pgrep -f -- "--out $out\$" > /dev/null && continue
    KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') traced $set_ $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['landed'], r['separation_losses'], r.get('losses_with_departures'), r.get('losses_with_others'), r['go_arounds'], r['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
  done
done
echo "$(date -u '+%F %T') chain done: $*" >> $E/eval.log
