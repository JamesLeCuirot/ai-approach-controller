#!/bin/bash
# The 120 test sessions (seed 2026) flown again with the standard of 12 December 2026 (as flown on them that day,
# runs/pupil/fly_test120_44.sh), trying's draws of crews taken from another seed (APPROACH_TRY_RESEED), all else the
# same: the user's go of 14 December, to show the spread of the benchmark's numbers. From /home/user/aac-reseed-fly
# (1bdbff6) with the hold area off (--hold-area 0), as the standard of 12 December had none.
# bash fly_test_reseed.sh <reseed> <sessions...>   (reseed 0: a check that it flies as the record did)
cd /home/user/aac-reseed-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; r=$1; shift; E=$SC/test120_r$r; mkdir -p $E
export PYTHONWARNINGS=ignore APPROACH_TRY_RESEED=$r
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_NO_DEEPER APPROACH_FLOW_CAP
for a in "$@"; do
  out=$E/test_session_$a
  [ -f $out.csv ] && continue
  pgrep -f -- "--out $out\$" > /dev/null && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --test --seed 2026 --sessions 120 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --hold-area 0 --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') test r$r $a: $(python3 -c "
import csv; r=list(csv.DictReader(open('$out.csv')))[0]
print(r['landed'], int(r['separation_losses'])+int(r.get('losses_with_departures') or 0)+int(r.get('losses_with_others') or 0), r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival_all'])" 2>&1)" >> $SC/testr.log
done
echo "$(date -u '+%F %T') chain done: r$r $1..." >> $SC/testr.log
