#!/bin/bash
# The control's closed-runway hour 1 (seed 9401, APPROACH_TRY_RESEED=1: 13 losses, 22 of 33 landed), flown again with
# every position kept, to see how the jam begins. From /home/user/aac-reseed-fly (1bdbff6).
cd /home/user/aac-reseed-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; out=$SC/jam/reseed_c9401_1
export PYTHONWARNINGS=ignore PYTHONPATH=. APPROACH_TRY_RESEED=1
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_NO_DEEPER
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed 9401 --sessions 16 --closures 1 --part 1 2 --out $out > $out.log 2>&1
echo "$(date -u '+%F %T') jam traced: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; print(r['landed'], r['separation_losses'], r['go_arounds'], r['minutes_per_arrival_all'])" 2>&1)" >> $SC/party/eval.log
