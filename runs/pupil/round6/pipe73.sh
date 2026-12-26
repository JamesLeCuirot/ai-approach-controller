#!/bin/bash
# The fresh hours of pipe72 (stopped at 14 hours each: the three fixes cost a minute an arrival, t 3.8, for no fewer losses), now with two of the fixes: steps in and room, without sticking ("fresh_two")
# look-ahead, the standard ("fresh_std") beside the guide's three fixes ("fresh_firm"), turn about so that part of it is balanced. From aac-guide3-fly. Starts when pipe71's first arm (steps) is done, and stops
# pipe71 there (its second arm is flown at the end here). Skips what is there; rm gated/fresh_*/*/*.busy before a restart. Log r6/pipe.log.
SC=/tmp/claude-0/s/673045013810/scratchpad; cd $SC/r3; PY=/home/user/aac-order/.venv/bin/python; NET=/home/user/aac-order/runs/pupil/pupil_64_trial.pt; export PYTHONWARNINGS=ignore ROOT=/home/user/aac-guide3-fly J_TRACE=1 J_SEEN=120 J_AHEAD=learnt J_LEVELS=1
B="APPROACH_TRAFFIC_GUIDE=known APPROACH_GUIDE_PAIRS_S=120 APPROACH_GUIDE_YIELDS=1 APPROACH_GUIDE_SPREAD_S=60"; F="$B APPROACH_GUIDE_STEPS_IN_S=120 APPROACH_GUIDE_ROOM_NM=1"
one() { # <arm> <surprise> <session>
  case $2 in closed) more="--closures 1"; k=plain ;; rate) more="--rates 1"; k=plain ;; emergency) more="--emergencies 1"; k=plain ;; storms) more="--storms 2 --crews-avoid"; k=plain ;; change) more=""; k=change ;; ordinary) more=""; k=plain ;; esac
  n=fresh_$1_$2; mkdir -p gated/$n/$k; { [ -f gated/$n/$k/$3.json ] || [ -f gated/$n/$k/$3.json.busy ]; } && return
  if [ $1 = two ]; then export J_SET="$F"; else export J_SET="$B"; fi
  (OMP_NUM_THREADS=1 $PY gate.py $n $NET $3 $(($3 + 1)) $k $more --traffic-margin > logs/gate_${n}_$3.log 2>&1; c=$(ls gated/fresh_*/*/*.json | wc -l); [ $((c % 12)) = 0 ] && echo "fresh hours, two fixes: $c flights in all" >> ../r6/pipe.log) & }
JOBS=""; for i in 0 1 2 3 4 5; do for s in "ordinary $((400 + 4 * i))" "closed $((300 + i))" "ordinary $((401 + 4 * i))" "change $((324 + i))" "ordinary $((402 + 4 * i))" "storms $((318 + i))" "ordinary $((403 + 4 * i))" "rate $((306 + i))" "emergency $((312 + i))"; do set -- $s; JOBS="$JOBS two:$1:$2 std:$1:$2"; done; done
for j in $JOBS; do while [ $(ls gated/fresh_*/*/*.busy 2>/dev/null | wc -l) -ge 4 ]; do sleep 3; done; IFS=: read a s h <<< "$j"; one $a $s $h; sleep 10; done
while [ $(ls gated/fresh_*/*/*.busy 2>/dev/null | wc -l) -gt 0 ]; do sleep 3; done; echo "fresh hours done: $(ls gated/fresh_*/*/*.json | wc -l) flights in all" >> ../r6/pipe.log
