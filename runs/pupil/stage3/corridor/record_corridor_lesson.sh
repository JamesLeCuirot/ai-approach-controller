#!/bin/bash
# Stage 3, the corridor lesson: busy hours with departures and the departure controller, the teacher keeping
# arrivals at 10,000 ft or above until across the departures' way (corridor_floor_ft), from the frozen worktree
# /home/user/aac-corr-rec (88a252b). bash record.sh <set...>
cd /home/user/aac-corr-rec || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad; R=$SC/teach/rec
export PYTHONWARNINGS=ignore
T="--planner $SC/corr/teacher_corridor.json --descents by_speed --slowing needed --departures --departure-control"
K=runs/pupil/pupil_32_hard_hours.pt
for name in "$@"; do
  case $name in
    s26_alone_corridor)  more="--seed 8141 --sessions 100 --busy 13" ;;
    s27_aboard_corridor) more="--seed 8142 --sessions 100 --noise 0.08 --pupil $K --busy 13 --drill 0.008" ;;
    *) echo "which set? $name"; exit 1 ;;
  esac
  [ -f $R/$name.npz ] && continue
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T $more --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-240)" >> $R/record.log
done
echo "$(date -u '+%F %T') done: $*" >> $R/record.log
