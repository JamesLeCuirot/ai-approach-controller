#!/bin/bash
# The first teaching round with surprises: the network kept taught on with recordings of record.sh and record2.sh
# (emergencies, landing rates, closures; ordinary hours beside them). Run from the branch wip/planner-closures.
# bash fit.sh <name> <epochs> [sets...]   (never two fits at once)
# The sets by default are six of the eleven recorded (540 hours): all eleven are some 850,000 pictures, more than
# this machine's memory holds beside the flights in the air, and nine hours of fitting.
cd /home/user/aac-close || exit 1
SC=/tmp/claude-0/s/673045013810/scratchpad
R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
name=$1; epochs=${2:-5}; shift 2
[ $# -gt 0 ] || set -- s1_alone_surprises s3_aboard_surprises s4_hard_aboard_surprises s7_aboard s9_alone_closures s10_aboard_closures
pgrep -f "approach.ai.pupil fit" > /dev/null && { echo "a fit is running"; exit 1; }
sets=""
for s in "$@"; do
  [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit $name NOT STARTED: $s.npz is missing" >> $F/fit.log; exit 1; }
  sets="$sets $R/$s.npz"
done
echo "$(date -u '+%F %T') fit $name begins: $epochs passes over $*" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $sets --start runs/pupil/pupil_32_hard_hours.pt --epochs $epochs --out $F/$name.pt > $F/$name.log 2>&1
cp runs/pupil/teacher_closures/teacher_with_priority_and_closures.json $F/$name.teacher.json
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
