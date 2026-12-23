#!/bin/bash
# What I propose as the standard (without foresight: learnt, seen 120 s, the traffic margin, the guide with pairs 120 s, the look-ahead's answers left alone, the departure rule:
# "prop") beside today's standard with foresight ("now"), on the five surprises: six judging-day hours each, never flown before (sessions 300 on), four at once.
SC=/tmp/claude-0/s/673045013810/scratchpad/r3; cd $SC; PY=/home/user/aac-order/.venv/bin/python; NET=/home/user/aac-order/runs/pupil/pupil_64_trial.pt; export PYTHONWARNINGS=ignore OMP_NUM_THREADS=1 J_TRACE=1 ROOT=/home/user/aac-yield-fly
one() { # <arm> <surprise> <session>
  case $2 in closed) more="--closures 1"; k=plain ;; rate) more="--rates 1"; k=plain ;; emergency) more="--emergencies 1"; k=plain ;; storms) more="--storms 2 --crews-avoid"; k=plain ;; change) more=""; k=change ;; esac
  n=sur_$1_$2; mkdir -p gated/$n/$k; { [ -f gated/$n/$k/$3.json ] || [ -f gated/$n/$k/$3.json.busy ]; } && return
  if [ $1 = prop ]; then J_SEEN=120 J_AHEAD=learnt J_LEVELS=1 J_SET="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1" $PY gate.py $n $NET $3 $(($3 + 1)) $k $more --traffic-margin > logs/gate_${n}_$3.log 2>&1
  else J_FORESIGHT=1 $PY gate.py $n $NET $3 $(($3 + 1)) $k $more > logs/gate_${n}_$3.log 2>&1; fi
  c=$(ls gated/sur_*/*/*.json | wc -l); [ $((c % 10)) = 0 ] && echo "surprises: $c of 60 flights" >> pipe.log; }
JOBS=""; for i in 0 1 2 3 4 5; do for s in "closed 300" "change 324" "storms 318" "rate 306" "emergency 312"; do set -- $s; for a in prop now; do JOBS="$JOBS $a:$1:$(($2 + i))"; done; done; done
line() { for j in $JOBS; do IFS=: read a s h <<< "$j"; one $a $s $h; done; }
for i in 1 2 3 4; do line & sleep 7; done; wait; echo "surprises done: $(ls gated/sur_*/*/*.json | wc -l) of 60 flights" >> pipe.log
