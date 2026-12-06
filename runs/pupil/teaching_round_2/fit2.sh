#!/bin/bash
# The second fit: emergencies, landing rates, closures (with waiting levels) and weather together, from the network
# kept, run from the head of the line (wip/runway-change). Six tenths of each set's sessions: what the machine's
# memory holds beside the flights in the air. bash fit2.sh <name> <epochs>   (never two fits at once)
cd /home/user/aac-rwy || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
name=$1; epochs=${2:-5}
pgrep -f "approach.ai.pupil fit" > /dev/null && { echo "a fit is running"; exit 1; }
sets=""
for s in s1_alone_surprises s3_aboard_surprises s4_hard_aboard_surprises s7_aboard s15_alone_closures s16_aboard_closures \
         s12_alone_weather s13_aboard_weather s14_hard_aboard_weather; do
  if [ ! -f $R/$s.npz ]; then
    # (the hard weather hours are the last to be recorded: the fit goes without them if they are not in yet)
    [ $s = s14_hard_aboard_weather ] && { echo "$(date -u '+%F %T') fit $name: without $s (not recorded yet)" >> $F/fit.log; continue; }
    echo "$(date -u '+%F %T') fit $name NOT STARTED: $s.npz is missing" >> $F/fit.log; exit 1
  fi
  [ -f $R/sub_$s.npz ] || .venv/bin/python $SC/teach/subset.py $R/$s.npz $R/sub_$s.npz 0.6 >> $F/subsets.log 2>&1
  sets="$sets $R/sub_$s.npz"
done
echo "$(date -u '+%F %T') fit $name begins: $epochs passes over six tenths of s1 s3 s4 s7 s15 s16 s12 s13 s14" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $sets --start runs/pupil/pupil_32_hard_hours.pt --epochs $epochs --out $F/$name.pt > $F/$name.log 2>&1
cp runs/pupil/teacher_weather/teacher_with_priority_closures_and_weather.json $F/$name.teacher.json
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
