#!/bin/bash
# Test hours with close calls flown again keeping every position (scripts/keep_flight.py: the same flight), to see
# where our AI's close calls happen. From the frozen worktree /home/user/aac-yard-fly (73ca53e).
cd /home/user/aac-yard-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/ccwhere
export PYTHONWARNINGS=ignore PYTHONPATH=.
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
for a in "$@"; do
  out=$E/test_$a
  [ -f $out.csv ] && continue
  KEEP=$out .venv/bin/python scripts/keep_flight.py fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --test --seed 2026 --sessions 120 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') kept test hour $a: $(tail -1 $out.csv | cut -d, -f1-8)" >> $E/eval.log
done
echo "$(date -u '+%F %T') done" >> $E/eval.log
