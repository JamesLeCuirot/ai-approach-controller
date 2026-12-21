#!/bin/bash
# The yardstick check (20 December): the 32 change hours (seeds 9505, 9705) flown again with close calls counted
# (approach.scoring.close_pairs), in the standard of 18 December: std (pupil_64_trial: should give its records' losses
# again), std_reseed (the same, trying's draws from another seed: how far a flight moves on chance alone) and seed2
# (seed 2 of its fit). From the frozen worktree /home/user/aac-cc-fly (882f5cf). bash fly_cc32.sh <arm> "<seed> <session...>" ...
cd /home/user/aac-cc-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; arm=$1; shift; E=$SC/cc/$arm; mkdir -p $E
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
case $arm in
  std) net=runs/pupil/pupil_64_trial.pt ;;
  std_reseed) net=runs/pupil/pupil_64_trial.pt; export APPROACH_TRY_RESEED=1 ;;
  seed2) net=runs/pupil/round2/nets/std_seed2.pt ;;
  notry) net=runs/pupil/pupil_64_trial.pt; TRY=0 ;;
  *) exit 1 ;;
esac
for job in "$@"; do
  set -- $job; seed=$1; shift
  for a in "$@"; do
    out=$E/s${seed}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly --model $net --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --busy 13 --splits train,train2 --sessions 16 --trying ${TRY:-2} --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed $seed --change 25 --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $arm s$seed $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['close_calls'], r['go_arounds'], r['minutes_per_arrival_all'])" 2>&1)" >> $SC/cc/eval.log
  done
done
echo "$(date -u '+%F %T') $arm chain done" >> $SC/cc/eval.log
