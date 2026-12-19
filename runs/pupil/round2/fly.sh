#!/bin/bash
# Teaching round 2 (the user's go of 19 December: teach the network), the lessons: the standard of 18 December flies
# 48 training-day hours with a change of runway at minute 25, every look kept (looks.jsonl) and every step as flown
# (npz). Training days only (train, train2; hours with 13 or more arrivals), seed 9802: never the practice or test
# hours, nor the fresh hours the standard is measured on (9501-9505, 9604, 9705).
# From the frozen worktree /home/user/aac-mbstd2-fly (425ce51, main). bash fly.sh <first> <last>
cd "${WORKTREE:-/home/user/aac-mbstd2-fly}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/round2
mkdir -p $E
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
for a in $(seq $1 $2); do
  out=$E/change_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --seed 9802 --sessions 48 --busy 13 --splits train,train2 --change 25 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') change $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['arrivals'], r['landed'], r['separation_losses'], r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $E/eval.log
done
echo "$(date -u '+%F %T') chain $1-$2 done" >> $E/eval.log
