#!/bin/bash
# The closed-runway hours with losses in the stocktake, flown again with every position kept, to trace the losses.
cd /home/user/aac-dc-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/stock/trace
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG
a=$1; out=$E/closed_$a
KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --closed 20 30 --part $a $((a + 1)) --out $out > $out.log 2>&1
echo "$(date -u '+%F %T') traced closed $a: $(grep "^{'session'" $out.log | tail -1 | grep -o "'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $SC/stock/eval.log
