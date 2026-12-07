#!/bin/bash
# Stage 3, the departure lesson: busy hours with Gatwick's real departures, the teacher leaving gaps for them
# (the kept network's teacher + departure_gaps), recorded from the frozen worktree /home/user/aac-dep-rec (e3977ec):
#   bash record.sh <set...>
cd /home/user/aac-dep-rec || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec
export PYTHONWARNINGS=ignore
T="--planner $SC/depgap/teacher_gaps.json --descents by_speed --slowing needed --departures"
K=runs/pupil/pupil_32_hard_hours.pt
for name in "$@"; do
  case $name in
    s24_alone_departures)  more="--seed 8131 --sessions 100 --busy 13" ;;
    s25_aboard_departures) more="--seed 8132 --sessions 100 --noise 0.08 --pupil $K --busy 13 --drill 0.008" ;;
    *) echo "which set? $name"; exit 1 ;;
  esac
  [ -f $R/$name.npz ] && continue
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T $more --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-240)" >> $R/record.log
done
echo "$(date -u '+%F %T') done: $*" >> $R/record.log
