#!/bin/bash
# Practice sessions (seed 2028) with an aircraft that declares an emergency twenty minutes in (--emergency 20 PICK;
# branch wip/together), flown by the network kept, trying before it speaks:
#   session_<n>_baseline.csv   nothing acts on the emergency: how the network of today treats it
#   session_<n>_priority.csv   with --priority: off its stack, told to expedite, a way straight in looked for with
#                              room made, its minutes weighing heavily in every copy's score
# Each row's last columns: the aircraft, how far out it was, its minutes from the call to landing, the least it could
# have taken, and how many aircraft that were not on the final approach when it called landed ahead of it.
# Run from the repository's root: bash runs/pupil/emergency/fly.sh <arm> <pick> <sessions...>. One session at a time.
cd "$(dirname "$0")/../../.." || exit 1
O=runs/pupil/emergency
export PYTHONWARNINGS=ignore
unset APPROACH_EXPEDITES APPROACH_LEVEL_MARGIN_FT APPROACH_STACK_SEEN
H="fly --model kept --sessions 48 --trying 2 --descents by_speed --slowing needed"
say() { echo "$(date -u '+%F %T') $*" >> $O/fly.log; }
arm=$1; pick=$2; shift 2
case $arm in
  baseline) more="" ;;
  priority) more="--priority" ;;
  *) echo "which arm?"; exit 1 ;;
esac
say "begin $arm pick $pick: $*"
for a in "$@"; do
  name=session_${a}_pick_${pick}_$arm
  [ -f $O/$name.csv ] && continue
  .venv/bin/python -m approach.ai.pupil $H --emergency 20 $pick $more --part $a $((a + 1)) --out $O/$name > $O/$name.log 2>&1
  say "$name: $(grep TOTAL $O/$name.log | cut -c7-200) | $(tail -1 $O/$name.csv | awk -F, '{print $(NF-0)}' > /dev/null; .venv/bin/python -c "
import csv
r = list(csv.DictReader(open('$O/$name.csv')))[0]
print('emergency', r.get('emergency'), r.get('emergency_nm_out'), 'NM out' + (' holding' if r.get('emergency_holding') == '1' else '') + ':', r.get('emergency_minutes'), 'min (least', r.get('emergency_least_min') + '), landed ahead of it', r.get('emergency_overtaken'), 'of them from further out', r.get('emergency_passed_by'))")"
done
say "done $arm pick $pick"
