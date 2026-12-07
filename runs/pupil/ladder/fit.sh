#!/bin/bash
# The ladder lesson (7 December, the user's choice: teach the network to run each stack as a ladder). From the network
# KEPT, over the teacher's ordinary busy and hard hours (alone, with the network aboard, and the takeover hours where
# the teacher sorts out full stacks the network left), every answer for an aircraft of a stack counting STACK times
# (fit --stack-weight). No hour with a surprise in it: the network kept has its pair for those.
#   bash runs/pupil/ladder/fit.sh <name> <epochs> <stack weight>      (never two fits at once)
# Run from the repository's root; SC is the scratch folder that holds the recordings (teaching_round_1 to 3 make them).
SC=${SC:-/tmp/claude-0/s/673045013810/scratchpad}
R=$SC/teach/rec; F=$SC/teach/fit
export PYTHONWARNINGS=ignore
name=$1; epochs=${2:-4}; weight=${3:-5}
pgrep -f "approach.ai.pupil fit" > /dev/null && { echo "$(date -u '+%F %T') fit $name NOT STARTED: a fit is running" >> $F/fit.log; exit 1; }
sets=""
for s in s6_alone s7_aboard s8_hard_aboard s21_takeover_busy s22_takeover_hard; do
  [ -f $R/$s.npz ] || { echo "$(date -u '+%F %T') fit $name NOT STARTED: $s.npz is missing" >> $F/fit.log; exit 1; }
  sets="$sets $R/$s.npz"
done
echo "$(date -u '+%F %T') fit $name begins: $epochs passes from the network kept, ordinary busy and hard hours and the takeover hours, an answer for an aircraft of a stack counting $weight times" >> $F/fit.log
.venv/bin/python -m approach.ai.pupil fit --data $sets --start runs/pupil/pupil_32_hard_hours.pt --epochs $epochs --stack-weight $weight --out $F/$name.pt > $F/$name.log 2>&1
echo "$(date -u '+%F %T') fit $name done: $(tail -1 $F/$name.log | cut -c1-300)" >> $F/fit.log
