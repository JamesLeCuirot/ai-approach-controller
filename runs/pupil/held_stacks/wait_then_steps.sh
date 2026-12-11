#!/bin/bash
# The step-down helper's runs: the closed-runway hours at once (started by hand at 11:19 UTC), and the other three
# chains once the held-count chains have all ended.
cd /tmp/claude-0/s/673045013810/scratchpad
while pgrep -f "fly_held.sh" >/dev/null; do sleep 60; done
S="35 17 6 7 10 20 28 24"
bash fly_steps.sh "ordinary $S" "emergency $S" &
bash fly_steps.sh "rate $S" "storms $S" &
bash fly_steps.sh "change $S" &
wait
