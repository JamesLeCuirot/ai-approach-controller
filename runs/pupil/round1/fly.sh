#!/bin/bash
# Self-improvement round 1 (the user's direction of 11 December: keep improving every area, recursive self-improvement
# where it helps): the standard of 11 December (the trial-world network trying, with the pair; the decided world; the
# stall guard; the cutoff and the climb-out check; the built stack rule) flies training-day hours with surprises,
# every look kept (looks.jsonl) and every step as flown (npz), for the network to learn from as flown. Never the
# practice sessions (seed 2028) or the test hours: seeds 9301-9304, days train,train2, hours with 13 or more arrivals.
# From /home/user/aac-built-fly (b1c76fa). bash fly.sh <arm> <first> <last>   (sessions first..last of that arm)
cd /home/user/aac-built-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/round1
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
arm=$1; first=$2; last=$3
case $arm in
  mixed) more="--seed 9301 --sessions 32 --emergencies 0.3 --rates 0.3 --closures 0.3" ;;
  change) more="--seed 9302 --sessions 16 --change 25" ;;
  storms) more="--seed 9303 --sessions 16 --storms 2 --crews-avoid" ;;
  ordinary) more="--seed 9304 --sessions 16" ;;
  *) exit 1 ;;
esac
for a in $(seq $first $last); do
  out=$E/${arm}_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['arrivals'], r['landed'], r['separation_losses'], r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
echo "$(date -u '+%F %T') chain $arm $first-$last done" >> $E/eval.log
