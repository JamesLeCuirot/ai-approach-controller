#!/bin/bash
# Arm cutdc: --change-cutoff --departures-clear.
# Arm cutcarrydc: --change-carry --change-cutoff --departures-clear (from 68a8c9c, with the count of a loss going on at the change fixed).
# Arms: carry (--change-carry), cutcarry (--change-carry --change-cutoff), cut (--change-cutoff), base (neither).
# The eight busiest change hours (change at minute 25) in the decided setup (trial-world network trying, stall guard
# at 5 minutes), with every aircraft carried on through the change as it was (--change-carry); "base": the same
# without it, a check that the code without the option flies as runs/pupil/avoid/change_v2/base_change_*.
# Each flight kept (scripts/keep_flight_deps.py) for tracing. From /home/user/aac-dc-fly (68a8c9c).
cd /home/user/aac-dc-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/carry
mkdir -p $E
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
for job in "$@"; do
  arm=${job%%:*}; a=${job##*:}
  extra=""; [ $arm = carry ] && extra="--change-carry"; [ $arm = cutcarry ] && extra="--change-carry --change-cutoff"; [ $arm = cut ] && extra="--change-cutoff"; [ $arm = cutcarrydc ] && extra="--change-carry --change-cutoff --departures-clear"; [ $arm = cutdc ] && extra="--change-cutoff --departures-clear"
  out=$E/${arm}_change_$a
  [ -f $out.csv ] && continue
  KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --change 25 $extra --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') $arm change $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') chain $* done" >> $E/eval.log
