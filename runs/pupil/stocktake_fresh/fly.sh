#!/bin/bash
# Fresh stocktake of the surprises with the standard of 12 December (main, b5f3cd6): training-day hours never used to
# choose anything, 16 of each kind (seeds 9401 closed runway, 9402 landing rate, 9403 emergency, 9404 storms; days
# train and train2, 13 arrivals or more), so each surprise has a baseline the practice hours cannot give.
# From /home/user/aac-carry12-fly. bash fly_stock2.sh <arm> <sessions...>
cd /home/user/aac-carry12-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/stock2
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
arm=$1; shift
case $arm in
  closed) more="--seed 9401 --closures 1" ;; rate) more="--seed 9402 --rates 1" ;;
  emergency) more="--seed 9403 --emergencies 1" ;; storms) more="--seed 9404 --storms 2 --crews-avoid" ;; *) exit 1 ;;
esac
for a in "$@"; do
  out=$E/${arm}_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --sessions 16 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'], '| held', r.get('held_stack_exits'), r.get('held_stack_exits_out_of_turn'))" 2>&1)" >> $E/eval.log
done
