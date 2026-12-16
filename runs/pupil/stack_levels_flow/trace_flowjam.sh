#!/bin/bash
# Closed-runway hour 1 (seed 9401, the cascade hour) flown with today's standard (b858f60: built, hold area 5, no-closer)
# and flow control (APPROACH_FLOW_CAP=8), every position kept, on the standard's own draws ($1=0) or the first reseed's
# ($1=1): why flow control does not stop the cascade. From the frozen copy /home/user/aac-closer-fly.
cd /home/user/aac-closer-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; rs=$1; cap=${2:-8}; out=$SC/jam2/flow${cap}_r${rs}_c9401_1
[ -f $out.csv ] && exit 0
export PYTHONWARNINGS=ignore PYTHONPATH=. APPROACH_FLOW_CAP=$cap
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_NO_DEEPER APPROACH_TRY_RESEED
[ "$rs" != 0 ] && export APPROACH_TRY_RESEED=$rs
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed 9401 --sessions 16 --closures 1 --part 1 2 --out $out > $out.log 2>&1
echo "$(date -u '+%F %T') flow jam traced (cap $cap, reseed $rs): $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; print(r['landed'], r['arrivals'], r['separation_losses'], r.get('losses_with_departures'), r.get('losses_with_others'), r['go_arounds'], r['minutes_per_arrival_all'], r.get('held_upstream'), r.get('still_held_at_end'), r.get('upstream_minutes'))" 2>&1)" >> $SC/jam2/eval.log
