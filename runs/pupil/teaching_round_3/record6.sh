#!/bin/bash
# Takeover hours: a taught network flies alone to a drawn minute (20 to 45), then the teacher takes the traffic as it
# stands and its part is recorded: the way on from wherever the network had got to (full stacks after a surprise).
# From the branch wip/priority-room (aac-room): bash record6.sh <set...>
cd /home/user/aac-room || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
T="--planner runs/pupil/teacher_weather/teacher_with_priority_closures_and_weather.json --descents by_speed --slowing needed --takeover 20 45"
for name in "$@"; do
  case $name in
    s21_takeover_busy)    more="--pupil $F/pupil_52_emergency_lesson.pt --seed 8121 --sessions 70 --busy 13 --closures 0.6 --rates 0.3 --emergencies 0.3" ;;
    s22_takeover_hard)    more="--pupil $F/pupil_52_emergency_lesson.pt --seed 8122 --sessions 50 --busy 13 --hard 30 44 --closures 0.6 --rates 0.3" ;;
    s23_takeover_weather) more="--pupil $F/pupil_51_all_surprises.pt --seed 8123 --sessions 50 --busy 13 --weather 0.9" ;;
    *) echo "which set? $name"; exit 1 ;;
  esac
  [ -f $R/$name.npz ] && continue
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T $more --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-240)" >> $R/record.log
done
echo "$(date -u '+%F %T') done: $*" >> $R/record.log
