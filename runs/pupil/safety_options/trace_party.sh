#!/bin/bash
# The new safety options' flights that lost more than the standard, flown again with every position kept.
# From /home/user/aac-deeper-fly (bf88b95). bash trace_party.sh <arm> "<set> <sessions...>" ...
cd /home/user/aac-deeper-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/ptrace; mkdir -p $E
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_NO_DEEPER
arm=$1; shift
case $arm in
  all) export APPROACH_NEW_PARTY=1 APPROACH_CHECK_ROUTES=1 APPROACH_SPEED_CHECK=1 ;;
  *) exit 1 ;;
esac
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for spec in "$@"; do
  set -- $spec; set_=$1; shift
  case $set_ in
    x9305|x9306) more="--seed ${set_#x} --sessions 32 --change 25" ;;
    *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${arm}_${set_}_$a
    [ -f $out.csv ] && continue
    KEEP=$out .venv/bin/python scripts/keep_flight_deps.py fly $m --busy 13 --splits train,train2 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') ptraced $arm $set_ $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]; print(r['landed'], r['separation_losses'], r['go_arounds'], r['minutes_per_arrival_all'])" 2>&1)" >> $SC/party/eval.log
  done
done
