# AI Approach Controller

An open benchmark for AI approach control at London Gatwick (EGKK): a simulated approach radar that replays real arrivals, in that hour's real winds, for a controller to work onto final while you watch. Every controller is scored the same way as the real controllers who handled the same aircraft.

**End goal:** an open benchmark for AI approach control at a real, busy airport, starting with Gatwick, with our AI controller as its first entrant. The controller safely and efficiently manages all the arrival traffic, you can watch it working on a radar screen, and the benchmark scores it against real controllers handling the same traffic.

The AI will start with speed control only, then grow stage by stage to full vectoring, holds, go-arounds, runway changes and storms. It will be a small neural network trained with reinforcement learning in the simulator, on a laptop, with no paid APIs.

## Status, November 2026

The world is built and running on real Gatwick traffic, and the AI is in stage 2: vectoring aircraft onto final.

- **Real traffic:** every Gatwick arrival that adsb.lol's volunteer receivers saw on 76 chosen days between December 2023 and November 2026, 26,258 in all. Any real hour can be replayed into the simulator, each aircraft starting exactly where it really was. 30 of the days are kept back for testing.
- **Real weather and real pilots:** every session flies in that hour's real winds at every height, from NOAA's GFS weather model, with simulated pilots who turn, descend and change speed at the rates real Gatwick arrivals do.
- **A fixed safety check** blocks any instruction that would break separation, a minimum altitude or the edge of Gatwick's radar manoeuvring area (RMA).
- **The real controllers are scored** on the same hours with the same code: 17.8 minutes per arrival from handover on the 120 test sessions, with 4 losses of separation.
- **Stage 1** (speed, then the turn onto base) ended level with a good rules controller: little room above a sound rule for those alone.
- **Stage 2's controller is a look-ahead:** before giving a small change (a heading, level or speed a step off the plan, a hold at a level, an early release from a stack) it flies the change ahead in copies of the simulator with freshly drawn pilots, and makes it only if the copies come out better. On the 120 test sessions (1,785 arrivals) it landed 1,777 with 10 losses of separation, 2 go-arounds and 23.8 minutes per arrival; the rules controller it adjusts had 251 losses, 63 go-arounds and 25.4 minutes, and the real controllers 4 losses, 14 go-arounds and 17.8 minutes. Training a network by reinforcement learning, and training one to copy the look-ahead, have not yet matched it ([diary](diary/2026-11-15-stage2-02-look-ahead/README.md)).
- **The gap that is left** is time: real controllers were about 6 minutes per arrival quicker, mostly by keeping aircraft out of the holding stacks. Arrivals handed over high are the ones held: real controllers bring them almost straight in, descending faster than the simulator's pilots did at those heights. The simulated pilots now descend at the real rate for each height, and the look-ahead can take an aircraft off a stack above the lowest or bring it straight in.
- **The 120 test sessions on the updated simulator** (18 November): the look-ahead took 22.1 minutes per arrival, landed 1,781 of 1,785, with 17 losses of separation (8 away from the stacks) and 2 go-arounds. Its competitor took 24.2 minutes, with 213 losses and 51 go-arounds; the real controllers 17.8 minutes, 4 losses and 14 go-arounds. The gap to the real controllers is down from 6.0 to 4.4 minutes per arrival, but the look-ahead's losses of separation at the stacks rose from 3 to 9. Tracing them found most came just after it moved an aircraft up or down a level in its stack, a move that skipped the safety veto its releases pass; that veto is now being tried on those moves too ([plan](docs/project-plan.md#the-test-on-the-updated-simulator-18-november)).
- **Shadow mode on live traffic** (18 November): the AI flew the real Gatwick arrivals of an hour, 18:22 to 19:22 UTC, in real time from adsb.lol's live feed, while the real controllers flew the real ones. It picked out all 14 arrivals from the 145 aircraft entering the handover region, with nothing missed and nothing extra. It landed all 14 with no losses of separation, taking 20.5 minutes per arrival against the real controllers' 15.0. Most of the gap was holding: it held 8 of the 14 aircraft, and the real controllers held none ([plan](docs/project-plan.md#shadow-mode-on-the-live-feed-18-november), [run](runs/shadow/2026-11-18T1822/)).
- **Three planner fixes from the live hour** (18 and 19 November): telling a high aircraft to expedite its descent instead of holding it to lose height; bringing an aircraft handed over already lined up with the runway straight in; and landing aircraft in the order they leave the holding stacks (before, one that held could be put back ahead of one already turning onto final, the cause of most of the planner's go-arounds). On 96 practice sessions, with faster speeds when nothing waits ahead, the planner alone now takes 22.7 minutes per arrival against 26.0, with 153 losses of separation against 260 and 38 go-arounds against 99. They are being tried with the look-ahead before the next 120-session test ([plan](docs/project-plan.md#landing-in-release-order-and-straight-in-19-november)).
- **A second live hour, with the fixes** (19 November, 10:28 to 11:28 UTC): the AI took 16.3 minutes per arrival against the real controllers' 13.5, with no losses of separation or go-arounds either side: a gap of 2.8 minutes, against 5.5 on the first hour. Most of it followed from one high arrival from the south-east, held as too high where its real crew came down at about 1,650 ft/min; the aircraft behind it landed later too. One aircraft the AI was handed was a Gatwick departure levelling at 15,000 ft; the spotter now skips aircraft the feed has seen leaving Gatwick ([plan](docs/project-plan.md#the-second-live-hour-19-november), [run](runs/shadow/2026-11-19T1024/)).
- **A third live hour, on the easterly runway** (25 November, 17:09 to 18:09 UTC, runway 08R): the AI took 17.8 minutes per arrival against the real controllers' 15.3 on the 10 arrivals both flew, with no losses of separation or go-arounds either side: a gap of 2.5 minutes. Two-thirds of it came from two arrivals from the south-west, which the real controllers flew straight onto the final approach and the planner took round by way of its stack at WILLO. The spotter missed one arrival, a Ryanair 737 flying over from Stansted. Recorded from [adsb.fi](https://adsb.fi)'s feed, which needs no key, as adsb.lol's keyless allowance on this machine's shared address was used up ([plan](docs/project-plan.md#the-third-live-hour-25-november), [run](runs/shadow/2026-11-25T1708/)).
- **The 120 test sessions with the fixes** (20 November): the look-ahead took 20.5 minutes per arrival against 22.1 on 18 November, landed 1,783 of 1,785, with 8 losses of separation against 17. The real controllers took 17.8 minutes with 4 losses, so the gap is down to 2.7 minutes per arrival, and the difference in losses of separation and go-arounds is now within chance. The gap is about the same at every traffic level, quiet hours included, so what is left is how each aircraft is flown, not how busy hours are sequenced. Its go-arounds rose from 2 to 12, about as many as the real controllers' 14: 10 were aircraft kept at 180 kt on final to 7 NM whose pilots were slow to slow down. A fix that slows the final earlier, as real arrivals do, is being tried on practice hours ([plan](docs/project-plan.md#the-test-with-the-planner-fixes-20-november)).
- **The 120 test sessions with the planner changes of 21 and 22 November** (23 November): slower finals, a stack check for holders, releasing the next arrival earlier and planning landings half a mile closer. The look-ahead took 19.8 minutes per arrival against 20.5, quicker beyond chance, and landed all 1,785. Its go-arounds fell from 12 to 5 and its losses of separation rose from 8 to 11, both within chance. The gap to the real controllers is down to 2.0 minutes per arrival, and to 1.5 in the busiest hours. The planner alone, planning that close, is much less safe without the look-ahead on top. Traced: 6 of the 11 losses are a quicker descent from above onto a slower one below, which a more cautious safety check could catch; 4 of the 5 go-arounds are one planner fault, a turn started so early for a big turn that the aircraft joined final 2 NM out ([plan](docs/project-plan.md#the-test-with-the-planner-changes-of-21-and-22-november)).
- **Seen descent rates in the safety check, with the look-ahead** (24 November): on the 48 practice sessions, 4 losses of separation against 3 and otherwise the same, so not merged. Traced, one loss came from an aircraft released from a holding stack being checked as if it stayed at the stack; with that fixed as well, seen rates would have blocked it. That fix is now running on the same 48 sessions ([plan](docs/project-plan.md#seen-descent-rates-with-the-look-ahead-24-november)).
- **The safety check reviewing approach clearances** (24 November): stopped after 16 of the 48 practice sessions, with 3 losses of separation and a go-around where the run without it had 2 and none, so it could no longer win. Traced, the new loss came from an aircraft cleared for the approach 160 seconds before it caught the glide path, beyond the check's two minutes, so a clearance needs to be given nearer the capture or checked again before it ([plan](docs/project-plan.md#the-ils-clearance-reviewed-by-the-safety-check-24-november)).
- **Turning an aircraft back onto the localiser** (25 November): an aircraft that flies through the final approach line is now turned straight back onto it from the north side, as a real controller would, or brought round with its approach clearance cancelled, so it cannot catch the glide path by surprise on its way round. It is rare: 6 of 751 arrivals with the planner alone on the 48 practice sessions. With the look-ahead, the same 3 losses of separation and 19.3 minutes per arrival against 19.2. Merged, and shadow mode uses it ([plan](docs/project-plan.md#turning-an-aircraft-back-onto-the-localiser-25-november)).
- **Simulated crews whose descent rates drift, as real ones do** (25 November): measured from 5,965 real descents on 12 practice days, a crew's place among descent rates mostly fades within a minute or two (time constant about 50 seconds), where each simulated pilot kept its place for the whole flight. Simulated pilots can now drift the same way. With them, the look-ahead on the 48 practice sessions had 2 losses of separation against 3 and took 18.5 minutes per arrival against 19.3. Close landing gaps rose from 2 to 4, and from 36 to 60 with the planner alone, which is the next thing to look at. Showing the look-ahead's copies each crew's seen descent rate was tried as well, and was not adopted: 4 losses against 3. Drifting pilots are merged as an option, shadow mode uses them, and the 120 test sessions are being flown again with them ([plan](docs/project-plan.md#drifting-pilots-with-the-look-ahead-25-november)).
- **The planner expecting a quick or slow descent to fade** (25 November): with drifting crews, the planner flying alone had 83 losses of separation against 88, and 44 close landing gaps against 60. With the look-ahead on the 48 practice sessions it was 0.4 minutes per arrival quicker (18.1 against 18.5), level on losses of separation (2 each) and had 2 go-arounds against none, so it is not merged ([plan](docs/project-plan.md#the-planners-seen-descent-rate-fading-with-the-look-ahead-25-november)).
- **Planning an expedited descent on a quicker crew** (26 November): when the planner tells a high arrival to expedite, it now plans on a crew quicker than three in four, until it has seen how fast the crew really comes down. With the look-ahead on the 48 practice sessions: no losses of separation against 2, no go-arounds either way, 3 close landing gaps against 4, and 17.8 minutes per arrival against 18.5. The real controllers took 17.7 on the same hours (18.7 on runway 08R, where the AI took 20.2). Merged, and shadow mode uses it ([plan](docs/project-plan.md#planning-an-expedited-descent-on-a-quicker-crew-with-the-look-ahead-26-november)).
- **Simulated crews that start where their real crews were** (26 November): a crew handed over descending now starts at the descent rate its real crew had, then wanders as real crews' rates do. Checked on real tracks, the rate at handover tells about as much about the next few minutes in the simulator as in reality. In this closer world, on the 48 practice sessions, the planner alone did better and the AI worse: 7 losses of separation against 2 and 4 go-arounds against none (3 and 2 of them in one busy session), within or near chance, and 18.3 minutes per arrival against 18.5. Merged as the simulator option shadow mode and the next test use. A fix that lets the AI's copies start each crew from what a controller has seen of it is being tested ([plan](docs/project-plan.md#crews-that-start-where-their-real-crews-were-with-the-look-ahead-26-november)).
- **The AI's copies start each crew from what has been seen of it** (26 November): when the look-ahead tries its choices in quick copies of the next few minutes, each crew in the copies now starts at the descent rate it was last seen at, on radar or at handover, and drifts from there as real crews do, where before every crew was drawn afresh. On the 48 practice sessions in the closer world: 2 losses of separation against 7, 3 go-arounds against 4, the same close landing gaps (1) and the same minutes per arrival (18.3). The busy session that had 3 losses and 2 go-arounds had none and 1. Merged, and shadow mode uses it ([plan](docs/project-plan.md#copies-that-start-each-crew-from-what-has-been-seen-of-it-26-november)).
- **Keeping an aircraft brought round at or below its height** (26 November): a planner option so that an aircraft brought round after an overshoot no longer climbs back up through the traffic behind it. On the 48 practice sessions with the AI: the same 2 losses of separation, 4 go-arounds against 3, one close landing gap fewer and the same minutes per arrival. The extra go-around came in a session that went another way after a small change in the AI's copies. Not merged ([plan](docs/project-plan.md#keeping-an-aircraft-brought-round-at-or-below-its-height-26-november)).
- **Go-arounds from high on the final no longer come down into the aircraft ahead** (27 November): a fault in the simulator. An aircraft the tower sent round from above 3,000 ft flew the published missed approach down to 3,000 ft, towards the aircraft ahead, which a real crew would never do. Fixed and used from now on, including in shadow mode. On the 48 practice sessions it changed nothing for the planner alone and one session for the AI, which no longer foresaw that trouble in its copies: the same 2 losses of separation and 3 go-arounds, and 18.3 minutes per arrival. The 120 test sessions are now being flown with everything merged ([plan](docs/project-plan.md#go-arounds-from-above-3000-ft-no-longer-come-down-into-the-aircraft-ahead-27-november)).
- **The 120 test sessions with everything merged** (27 November): the AI took 18.0 minutes per arrival against the real controllers' 17.8, a gap of 0.3 that is within chance (it was 2.0 on 23 November). It landed all 1,785 arrivals, with 5 losses of separation against their 4, 4 go-arounds against their 14 and no close landing gaps. In the busiest hours it was half a minute per arrival quicker than them. On the easterly runway, 08R, it was still 2 minutes slower. The simulator changed as well (crews that start where their real crews were, go-arounds fixed), so not all of the gain is the AI's: the planner on its own was 0.8 minutes quicker than on 23 November too ([plan](docs/project-plan.md#the-test-with-everything-merged-since-23-november-27-november)).
- **A fourth live hour, with everything merged** (27 November, 14:12 to 15:12 UTC, runway 08R, recorded from [adsb.fi](https://adsb.fi)): 19 real arrivals, all spotted, all landed, with no losses of separation and no go-arounds, for the AI and for the real controllers. The AI took 17.9 minutes per arrival against their 14.9. Of the 58 extra minutes, 46 came from the 10 arrivals from the west, which the AI sends round by the WILLO stack (5 were held there briefly) while the real controllers brought them in directly. A direct path from the west for the 08R hours is the next thing to build ([plan](docs/project-plan.md#the-fourth-live-hour-27-november)).
- **Why the AI is slower on 08R** (27 November): on the practice hours the planner holds 56% of the arrivals landing on 08R, against the real controllers' 21%, mostly for long waits. On easterlies the radar manoeuvring area drawn in the sector file covers little to the west and south-west, so every arrival from the west goes round by the WILLO stack, while real controllers bring about half of them in directly, a third passing below 7,000 ft outside the drawn area. Six planner changes tried on the practice hours didn't close the gap; none is merged. Whether the AI may use more airspace there is an open question ([plan](docs/project-plan.md#why-the-ai-is-slower-on-08r-27-november)).
- **The safety check flying holding aircraft round their racetracks** (27 November): the check had kept a holding aircraft at its fix, though a hold reaches 8 NM from it (one loss of separation in the 120 test sessions). On the 48 practice sessions with the AI: the same 2 losses of separation and 3 go-arounds, one close landing gap fewer, 0.07 minutes per arrival slower. Not merged ([plan](docs/project-plan.md#the-safety-check-flying-holding-aircraft-round-their-racetracks-27-november)).
- **A final director for the planner** (28 November): four faults in how the planner timed and ordered the landings, found by tracing practice sessions aircraft by aircraft. A downwind once lengthened was never shortened again. Its estimate of each aircraft's landing time ignored slowing down, height and the first turn, and was about half a minute out. Aircraft left the holding stacks by a flat allowance whatever their path. And every aircraft already released landed ahead of every aircraft still waiting, however far away it was, which was most of the gap on runway 08R. With all four fixed, the AI on the 48 practice sessions had no losses of separation against 2, 1 go-around against 3, and took 17.35 minutes per arrival against 18.29 (08R: 18.75 against 20.44). The real controllers took 17.7 on the same hours (08R 18.7), though they also leave room for departures, which the simulator doesn't have. Merged, and shadow mode uses it; the 120 test sessions are next ([plan](docs/project-plan.md#a-final-director-for-the-planner-28-november)).
- **A fifth live hour, with the final director** (28 November, 16:05 to 17:05 UTC, recorded from [adsb.fi](https://adsb.fi)): 12 arrivals, all landed, no losses of separation, one go-around; the real controllers had none. Gatwick changed runway from 08R to 26L half-way through, which shadow mode can't yet follow, so only the first six arrivals are like for like: the AI took 15.4 minutes per arrival against 11.9. Four of those six came from the south-west, and the real controllers brought each straight in in under 10 minutes where the AI took about 14 by way of the WILLO stack. In a quiet hour there is no queue for the final director to shorten, so the route from the south-west, and whether the AI may use the airspace it crosses, matters again. The go-around was a planner fault: an arrival from the north-west was turned in from the wrong side of the final approach line and joined it at 247 kt ([plan](docs/project-plan.md#the-fifth-live-hour-28-november), [run](runs/shadow/2026-11-28T1605/)).
- **Not turning an aircraft in where it would have to reverse** (28 November): the fix for that fault. An aircraft on its way to its stack is turned towards its downwind only from where the turn onto its base leg will be no more than 120 degrees, and its landing estimate follows the way it will really fly. Real controllers nearly always bring arrivals from the north across to the south before turning them in too (83% of those from the north-west landing on 08R, 99% landing on 26L). Re-flown with it, the live hour's aircraft landed normally. On the 48 practice sessions the planner alone had the same losses of separation, 10 go-arounds against 14, and was 0.13 minutes per arrival slower. With the AI on the same sessions: no losses of separation either way, no go-arounds against 1, one close landing gap against none, and level on time. Merged on 29 November, after the 120 test sessions were flown with it ([plan](docs/project-plan.md#not-turning-an-aircraft-in-where-it-would-have-to-reverse-28-november)).
- **Direct routes, and what real crews do that the simulator's don't** (28 November): decided that the AI may fly the direct routes real controllers do, including outside the radar manoeuvring area as drawn. The AI doesn't choose them yet because in the simulator such aircraft arrive too high and too fast. Measured from about 16,000 real arrivals: real crews slow down on final as hard as they need to (the faster they arrive, the harder), and real descent rates follow the airspeed, so an aircraft slowed to 220 kt at 13,000 ft comes down at about three-quarters of the rate the simulator gives it. A measured simulator option for the descents is built, on a branch; the planner alone is a quarter of a minute per arrival slower in that more realistic world. Next: teach the planner, then the direct routes ([plan](docs/project-plan.md#how-real-crews-come-down-and-slow-down-when-brought-in-direct-28-november)).
- **The planner where crews behave as real ones do, and direct routes** (29 November): the two simulator options measured from real flights (descent rates that follow the airspeed, and crews that slow down on final as hard as they need to) are complete on a working branch, off unless asked for. The planner alone is about as good there as in today's simulator: on the 48 practice sessions 24 losses of separation against 20, 10 go-arounds against 7, the same minutes per arrival. It was not at first: a rule added for direct arrivals (keep the speed up until the height is lost) had been applied to every aircraft and nearly trebled the losses, until traced and put right. The planner can now bring arrivals in direct from outside the radar manoeuvring area, fitted into the landing order: the fifth live hour flown again is about a minute per arrival quicker with two of three sets of crews, and the aircraft that went around on the day lands in 11 minutes instead of 18. On the 48 practice sessions the direct routes gain a quarter of a minute on 08R and nothing overall; leaving arrivals at their own speed above FL100 gains 0.3 minutes. Arrivals from the south-west still take 13 to 15 minutes against the real controllers' 10, because the simulator's crews do not come down fast enough for the planner to keep them on the direct route. With the look-ahead on top in that world (30 November), the AI took 17.11 minutes per arrival on the 48 training sessions against 17.42 in today's, with no losses of separation in either; the same with the direct routes is being flown ([plan](docs/project-plan.md#the-planner-where-crews-come-down-and-slow-down-as-real-ones-do-and-its-direct-routes-29-november)).
- **The plan for training the network** (29 November): what flies today is a planner written by hand with a look-ahead on top; the aim is an agent that has been trained. The plan is in two steps: a network in place of the look-ahead, then a network that gives every instruction itself, learning first by copying today's controller on thousands of practice hours, then by flying and being corrected, then by practice, and judged on the same sessions by the same rule as everything else ([plan](docs/project-plan.md#the-training-stage-a-network-that-gives-the-instructions-plan-29-november)).
- **The 120 test sessions with the final director** (29 November): the AI took 17.32 minutes per arrival against the real controllers' 17.74, quicker than them overall for the first time (within chance; it was 0.3 slower on 27 November). It landed all 1,785 arrivals, with 1 loss of separation against their 4 (within chance), no go-arounds against their 14 (beyond chance) and no close landing gaps. In the busiest hours it was a minute and a half per arrival quicker than them; in the quietest still 2 minutes slower, and on the easterly runway 0.9 slower. Most of the gain is the planner's: alone it took 17.50 minutes with 62 losses of separation and 15 go-arounds, against 19.28, 164 and 65 two days before. The test was flown with the fix for the fifth live hour's go-around, which was merged after it ([plan](docs/project-plan.md#the-test-with-the-final-director-29-november)).
- **The first trained network** (29 November): a network that gives every instruction itself (headings, levels, speeds, holds, approach clearances), with no hand-written planner under it, has flown the 48 practice sessions. It learns each aircraft's standing instructions from recordings of the planner, and sees only what a controller sees plus the order and gaps worked out from it. It lands all 753 arrivals, with about 60 losses of separation and 43 go-arounds against the planner's 29 and 14, taking 17.6 minutes per arrival against 17.25: nearly as safe as the planner in quiet hours, still well short of it in busy ones, where it turns aircraft towards the same gap or in too close behind one another. Flown once on the 120 test sessions, to report: 1,780 of 1,785 landed, 172 losses of separation and 99 go-arounds against the planner's 62 and 15. The first copy had 248 losses and 242 go-arounds; cues for the landing order and the holding stacks, more hours of recordings, recordings of the planner recovering from small disturbances, speaking to one aircraft at a time (each instruction given knowing those just given) and not changing a standing instruction until surer of the new one each closed part of the gap. Letting the network fly and having the planner mark its flights, as planned, made it much worse: the planner can only answer from inside its own plan. More hours of recordings have stopped helping, and so far nothing tried while flying or learning has moved its losses of separation from about 60: it has no order of landing that it keeps to from one look to the next. A first round of practice against the scores (learning from the best of four of its own flights of each hour) brought it to 43 losses of separation and 34 go-arounds there, and over three sets of hours together cut both by about a quarter, beyond chance; a second round gave nothing, and the network after one round is the one kept. Shadow mode can now be flown by the network itself, and the five live hours so far, flown again by it from the arrivals each handed over, came out as the practice hours do: everything landed, in the planner's time, with three times the planner's losses of separation. Its first hour truly live (29 November, 17 arrivals on 26L): all landed, no go-arounds, one loss of separation, 16.8 minutes per arrival against the real controllers' 16.0. A second live hour the same evening, with the network trying each risky moment in copies of the simulator before it spoke (20 arrivals): all landed, no losses of separation, no go-arounds, 16.7 minutes against the real controllers' 16.4. A third, in the morning rush of 30 November (20 arrivals), trying in the same way: all landed, no losses of separation, no go-arounds, 17.0 minutes against the real controllers' 16.1, with one landing 3.6 NM behind an A350 where the wake minimum is 5. With the network trying its instructions in copies of the simulator before giving them (29 November: every 30 seconds its flight is flown on in a copy, and where that shows trouble small changes are tried), the 48 practice sessions came out at 2 losses of separation and 8 go-arounds, against 43 and 34 without and the planner alone's 29 and 14, in 17.24 minutes per arrival: the first trained controller here that is safer than its teacher. On the 120 test sessions, flown once that way: 1,763 of 1,785 landed, 21 losses of separation and 32 go-arounds in 17.54 minutes per arrival, against 172 and 99 for the network alone, 62 and 15 for the planner alone, and 1 and none for the planner with its look-ahead; it broke down in the single busiest hour (16 of 36 landed). So it is safer than its teacher on losses of separation, goes around too often, and is not yet the equal of the planner with its look-ahead. Learning from flights flown that way has not yet made the network better on its own. Next: the busiest hour traced, the go-arounds, and making what the trying finds count when it learns ([plan](docs/project-plan.md#the-first-trained-network-29-november)).

The [November 2026 status report](https://www.lecuirot.je/projects/approach-controller/) tells the story so far, and the [project diary](diary/README.md) has a replay, a video and the scores for every milestone.

## Documents

- [Project diary](diary/README.md): one entry per milestone, each with radar replays, videos, screenshots and scores
- [Status report, November 2026](https://www.lecuirot.je/projects/approach-controller/): where the project is, with pictures and a video (the text and pictures are also in [`docs/status-report-2026-11/`](docs/status-report-2026-11/))
- [Project plan](docs/project-plan.md): the vision, prior work, how it works, roadmap, risks and team
- [Stage 0 spec: Gatwick](docs/stage0-gatwick-spec.md): airspace, arrival routes, holds, spacing, speeds and the rules controller
- [Questions for a Gatwick controller](docs/questions-for-a-gatwick-controller.md): what the simulator still guesses at

## How it works

```mermaid
flowchart LR
    W["Simulated world (BlueSky)"] -- traffic picture --> AI["AI controller<br/>planner + vectoring"]
    AI -- proposed instructions --> SC["Safety check"]
    SC -- instructions --> W
    W -- live positions --> R["Radar screen"]
```

Real Gatwick arrivals are replayed from ADS-B data until each is within 40 NM of Gatwick and at or below FL150, wherever it is: heading for a hold, on a direct or on a heading from the previous controller. From there the AI controls each aircraft until it is established on the ILS for 26L or 08R. A fixed safety check blocks any unsafe instruction. Every controller, including the real Gatwick controllers scored from the same traffic, is measured the same way.

## Repo layout

| Folder | What goes there |
| --- | --- |
| `approach/sim/` | The simulated world: BlueSky aircraft, simulated pilots, the session runner |
| `approach/scenarios.py` | The traffic for each scenario |
| `approach/scoring.py`, `approach/wake.py` | The scores every controller is measured on, and wake turbulence spacing: the UK scheme, and RECAT-EU for days from March 2025 |
| `diary/` | The project diary: one folder per milestone |
| `approach/airports/` | Airports as data. `egkk/` is Gatwick |
| `approach/controllers/` | The controllers (the interface in `base.py`, the rules controller) and the safety check |
| `approach/ai/` | The learned controller, from stage 1 (empty so far) |
| `approach/data/` | Pipelines for real traffic (adsb.lol ADS-B), real winds (NOAA GFS), weather reports, real arrivals and the real-controller scores |
| `data/real/` | Every real Gatwick arrival on the chosen days, the other traffic near Gatwick, and the real controllers' scores, from adsb.lol (ODbL) |
| `approach/live/` | Shadow mode: a live ADS-B feed (adsb.lol or adsb.fi), picking out Gatwick arrivals as they come, and the AI flying them in real time |
| `approach/radar/` | The radar screen and session replays |
| `scripts/` | Helper scripts, such as fetching the sector file |
| `docs/` | Plan and specs |
| `tests/` | Tests |

## Getting started

Python 3.10 or later.

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

On a computer without a GPU, install the CPU build of PyTorch first; the default one downloads several gigabytes of GPU libraries:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

```bash
pip install -r requirements.txt
```

```bash
./scripts/fetch_sector_file.sh
```

```bash
pytest
```

The fetch script downloads the Gatwick and navaid data from VATSIM UK's sector file into `data/external/`.

### Run a scenario

```bash
python -m approach.run --list
```

```bash
python -m approach.run two_arrivals
```

This writes `outputs/two_arrivals.html`, a radar replay you open in any browser (no server needed), plus the session log as JSON. Scroll to zoom, drag to pan.

To fly any scenario in the real winds of a past hour (any hour since 2021, from NOAA's GFS weather model), give the UTC hour:

```bash
python -m approach.run two_arrivals --weather 2024-12-07T09
```

The first run for an hour downloads about 35 MB of wind data and keeps a small copy in `data/raw/gfs/`. The replay shows the wind at each height in its top right corner.

### Replay a real hour

```bash
python -m approach.data.real_sessions 2026-05-30T12
```

This scores the real controllers on that hour (UTC), then gives the same arrivals to our rules controller in the same winds. It writes two radar replays to `outputs/`: `real_2026-05-30T12.html`, what the real controllers did, and `rules_2026-05-30T12.html`, ours, with the real tracks in faint grey behind. Any hour of the 76 days in `data/real/egkk/days.csv` works with no ADS-B download, since their arrivals are in the repo.

### Shadow mode: the AI on live traffic

```bash
python -m approach.live.feed --out data/raw/live/egkk/today.jsonl --minutes 110
```

```bash
python -m approach.live.shadow run --feed data/raw/live/egkk/today.jsonl --minutes 60 --out runs/shadow/today
```

```bash
python -m approach.live.shadow compare --feed data/raw/live/egkk/today.jsonl --out runs/shadow/today
```

Run the first two side by side. The recorder polls [adsb.lol](https://www.adsb.lol)'s live feed around Gatwick every 5 seconds (`--every` to change it). adsb.lol now allows 500 requests a day per internet address without a key, fewer than a 110-minute recording at 5 seconds needs (1,320); a free key from adsb.lol, put in the environment variable `ADSBLOL_API_KEY`, raises that (1,000 a day by its request form: poll `--every 7`; 7,200 for those who feed it). `--source adsbfi` polls [adsb.fi](https://adsb.fi)'s open data feed instead, which serves the same fields without a key and allows one request a second, for personal, non-commercial use ([its terms](https://github.com/adsbfi/opendata)); the recording names its source, and the shadow run and `compare` credit it. The shadow run picks out each Gatwick arrival as it enters the handover region and hands it to the simulator where it really is, in the hour's forecast winds, for the look-ahead controller to fly in real time; arrivals are handed over for `--minutes`, then it carries on until they have landed. When the recorder has finished, `compare` finds the real arrivals in the recording, scores the real controllers on them with the same code, and writes `compare.json` (aircraft by aircraft) and `replay.html` (the AI's aircraft, with the real tracks in faint grey behind).

### Enter your own controller

A controller is a class with a `decide(t, views)` method that is called every few seconds with what it can see and returns instructions (`approach/controllers/base.py`). Give it a name in `make_controller` (`approach/sim/session_runner.py`) and pass that name with `--controller`. Everything it says goes through the same safety check, and its sessions are scored by the same code as everyone else's (`approach/scoring.py`). `approach/controllers/rules.py` is a worked example.

### Record a milestone for the diary

```bash
python -m approach.milestone stage1-01-speed-only --title "Speed-only spacing" --scenarios two_arrivals --summary "What was built."
```

This runs the scenarios and saves into `diary/<date>-<name>/`: the replays, an MP4 video of each (needs Node with Playwright, and ffmpeg), a screenshot, the session logs and a diary entry draft. It also adds the scores to `diary/scores.csv` and updates the diary index. From your own computer, `./scripts/publish_milestone.sh <diary folder>` then tags the milestone and creates a GitHub release with its videos.

## Data and licences

| Source | Used for | In this repo? |
| --- | --- | --- |
| [BlueSky](https://github.com/TUDelft-CNS-ATM/bluesky) and [BlueSky-Gym](https://pypi.org/project/bluesky-gym/) (MIT) | Simulator and starter training environments | Installed as dependencies |
| [VATSIM UK sector file](https://github.com/VATSIM-UK/UK-Sector-File) (GPL-3) | Fixes, vectoring areas, minimum altitudes, arrival routes, runways | No, fetched by script |
| VATSIM UK Gatwick vMATS, UK AIP | Procedures summarised in the stage 0 spec | No, link only |
| [adsb.lol](https://www.adsb.lol) open ADS-B data and live feed (ODbL 1.0) | Real arrivals, the real traffic replayed into the simulator, the real-controller baseline, and shadow mode on live traffic | Yes: the 76 days' arrivals, the other traffic near Gatwick, the scores derived from them, and the table shadow mode uses to pick out arrivals, in `data/real/` under ODbL. The full daily files, and recordings of the live feed, are kept locally |
| [adsb.fi](https://adsb.fi) open data live feed (personal, non-commercial use; [terms](https://github.com/adsbfi/opendata)) | Shadow mode on live traffic, when adsb.lol's keyless quota is used up | Only the scores derived from it, in `runs/shadow/`. Recordings of the live feed are kept locally |
| [NOAA GFS weather model](https://registry.opendata.aws/noaa-gfs-bdp-pds/) (public domain) | Real winds at every height, for any hour since 2021 | No, downloaded and cached locally (`data/raw/gfs/`) |
| [Iowa State University weather report archive](https://mesonet.agron.iastate.edu/request/download.phtml) | Gatwick's hourly pressure (QNH), to correct ADS-B altitudes | Only the hourly pressure, stored with each day's arrivals |
| [atc_app](https://github.com/SNaveenMathew/atc_app) and [FlightPathAnalysis](https://github.com/SNaveenMathew/FlightPathAnalysis) (Naveen Mathew) | The idea, and prior work this project builds on | No code copied until they carry a licence |

## Licence

The code is under the [MIT licence](LICENSE). The real traffic data in `data/real/` is derived from adsb.lol's open data and stays under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/): credit adsb.lol and keep anything built from it under the same licence. The VATSIM UK sector file (GPL-3) is not included; `scripts/fetch_sector_file.sh` downloads it.

## Team and getting involved

James Le Cuirot, with collaborators welcome. The biggest gap is controller knowledge: if you control Gatwick, on VATSIM or for real, [Questions for a Gatwick controller](docs/questions-for-a-gatwick-controller.md) lists what the simulator still guesses at. People working on reinforcement learning or aviation data are just as welcome. Open an issue to get in touch, and see the Team section of the [plan](docs/project-plan.md).
