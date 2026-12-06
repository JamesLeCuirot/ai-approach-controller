#!/bin/bash
# The recordings for the first teaching round with surprises (6 December 2026): bash record.sh <set...>
# Each set is one `pupil teach` run with the teacher that gives an emergency priority, in the world where crews come
# down and slow down as real ones do. Not kept in the repository (made again from these lines in about three hours
# of one core).
cd /home/user/aac-teach || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec
export PYTHONWARNINGS=ignore
T="--planner runs/pupil/teacher_priority/teacher_with_priority.json --descents by_speed --slowing needed"
K=runs/pupil/pupil_32_hard_hours.pt
for name in "$@"; do
  case $name in
    s1_alone_surprises)       more="--seed 8101 --sessions 120 --emergencies 0.8 --rates 0.3" ;;
    s2_disturbed_surprises)   more="--seed 8102 --sessions 100 --noise 0.05 --emergencies 0.8 --rates 0.3" ;;
    s3_aboard_surprises)      more="--seed 8103 --sessions 100 --noise 0.08 --pupil $K --busy 13 --drill 0.008 --emergencies 0.8 --rates 0.3" ;;
    s4_hard_aboard_surprises) more="--seed 8104 --sessions 80 --noise 0.08 --pupil $K --busy 13 --hard 30 44 --emergencies 0.8 --rates 0.2" ;;
    s5_hard_alone_surprises)  more="--seed 8105 --sessions 60 --busy 13 --hard 30 44 --emergencies 0.8 --rates 0.2" ;;
    s6_alone)                 more="--seed 8106 --sessions 60" ;;
    s7_aboard)                more="--seed 8107 --sessions 60 --noise 0.08 --pupil $K --busy 13 --drill 0.008" ;;
    s8_hard_aboard)           more="--seed 8108 --sessions 60 --noise 0.08 --pupil $K --busy 13 --hard 30 44" ;;
    *) echo "which set? $name"; exit 1 ;;
  esac
  [ -f $R/$name.npz ] && continue
  s=$(date +%s)
  .venv/bin/python -m approach.ai.pupil teach $T $more --out $R/$name.npz > $R/$name.log 2>&1
  echo "$(date -u '+%F %T') $name: $(( ($(date +%s) - s) / 60 )) min | $(grep TOTAL $R/$name.log | cut -c7-240)" >> $R/record.log
done
echo "$(date -u '+%F %T') done: $*" >> $R/record.log
