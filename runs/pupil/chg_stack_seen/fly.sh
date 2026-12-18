#!/bin/bash
# The 32 change hours (seeds 9505 and 9705) flown with the standard on main (425ce51: level margin 300, departure band) plus --stack-seen (by a stack, a level judged on what is seen), from /home/user/aac-mbstd2-fly.


cd /home/user/aac-mbstd2-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/seen32
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN
m="--model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for job in "$@"; do
  set -- $job; seed=$1; shift
  for a in "$@"; do
    out=$E/s${seed}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --sessions 16 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed $seed --change 25 --stack-seen --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') s$seed $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
  done
done
