#!/bin/bash
# The third arm of the surprises test: without foresight and without the guide, the traffic margin or the departure rule ("blind" = seen_ahead's settings), on the same 30 hours as
# pipe26, to tell what losing foresight costs from what the guide does. After pipe26.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; NET=/home/user/aac-order/runs/pupil/pupil_64_trial.pt; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 J_SEEN=120 J_AHEAD=learnt ROOT=/home/user/aac-yield-fly
while pgrep -f "bash pipe26.sh" > /dev/null; do sleep 15; done
one() { # <surprise> <session>
  k=plain; case $1 in closed) more="--closures 1" ;; rate) more="--rates 1" ;; emergency) more="--emergencies 1" ;; storms) more="--storms 2 --crews-avoid" ;; change) more=""; k=change ;; esac
  n=sur_blind_$1; mkdir -p gated/$n/$k; { [ -f gated/$n/$k/$2.json ] || [ -f gated/$n/$k/$2.json.busy ]; } && return
  $PY gate.py $n $NET $2 $(($2 + 1)) $k $more > logs/gate_${n}_$2.log 2>&1; c=$(ls gated/sur_blind_*/*/*.json | wc -l); [ $((c % 10)) = 0 ] && echo "surprises, no foresight and no guide: $c of 30 flights" >> pipe.log; }
JOBS=""; for i in 0 1 2 3 4 5; do for s in "closed 300" "change 324" "storms 318" "rate 306" "emergency 312"; do set -- $s; JOBS="$JOBS $1:$(($2 + i))"; done; done
line() { for j in $JOBS; do IFS=: read s h <<< "$j"; one $s $h; done; }
for i in 1 2 3 4; do line & sleep 7; done; wait; echo "surprises, no foresight and no guide: done, $(ls gated/sur_blind_*/*/*.json | wc -l) of 30" >> pipe.log
