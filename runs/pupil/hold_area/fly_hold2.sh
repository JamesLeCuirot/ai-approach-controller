#!/bin/bash
# The hold area (APPROACH_HOLD_AREA_NM=5, off), second round: a new set of fresh closed-runway hours (seed 9411, 16
# hours) flown both ways, and no-harm checks on round 1's fresh hours with mixed surprises (seed 9301, 32) and ordinary
# traffic (seed 9304, 16), against round 1's own flights of them (the standard then had no carry-over, which acts only at
# a change, and these hours have none). From /home/user/aac-hold-fly (c69fbab). bash fly_hold2.sh <arm> <area 0|5> <sessions...>
cd /home/user/aac-hold-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/hold2
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
arm=$1; area=$2; shift 2
export APPROACH_HOLD_AREA_NM=$area
case $arm in
  closed) more="--seed 9411 --sessions 16 --closures 1" ;;
  mixed) more="--seed 9301 --sessions 32 --emergencies 0.3 --rates 0.3 --closures 0.3" ;;
  ordinary) more="--seed 9304 --sessions 16" ;;
  *) exit 1 ;;
esac
for a in "$@"; do
  out=$E/${arm}_area${area}_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm area$area $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
