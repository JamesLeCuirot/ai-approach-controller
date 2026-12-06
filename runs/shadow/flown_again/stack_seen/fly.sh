#!/bin/bash
# The thirteen recorded live hours flown again with the safeguards' second round (branch wip/stack-seen): the margin
# with its stack rules (--level-margin 300), trying's catch-up (--catch-up 300), a level by a stack judged on what is
# seen (--stack-seen) and an aircraft on the localiser left at its level (--no-final-levels):
#   <hour>_safeguards_2.json   beside ../<hour>_safeguards.json and ../<hour>_as_it_stands.json
# Run from the repository's root: bash runs/shadow/flown_again/stack_seen/fly.sh. One at a time; it carries on where it stopped.
cd "$(dirname "$0")/../../../.." || exit 1
O=runs/shadow/flown_again/stack_seen
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
for h in 2026-11-18T1822 2026-11-19T1024 2026-11-25T1708 2026-11-27T1411 2026-11-28T1605 2026-11-29T1602 2026-11-29T1839 2026-11-30T0629 2026-12-01T0628 2026-12-01T1814 2026-12-04T1519 2026-12-05T1004 2026-12-05T1154; do
  how=safeguards_2
  [ -f $O/${h}_$how.json ] && continue
  .venv/bin/python -m approach.live.shadow refly --out runs/shadow/$h --pupil kept --trying 2 --catch-up 300 --level-margin 300 --stack-seen --no-final-levels > $O/${h}_$how.log 2>&1
  grep '^{' $O/${h}_$how.log | tail -1 > $O/${h}_$how.part
  if [ -s $O/${h}_$how.part ]; then mv $O/${h}_$how.part $O/${h}_$how.json; else rm -f $O/${h}_$how.part; fi
  echo "$(date -u '+%F %T') $h $how: $(.venv/bin/python -c "
import json
r = json.load(open('$O/${h}_$how.json'))
print(r['landed'], 'of', r['handed_over'], 'landed,', r['separation_losses'], 'losses,', r['go_arounds'], 'go-arounds,',
      r['gaps_inside_minimum'], 'gaps,', r['minutes_per_arrival'], 'min, margin', r.get('level_margin_ft'), 'stack seen', r.get('stack_seen'), 'final levels', r.get('levels_tried_on_the_final_approach'))" 2>&1 | tail -1)" >> $O/fly.log
done
echo "$(date -u '+%F %T') done" >> $O/fly.log
