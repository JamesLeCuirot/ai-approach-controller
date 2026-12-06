# The third teaching round: a stronger emergency lesson, and the way on from the network's own states (6 December 2026)

How the round is made, kept so that it can be made again. The recordings and the fitted networks are not in the repository; the scripts write to a scratch folder (`SC`), which is the only thing to change in them. [`../teaching_round_2`](../teaching_round_2/) has the second round's, and `subset.py` and `tally_alone.py` used here.

Why a third round. The second round's network had learnt each surprise and two things had gone wrong with it, both seen flying it alone on the eight busiest practice sessions (the plan has the figures).

- It gave an emergency priority, taking it off its way to the stack at once, and then brought it in on a way too short for its height or too close behind the aircraft ahead: the emergency itself went around.
- After a surprise in a busy hour, with its stacks full, it stopped taking aircraft off them. The teacher's own hours never show that place, so nothing in them shows the way out of it; and the network's own flights cannot be learnt from as they are, because the teacher's marks in them come from a plan that ran on as if it had been obeyed (five aircraft still holding all marked as released).

1. `record5.sh`: 260 emergency hours where priority has most to give: busy and hard hours, an emergency in every one (a second in half), drawn from the back of the queue (`teach --emergencies 1 --emergency-picks 0.6 1`): the teacher alone (100), the network kept aboard (100), hard hours with it aboard (60).
2. `fit3.sh <name> <passes> <start> <weight>`: from the second round's network, over three tenths of the second round's sets and most of the emergency hours, every answer for an aircraft that has declared counting five times (`fit --urgent-weight 5`).
3. `record6.sh`: takeover hours (`teach --pupil <network> --takeover 20 45`). A taught network flies each session alone to a minute drawn between 20 and 45; the teacher then takes the traffic as it stands (every aircraft handed over again where it is, once nobody is on the localiser) and flies the rest, and only the teacher's part is recorded. Busy hours with closures, landing rates and emergencies drawn in (70), hard hours (50), hours with storm cells (50).
4. `fit4.sh <name> <passes> <start> <weight>`: from the third fit's network, over the takeover hours whole, a quarter of the second round's sets and four tenths of the emergency hours.
5. `alone.sh` and `eval.sh`: as the second round's `alone2.sh` and `eval2.sh`, from this branch, with the three stack columns (`--stack-order`); `EXTRA="--weigh-emergency 1" bash eval.sh ...` flies with trying weighing the emergency's minutes.
