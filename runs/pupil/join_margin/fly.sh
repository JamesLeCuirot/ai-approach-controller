#!/bin/bash
# The join of the final (21 December): trying's margin (--margin 0.4: in its copies a pair within 3.3 NM of the other,
# closing, counts as a loss of separation) against the standard, to see whether it takes away the close calls where an
# aircraft is turned onto the final. Hours: the 48 practice hours (both arms) and the 32 change hours (m4; the
# standard's are runs/pupil/yardstick/std). From the frozen worktree /home/user/aac-yard-fly (73ca53e).
# bash fly.sh <arm: std|m4> <kind: practice|change> "<seed> <session...>" ...  (practice: seed is ignored, write 0)
cd /home/user/aac-yard-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; arm=$1; kind=$2; shift 2; E=$SC/join/$arm/$kind; mkdir -p $E
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
case $arm in std) extra="" ;; m4) extra="--margin 0.4" ;; *) exit 1 ;; esac
for job in "$@"; do
  set -- $job; seed=$1; shift
  for a in "$@"; do
    if [ $kind = practice ]; then out=$E/p_$a; more="--sessions 48"; else out=$E/s${seed}_$a; more="--busy 13 --splits train,train2 --sessions 16 --seed $seed --change 25"; fi
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more $extra --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm $kind $(basename $out): $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['close_calls'], r['go_arounds'], r['minutes_per_arrival_all'])" 2>&1)" >> $SC/join/eval.log
  done
done
echo "$(date -u '+%F %T') $arm $kind chain done" >> $SC/join/eval.log
