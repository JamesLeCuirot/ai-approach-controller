#!/bin/bash
# a8c6832 (the guide, eyes, floors and flying without foresight, all off): the whole suite and the two check flights, with every rule off and
# --margin 0 (to equal the records), then with the standard (margin 0.4). From the frozen worktree /home/user/aac-nofore-fly.
SC=/tmp/claude-0/s/673045013810/scratchpad; D=$SC/noforechk
cd /home/user/aac-nofore-fly || exit 1
export PYTHONWARNINGS=ignore
unset APPROACH_FORESIGHT APPROACH_AHEAD APPROACH_SEEN_S APPROACH_DEP_LEVELS APPROACH_REAL_FLOORS APPROACH_TRAFFIC_GUIDE APPROACH_GUIDE_PAIRS_S APPROACH_GUIDE_YIELDS APPROACH_EYES APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
for way in "none 0 off off off 0 off 0 old" "built 5 on 5 on 300 on 0.4 old" "built 5 on 5 on 300 on 0.4 new"; do
  set -- $way; rule=$1; nm=$2; nc=$3; ch=$4; hc=$5; lm=$6; db=$7; mg=$8; w=$rule$nm$nc$ch$hc$lm$db$mg$9; [ $9 = old ] && X="--foresight on --guide off --departure-levels off --no-traffic-margin" || X=""
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed --stack-rule $rule --hold-area $nm --no-closer $nc --closure-hold $ch --handover-clear $hc --level-margin $lm --dep-band $db --margin $mg $X --part 0 1 --out $D/practice_0_$w > $D/practice_0_$w.log 2>&1
  echo "$(date -u '+%F %T') a8c6832 practice 0 ($w): $(tail -1 $D/practice_0_$w.csv | cut -d, -f1-8) | record: $(sed -n 2p runs/pupil/practice_33_network_taught_on_with_hard_hours_trying.csv | cut -d, -f1-8)" >> $SC/suites.log
  .venv/bin/python -m approach.ai.pupil fly --model kept --sessions 24 --first 2 --seed 7201 --busy 13 --hard 26 36 --steady 2 --trying 2 --planner runs/pupil/pupil_32_hard_hours.teacher.json --descents by_speed --slowing needed --stack-rule $rule --hold-area $nm --no-closer $nc --closure-hold $ch --handover-clear $hc --level-margin $lm --dep-band $db --margin $mg $X --part 8 9 --out $D/hard_hour_8_$w > $D/hard_hour_8_$w.log 2>&1
  echo "$(date -u '+%F %T') a8c6832 hard hour 8 ($w): $(tail -1 $D/hard_hour_8_$w.csv | cut -d, -f1-8) | record: $(grep '^10,' runs/pupil/hard_hours_12_first_hard_hours_pass_trying.csv | cut -d, -f1-8)" >> $SC/suites.log
done
echo "$(date -u '+%F %T') a8c6832 checks done" >> $SC/suites.log
