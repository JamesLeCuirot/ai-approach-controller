#!/bin/bash
# Waits for the built stack traces to end, then flies self-improvement round 1 in four chains (80 hours).
cd /tmp/claude-0/s/673045013810/scratchpad
while pgrep -f "keep_flight_deps.py fly" >/dev/null; do sleep 60; done
bash fly_round1.sh mixed 0 15 &
bash fly_round1.sh mixed 16 31 &
bash fly_round1.sh change 0 15 &
(bash fly_round1.sh storms 0 15; bash fly_round1.sh ordinary 0 15) &
wait
