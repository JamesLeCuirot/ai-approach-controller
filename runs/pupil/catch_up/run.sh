#!/bin/bash
# The arrangement with catch-ups counted (--catch-up 300) on every arm, the eight busiest hours: three chains.
F=/tmp/claude-0/s/673045013810/scratchpad/catch/fly_extra.sh
export EXTRA="--catch-up 300"
(bash $F catch practice 35 17 6 7 10 20 28 24; bash $F catch closed 35 17 6 7 10 20 28 24) &
(bash $F catch storms 17 6 10 20 28 24; bash $F catch rate 35 17 6 7 10 20 28 24) &
(until [ -f /tmp/claude-0/s/673045013810/scratchpad/catch/catch_session_6_change.csv ]; do sleep 30; done; bash $F catch change 35 17 7 10 20 28 24; bash $F catch emergency 35 17 6 7 10 20 28 24) &
wait
echo "$(date -u '+%F %T') CATCH-UPS COUNTED: all six arms done" >> /tmp/claude-0/s/673045013810/scratchpad/catch/eval.log
