#!/bin/bash
# three chains over the 48 practice sessions, each session in one chain only
F=/tmp/claude-0/s/673045013810/scratchpad/trial/fly.sh
(bash $F $(seq 0 3 47)) &
(bash $F $(seq 1 3 47)) &
(bash $F $(seq 2 3 47)) &
wait
echo "$(date -u '+%F %T') TRIAL WORLD PRACTICE: all 48 done" >> /tmp/claude-0/s/673045013810/scratchpad/trial/eval.log
