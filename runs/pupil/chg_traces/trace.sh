#!/bin/bash
# Stocktake hours flown with the level margin and the departure band, again with every position kept.
# From the frozen copy /home/user/aac-depband-fly (ecc0e42). bash trace_stockmb.sh "<arm> <hours...>"
cd /home/user/aac-depband-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/stockmbtrace
export PYTHONWARNINGS=ignore PYTHONPATH=. APPROACH_DEP_BAND=1
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
set -- $1; arm=$1; shift
case $arm in
  closed) more="--seed 9501 --closures 1" ;; rate) more="--seed 9502 --rates 1" ;;
  emergency) more="--seed 9503 --emergencies 1" ;; change) more="--seed 9505 --change 25" ;; change2) more="--seed 9705 --change 25" ;; *) exit 1 ;;
esac
for a in "$@"; do
  out=$E/${arm}_$a
  [ -f $out.csv ] && continue
  KEEP=$out .venv/bin/python $SC/tools/keep_storm.py fly $m --busy 13 --splits train,train2 --sessions 16 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --level-margin 300 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') traced $arm $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; print(r['landed'], r['separation_losses'], r.get('losses_with_departures'))" 2>&1) | record: $(python3 -c "
import csv; r=list(csv.DictReader(open('$( [ $arm = change2 ] && echo $SC/chg2/mb_$a.csv || echo $SC/stockmb/${arm}_$a.csv )')))[0]; print(r['landed'], r['separation_losses'], r.get('losses_with_departures'))")" >> $E/eval.log
done
