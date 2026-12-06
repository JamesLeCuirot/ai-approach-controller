#!/bin/bash
# Emergency hours where priority matters (busy and hard hours, an emergency in every session, drawn from the back of
# the queue), recorded from the branch wip/emergency-lesson (aac-urg): bash record5.sh <set...>
cd /home/user/aac-urg || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec
export PYTHONWARNINGS=ignore
T="--planner runs/pupil/teacher_weather/teacher_with_priority_closures_and_weather.json --descents by_speed --slowing needed"
K=runs/pupil/pupil_32_hard_hours.pt
for name in "$@"; do
  case $name in
    s18_alone_emergencies)       more="--seed 8112 --sessions 100 --busy 13 --emergencies 1.0 --emergency-picks 0.6 1.0" ;;
    s19_aboard_emergencies)      more="--seed 8113 --sessions 100 --noise 0.08 --pupil $K --busy 13 --drill 0.008 --emergencies 1.0 --emergency-picks 0.6 1.0" ;;
    s20_hard_aboard_emergencies) more="--seed 8114 --sessions 60 --noise 0.08 --pupil $K --busy 13 --hard 30 44 --emergencies 1.0 --emergency-picks 0.5 1.0" ;;
    *) echo "which set? $name"; exit 1 ;;
  esac
  [ -f $R/$name.npz ] && continue
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T $more --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-240)" >> $R/record.log
done
echo "$(date -u '+%F %T') done: $*" >> $R/record.log
