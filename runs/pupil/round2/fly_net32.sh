#!/bin/bash
# Teaching round 2, the screen: a network flies the 32 change hours (seeds 9505 and 9705, 16 each) in the standard of
# 18 December, in place of pupil_64_trial (the pair and every rule as they are). The standard had 8 losses of
# separation of every kind there; reseeded, the old standard had 3 and 7.
# From the frozen worktree /home/user/aac-mbstd2-fly (425ce51, main).
# bash fly_net32.sh <name> <network.pt> "<seed> <session...>" ...   (EXTRA: more fly arguments, e.g. --blend a.pt b.pt;
# WORKTREE: the frozen worktree to fly from; SESSIONS: how many sessions the seed's draw has, 16 unless given: the
# fresh change hours of the confirmation are seed 9806 with SESSIONS=32, session 4 left out, its real hour already used)
cd "${WORKTREE:-/home/user/aac-mbstd2-fly}" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; name=$1; net=$2; shift 2; E=$SC/r2eval/$name
mkdir -p $E
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
m="--model $net --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes"
for job in "$@"; do
  set -- $job; seed=$1; shift
  for a in "$@"; do
    out=$E/s${seed}_$a
    [ -f $out.csv ] && continue
    .venv/bin/python -m approach.ai.pupil fly $m --busy 13 --splits train,train2 --sessions ${SESSIONS:-16} --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --seed $seed --change 25 $EXTRA --part $a $((a + 1)) --out $out > $out.log 2>&1
    echo "$(date -u '+%F %T') $name s$seed $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
f=int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0)
print(r['arrivals'], r['landed'], f, r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $SC/r2eval/eval.log
  done
done
echo "$(date -u '+%F %T') $name chain done" >> $SC/r2eval/eval.log
