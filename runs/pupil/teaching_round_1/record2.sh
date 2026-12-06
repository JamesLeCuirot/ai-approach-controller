#!/bin/bash
# More recordings for the first teaching round: hours with the runway closed for some minutes, flown by the teacher
# that keeps landings out of a closure (branch wip/planner-closures): bash record2.sh <set...>
cd /home/user/aac-close || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec
export PYTHONWARNINGS=ignore
T="--planner runs/pupil/teacher_closures/teacher_with_priority_and_closures.json --descents by_speed --slowing needed"
K=runs/pupil/pupil_32_hard_hours.pt
for name in "$@"; do
  case $name in
    s9_alone_closures)        more="--seed 8109 --sessions 100 --closures 0.9 --emergencies 0.3 --rates 0.2" ;;
    s10_aboard_closures)      more="--seed 8110 --sessions 80 --noise 0.08 --pupil $K --busy 13 --closures 0.9 --emergencies 0.3" ;;
    s11_hard_aboard_closures) more="--seed 8111 --sessions 60 --noise 0.08 --pupil $K --busy 13 --hard 30 44 --closures 0.9" ;;
    *) echo "which set? $name"; exit 1 ;;
  esac
  [ -f $R/$name.npz ] && continue
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T $more --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-240)" >> $R/record.log
done
echo "$(date -u '+%F %T') done: $*" >> $R/record.log
