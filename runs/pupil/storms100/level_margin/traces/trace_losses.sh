#!/bin/bash
# Storm hours with the 300 ft level margin: the new losses with departures (seed 9604), flown again with every position, each aircraft's in_cell and the cells kept.
# From the frozen copy /home/user/aac-hcstd-fly (fa4ec00, handover clear standard). bash trace_storms.sh <hours...>
cd /home/user/aac-hcstd-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/marginloss
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for a in "$@"; do
  out=$E/storms_$a
  [ -f $out.csv ] && continue
  KEEP=$out .venv/bin/python $SC/tools/keep_storm.py fly $m --busy 13 --splits train,train2 --sessions 100 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed 9604 --storms 2 --crews-avoid --level-margin 300 --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') traced storms $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; print(r['landed'], r['separation_losses'], r.get('storm_entries'))" 2>&1) | record: $(python3 -c "
import csv; r=list(csv.DictReader(open('$SC/margin100/margin_$a.csv')))[0]; print(r['landed'], r['separation_losses'], r.get('storm_entries'))")" >> $E/eval.log
done
echo "$(date -u '+%F %T') trace chain done: $*" >> $E/eval.log
