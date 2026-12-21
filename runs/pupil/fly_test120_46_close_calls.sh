#!/bin/bash
# The 120 test sessions (hours kept back for testing, seed 2026), flown once with the standard of 18 December 2026 (the
# user's go of 19 December): pupil_64_trial with its pair and the emergency look, trying with the turns away from
# traffic, from each arrival's handover, in the stage 3 world and the trial world; the stall guard, the built stack rule,
# the 5 NM hold area, the no-closer rule, the closure hold, handover clear of storm cells, the level margin (300 ft) and
# the departure band, the climb-out check, the cutoff and carry-over (the last two act only at a
# change, and the test hours have none).
# Flown again on 21 December from the frozen worktree /home/user/aac-yard-fly (73ca53e) only to count close calls: the code is the same in flight, so every other figure should equal the record of 19 December.
cd "/home/user/aac-yard-fly" || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; E=$SC/test120_46cc
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
for a in "$@"; do
  out=$E/test_session_$a
  [ -f $out.csv ] && continue
  .venv/bin/python -m approach.ai.pupil fly --model runs/pupil/pupil_64_trial.pt --surprise-model runs/pupil/pupil_54_surprises_no_weather.pt --surprise-not-for-emergencies --surprise-not-for-changes --test --seed 2026 --sessions 120 --trying 2 --descents by_speed --slowing needed --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed --stall-guard 5 --part $a $((a + 1)) --out $out > $out.log 2>&1
  echo "$(date -u '+%F %T') test $a: $(grep "^{'session'" $out.log | head -1 | grep -o "'landed': [0-9]*\|'separation_losses': [0-9]*\|'go_arounds': [0-9]*\|'gaps_inside_minimum': [0-9]*\|'minutes_per_arrival_all': [0-9.]*\|'departure_wait_min': [0-9.]*\|'departures_held': [0-9]*\|'departure_held_min': [0-9.]*\|'losses_with_[a-z]*': [0-9]*" | cut -d: -f2 | tr '\n' ' ')" >> $E/eval.log
done
echo "$(date -u '+%F %T') done: $1..." >> $E/eval.log
