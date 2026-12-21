#!/bin/bash
# The 15 recorded live hours flown again offline with today's standard (approach.live.shadow refly, its defaults),
# from the frozen worktree /home/user/aac-shadow-fly (fef25d5). One hour at a time, trying's copies two at a time.
cd /home/user/aac-shadow-fly || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; H=$SC/shadow_hours; E=$SC/shadow_refly
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN APPROACH_STACK_LEVELS APPROACH_STACK_ORDER APPROACH_INTERCEPT_MAX_DEG APPROACH_HOLD_AREA_NM APPROACH_NO_DEEPER APPROACH_NEW_PARTY APPROACH_CHECK_ROUTES APPROACH_SPEED_CHECK APPROACH_TRY_RESEED APPROACH_FLOW_CAP APPROACH_FLOW_RECENT APPROACH_CLOSURE_HOLD APPROACH_HANDOVER_CLEAR APPROACH_DEP_BAND APPROACH_MARGIN_CHANGE_MIN APPROACH_CHANGE_TRY_MARGIN APPROACH_CHANGE_TRY_MIN
for h in $(ls $H); do
  [ -f $E/$h.json ] && continue
  .venv/bin/python -m approach.live.shadow refly --out $H/$h --save $E/$h.session.json > $E/$h.log 2>&1
  tail -1 $E/$h.log | grep '^{' > $E/$h.json || rm -f $E/$h.json
  echo "$(date -u '+%F %T') $h: $(python3 -c "
import json; r=json.load(open('$E/$h.json')); print(r['handed_over'], r['landed'], r['separation_losses'], r['go_arounds'], r['gaps_inside_minimum'], r['minutes_per_arrival'])" 2>&1)" >> $E/eval.log
done
echo "$(date -u '+%F %T') refly done" >> $E/eval.log
