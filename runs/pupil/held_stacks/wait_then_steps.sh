#!/bin/bash
# Waits for the held-count chains to end, then flies the same six sets of hours with --stack-steps, four chains.
cd /tmp/claude-0/s/673045013810/scratchpad
while pgrep -f "fly_held.sh" >/dev/null; do sleep 60; done
S="35 17 6 7 10 20 28 24"
bash fly_steps.sh "ordinary $S" "emergency $S" &
bash fly_steps.sh "rate $S" "storms $S" &
bash fly_steps.sh "closed $S" &
bash fly_steps.sh "change $S" &
wait
