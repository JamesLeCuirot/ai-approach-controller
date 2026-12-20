#!/bin/bash
# Teaching round 2, the confirmation: once the screens are done, each arm flies the fresh change hours (seed 9806, 32
# sessions drawn, session 4 left out: its real hour was already used), hours no network or rule was chosen on:
# the standard (pupil_64_trial, seed 0), seeds 1 and 2 of its fit, and the blend of the three. Four chains an arm.
# From the frozen worktrees /home/user/aac-mbstd2-fly (425ce51) and, for the blend, /home/user/aac-blend-fly (c18b617).
SC=/tmp/claude-0/s/673045013810/scratchpad; N=$SC/round2/nets; F=$SC/round2_fly_fresh.sh
while pgrep -f "round2_learn.sh|resume_r2.sh" > /dev/null; do sleep 60; done
echo "$(date -u '+%F %T') confirm begins" >> $SC/round2/eval.log
C1="9806 0 1 2 3 5 6 7 8"; C2="9806 9 10 11 12 13 14 15 16"; C3="9806 17 18 19 20 21 22 23 24"; C4="9806 25 26 27 28 29 30 31"
arm() {  # <name> <network> [WORKTREE] [EXTRA]
  for c in "$C1" "$C2" "$C3" "$C4"; do
    SESSIONS=32 WORKTREE=${3:-/home/user/aac-mbstd2-fly} EXTRA="$4" bash $F $1 $2 "$c" &
  done
  wait
  echo "$(date -u '+%F %T') confirm $1 done" >> $SC/round2/eval.log
}
arm std_seed0 /home/user/aac-mbstd2-fly/runs/pupil/pupil_64_trial.pt
arm std_seed2 $N/std_seed2.pt
arm std_seed1 $N/std_seed1.pt
arm blend012 /home/user/aac-blend-fly/runs/pupil/pupil_64_trial.pt /home/user/aac-blend-fly "--blend $N/std_seed1.pt $N/std_seed2.pt"
echo "$(date -u '+%F %T') confirm all done" >> $SC/round2/eval.log
