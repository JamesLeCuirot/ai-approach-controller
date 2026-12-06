#!/bin/bash
# Recordings with storm cells, for the second teaching round: the teacher that plans round weather, crews that go
# round it by themselves (branch wip/weather-seen): bash record3.sh <set...>
cd /home/user/aac-seen || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec
export PYTHONWARNINGS=ignore
T="--planner runs/pupil/teacher_weather/teacher_with_priority_closures_and_weather.json --descents by_speed --slowing needed"
K=runs/pupil/pupil_32_hard_hours.pt
for name in "$@"; do
  case $name in
    s12_alone_weather)       more="--seed 8112 --sessions 120 --weather 0.9 --emergencies 0.2" ;;
    s13_aboard_weather)      more="--seed 8113 --sessions 100 --noise 0.08 --pupil $K --busy 13 --weather 0.9 --emergencies 0.2" ;;
    s14_hard_aboard_weather) more="--seed 8114 --sessions 60 --noise 0.08 --pupil $K --busy 13 --hard 30 44 --weather 0.9" ;;
    *) echo "which set? $name"; exit 1 ;;
  esac
  [ -f $R/$name.npz ] && continue
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T $more --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-240)" >> $R/record.log
done
echo "$(date -u '+%F %T') done: $*" >> $R/record.log
