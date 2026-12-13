#!/bin/bash
# The hold area (APPROACH_HOLD_AREA_NM=5, off) in the standard of 12 December, on fresh hours: the closed-runway set
# (seed 9401, 16 hours; against $SC/stock2/closed_<s>) and the second change set (seed 9305, 32 hours; against
# $SC/fresh2/carry_change_<s>). From /home/user/aac-hold-fly (c69fbab). bash fly_hold.sh <arm> <sessions...>
cd /home/user/aac-hold-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/hold
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
export APPROACH_HOLD_AREA_NM=5
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
arm=$1; shift
case $arm in
  closed) more="--seed 9401 --sessions 16 --closures 1"; base=$SC/stock2/closed ;;
  change) more="--seed 9305 --sessions 32 --change 25"; base=$SC/fresh2/carry_change ;;
  *) exit 1 ;;
esac
for a in "$@"; do
  out=$E/${arm}_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') hold $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; o=list(csv.DictReader(open('${base}_$a.csv')))[0]
f=lambda r: int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['landed'], f(r), r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'], '| standard:', o['landed'], f(o), o['go_arounds'], o['gaps_inside_minimum'], o['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
