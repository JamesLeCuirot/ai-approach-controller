#!/bin/bash
# Teaching round 2, the no-harm check: a candidate (by default the blend of seeds 0, 1 and 2) flies every other kind of
# hour the standard of 18 December has records for, in the same setup: the 48 practice hours (standard:
# margin_band_practice48), 16 hours each with a closed runway, a landing rate and an emergency (seeds 9501-9503;
# stocktake_17dec/margin_band) and the first 16 storm hours (seed 9604; storms100/margin_band).
# From the frozen worktree /home/user/aac-blend-fly (c18b617: the standard's flying, with --blend).
# NAME, NET, EXTRA as in fly_net32.sh. bash noharm.sh "<kind> <session...>" ...
cd "${WORKTREE:-/home/user/aac-blend-fly}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; N=$SC/round2/nets
name=${NAME:-blend012}; net=${NET:-/home/user/aac-blend-fly/runs/pupil/pupil_64_trial.pt}
extra=${EXTRA-"--blend $N/std_seed1.pt $N/std_seed2.pt"}
E=$SC/r2eval/$name; mkdir -p $E
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
m="--model $net --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes $extra"
for job in "$@"; do
  set -- $job; kind=$1; shift
  case $kind in
    practice) more="--sessions 48" ;;
    closed) more="--busy 13 --splits train,train2 --sessions 16 --seed 9501 --closures 1" ;;
    rate) more="--busy 13 --splits train,train2 --sessions 16 --seed 9502 --rates 1" ;;
    emergency) more="--busy 13 --splits train,train2 --sessions 16 --seed 9503 --emergencies 1" ;;
    storms) more="--busy 13 --splits train,train2 --sessions 100 --seed 9604 --storms 2 --crews-avoid" ;;
    *) continue ;;
  esac
  for a in "$@"; do
    out=$E/${kind}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 $more --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $name $kind $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $SC/r2eval/eval.log
  done
done
echo "$(date -u '+%F %T') $name no-harm chain done" >> $SC/r2eval/eval.log
