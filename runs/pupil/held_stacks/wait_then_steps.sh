#!/bin/bash
# The step-down helper's runs: closed (11:18 UTC), ordinary+emergency and change (12:02) started by hand; rate+storms
# once the held-count chains have all ended.
cd /tmp/claude-0/s/673045013810/scratchpad
while pgrep -f "fly_held.sh" >/dev/null; do sleep 60; done
S="35 17 6 7 10 20 28 24"
bash fly_steps.sh "rate $S" "storms $S"
