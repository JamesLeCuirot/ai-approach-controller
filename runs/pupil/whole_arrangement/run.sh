#!/bin/bash
# The whole arrangement, second run, with NO stack-level rule (7 December): the network kept, the fifth taught network
# answering while a surprise is told, a change of runway unseen, the look for an emergency. Three chains, one arm each
# (fly_free.sh skips sessions already flown). The landing-rate and closed-runway arms are the pair's flights already
# flown ($SC/teach/eval4, eval5: the same arrangement; the look does nothing without an emergency), and ordinary hours
# are the network kept's record (practice_33): not flown again.
F=/tmp/claude-0/s/673045013810/scratchpad/left/fly_free.sh
S="35 17 6 7 10 20 28 24"
export OUT=/tmp/claude-0/s/673045013810/scratchpad/whole2 LEVELS=none
(bash $F whole2 emergency $S) &
(bash $F whole2 storms $S) &
(bash $F whole2 change $S) &
wait
echo "$(date -u '+%F %T') THE WHOLE ARRANGEMENT, second run: all three arms done" >> /tmp/claude-0/s/673045013810/scratchpad/whole2/eval.log
