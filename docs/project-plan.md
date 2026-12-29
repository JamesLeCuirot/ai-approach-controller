# AI Approach Controller — Project Plan

Snapshot of the shared project plan, 6 November 2026 · James Le Cuirot

We build an open benchmark for AI approach control at Gatwick, and an AI controller that works arrival traffic onto final while we watch it on a radar screen. It starts with speed control only, then grows stage by stage to vectoring, wake spacing, holds, go-arounds, runway changes and storms.

**End goal:** an open benchmark for AI approach control at a real, busy airport, starting with Gatwick, with our AI controller as its first entrant. The controller safely and efficiently manages all the arrival traffic, you can watch it working on a radar screen, and the benchmark scores it against real controllers handling the same traffic. The aim is for it to match, and ideally beat, those controllers.

## What you'll watch

The finished demo is a radar scope showing an approach sector during a busy hour, with the AI working every arrival from the moment it is handed over to the runway. Each target has a data block (callsign, altitude, speed) and a trail. The AI's instructions scroll in a transcript, for example "DAL123, turn left heading 250, descend and maintain 4,000". Conflict alerts and storm cells are drawn on the scope, and so is the AI's plan: its landing sequence, the gap it is aiming for behind each aircraft and where it expects each one to go.

Everything on screen is either a problem the world creates or a decision the AI makes. Keeping the two apart is also how we build and test it: the world's behaviour is scripted, and the AI is the part being trained.

| The world throws at it | The AI decides |
| --- | --- |
| Arrivals in a steady stream, sometimes in bunches | The landing order and each aircraft's slot |
| An aircraft that ends up too high or too fast | Re-vectoring it for a longer path or another try |
| A go-around (the simulated pilot calls it when the approach is unstable) | Where to slot that aircraft back into the sequence |
| More traffic than the runway can take | When to open a published hold, then pulling aircraft from the stack in order |
| Heavy aircraft with a large wake | Bigger gaps behind them on final |
| A wind shift that favours the other runway | When to change runways, and how to re-sequence |
| A storm cell drifting across the approach | Vectoring around it, or delay vectors |

A later nice-to-have is a synthetic voice reading the instructions aloud, so the demo sounds like a real frequency.

## Prior work and what's new

Others have built pieces of an AI approach controller, but we found no work that combines vectoring, sequencing, holds, go-arounds, wake spacing, runway changes and weather in one controller at a real airport. The closest are a 2026 comparison of rule-based and reinforcement-learning control in terminal airspace, a 2025 Taiwanese thesis that automates approach control at Tokyo Haneda, NTU Singapore's arrival-sequencing research, and the UK's Project Bluebird, which targets en-route airspace.

### NTU Singapore (ATMRI)

The Air Traffic Management Research Institute, led by Sameer Alam, is the most active group on AI for terminal-area control. Its work has two strands: automating arrival sequencing, and learning from how human controllers decide.

| Work | What it does | What it leaves open |
| --- | --- | --- |
| [Jiang, Lim, Pham, Dhief, Alam et al., SESAR 2024](https://www.sesarju.eu/sites/default/files/documents/sid/2024/papers/SIDs_2024_paper_072%20final.pdf) | Reinforcement learning suggests direct-to routes to the initial approach fix, for conflict-free arrival sequencing in the Tianjin multi-airport terminal area. A training speed-up cut training time by 82% | One kind of instruction, advisory only. No vectoring to final, holds or go-arounds |
| Dhief, Feroskhan, Alam et al., CEC 2023 † | Optimises the landing sequence under RECAT-EU wake categories, then generates vectors so each flight absorbs its delay before the final approach fix. 50 arrivals sequenced in 16 seconds, 85% of delay absorbed | Optimisation, not learning. No live re-planning around go-arounds or weather |
| Lim, Alam, Dhief, Schultz, J. Air Transport Management 2022 † | Predicts holding and terminal-area delay with machine learning, then slows flights en route so less holding is needed | Works upstream of the approach controller, not on it |
| Guleria, Pham, Alam et al., 2021 and 2024 † | Learns which aircraft controllers move to resolve conflicts, from human-in-the-loop simulations (about 95% accuracy), then copies their strategies by behaviour cloning | Conflict resolution only, not approach sequencing |
| Pham, Alam, Duong, Complexity 2020 † | Extracts controller instructions (heading, speed, vertical changes) from surveillance data and predicts them | Prediction, not control |

### Others

| Work | What it does | What it leaves open |
| --- | --- | --- |
| [Han Lu, 2026](https://www.researchgate.net/publication/403995945_Assessment_of_Rule-Based_and_Reinforcement_Learning_Control_Methods_with_Evaluation_of_Reward_Parameters_in_Terminal_Space_Empirical_Comparison_Using_ADS-B_Data), "Assessment of Rule-Based and Reinforcement Learning Control Methods with Evaluation of Reward Parameters in Terminal Space: Empirical Comparison Using ADS-B Data" † | Compares rule-based and reinforcement-learning control in terminal airspace using ADS-B data, including how reward settings matter | Not yet read. Probably the closest single paper to stages 1–3 |
| [Chen, "Auto-ATC", master's thesis, National Taiwan University, 2025](https://tdr.lib.ntu.edu.tw/jspui/handle/123456789/98584) | Predicts each aircraft's trajectory with a diffusion-transformer trained on OpenSky data, then turns the predictions into instructions with rules. Tested in a modified OpenScope simulator on a Tokyo Haneda scenario, landing about 95% of aircraft | Copies past trajectories rather than learning from practice. One aircraft at a time, and no comparison with real controllers |
| Groh and Lehrmann, "ApproachNet: Physics-Grounded Safety Layers for Data-Driven Aircraft Approach Control", 14th OpenSky Symposium, 2026 † | Safety layers based on physics around a data-driven approach controller | Not yet read. Its safety-layer idea may suit our design |
| [Jager and Szabo, Applied Sciences, 2025](https://www.mdpi.com/2076-3417/15/12/6414), "Air Traffic Simulation Framework for Testing Automated Air Traffic Control Solutions" † | A simulation framework for testing automated air traffic control | Not yet read. Must be compared with our open environment |
| Fustagueras, Waltert, Olive and Jarry, "Inferred Tactical Command Sampling for Stochastic Vertical Profile Generation Using ADS-B Data", 14th OpenSky Symposium, 2026 † | Infers controllers' tactical commands from ADS-B to generate realistic vertical profiles | A route to learning from real controllers |
| [Project Bluebird](https://www.nats.aero/about-us/research/n/project-bluebird/): NATS, Alan Turing Institute, University of Exeter, 2021–2026 | AI agents for tactical control on BluebirdDT, a digital twin of UK airspace, with a shadow trial against human controllers planned for 2026. Its 2026 papers cover a [rules-based agent for en-route airspace](https://arxiv.org/abs/2601.04285) and [reinforcement-learning agents that bundle small actions into fewer clearances](https://arxiv.org/abs/2601.04287). In 2026 it released [BluebirdATC](https://github.com/project-bluebird/BluebirdATC) as open source (AGPL-3.0): the digital twin, a REST API, Gymnasium environments for single and multiple agents, and a radar display, with a probabilistic aircraft model and synthetic en-route sectors and scenarios, plus a [geometric safety filter](https://github.com/project-bluebird/geometric_safety) (MIT) | En-route, not approach: the public release has no runways, ILS, holds or arrival streams, and its sectors and scenarios are synthetic. The NATS data behind it is not public |
| [Zhu et al., Transportation Research Part E, 2026](https://research.polyu.edu.hk/en/publications/priority-driven-reinforcement-learning-for-multi-aircraft-traject/) (Hong Kong PolyU) | Reinforcement learning plans arrival trajectories around moving weather from radar data, on Hong Kong's approach procedures | Plans trajectories rather than giving controller instructions. No holds or runway changes |
| Holding studies: [Vella, Gauci, Dingli, J. Open Aviation Science, 2025](https://journals.open.tudelft.nl/joas/article/view/7890); Olive, Basora, Sun and Spinielli, 12th OpenSky Symposium, 2024 †; Dalmau, Very and Jarry, 11th OpenSky Symposium, 2023 † | Predict Heathrow holding times from OpenSky data (about 1.5 minutes average error), detect holding patterns with machine learning, and explain the causes and environmental cost of holding | Holding prediction on its own is well covered |
| Brittain and Wei, 2019 † | Multi-agent reinforcement learning resolves conflicts in a busy en-route sector in BlueSky | En-route, no landings |
| BlueSky-Gym (TU Delft) | Small training environments for merging, obstacles and descent | Building blocks, not an airport |
| BeyondATC and SayIntentions.AI † | Commercial AI air traffic control for flight-sim pilots | Talks to the person flying. Does not learn to manage traffic |

† Details from abstracts and listings found in search, not yet read in full.

### What this project adds

1. **The whole approach job in one controller**, learned stage by stage: vectoring, sequencing, holds, go-arounds, wake spacing, runway changes and weather. Each work above covers one or two of these. Auto-ATC comes closest, but works one aircraft at a time and turns its predictions into instructions with fixed rules.
2. **An open benchmark at a busy real airport.** The same real traffic, scoring and baselines for every controller, so results can be compared. Today each paper tests in its own simulator and scenarios, Bluebird's open release covers synthetic en-route sectors, and most papers release no code.
3. **AI against human controllers on identical scenarios, published openly**, using VATSIM controllers and possibly Gatwick's own.
4. **Moving a trained controller to a new airport,** which none of the works above attempt.

### What we can reuse

- **AI training:** Bluebird's bundling of small actions into fewer clearances, to cut instruction counts. NTU's behaviour cloning, to warm-start the AI from real controllers before practice.
- **From Project Bluebird:** ideas rather than code, since BluebirdATC's AGPL-3.0 licence would carry over to this MIT-licensed project. How its Gymnasium environments represent the airspace, actions and rewards (for stage 2's design, see Before stage 2 under Roadmap); how its probabilistic aircraft model predicts trajectories (for stage 2's learned model); and its geometric safety filter, which is MIT-licensed, for the safety check. Bluebird is also a natural contact (see Team).
- **Data and baselines:** the Malta holding-time method, already applied to London airspace with OpenSky data, for Gatwick's WILLO and TIMBA stacks. NTU's extraction of controller instructions from surveillance data, to recover how Gatwick controllers actually vectored.
- **A stronger baseline:** NTU's sequencing-and-vectoring optimiser is a tougher non-AI bar than our hand-written rules controller.

This comes from a targeted search on 5 November 2026 and OpenSky's list of publications using its data, not a systematic review. Reading the closest papers in full is the next step before claiming any of the above is a first.

## How it works

Three pieces run together: the simulated world, the AI controller and the radar screen, with a fixed safety check between the controller and the aircraft. The controller has two layers, matching how a real controller thinks: first the plan, then the instructions that deliver it.

```mermaid
flowchart LR
    W["Simulated world (BlueSky)<br/>Aircraft physics, turn rates, wind<br/>Scripted pilots: delays, go-arounds<br/>Arrival routes, holds, approaches<br/>Storm cells that move and grow"]
    subgraph AI["AI controller (the only part that learns)"]
        P["Planner<br/>Landing order and runway slots<br/>Opens holds, picks the runway"]
        V["Vectoring layer<br/>Headings, altitudes and speeds<br/>that deliver the planned slots"]
        P -- landing slots --> V
    end
    R["Radar screen<br/>Targets, data blocks and trails<br/>Instruction transcript and alerts"]
    S["Scorer (training only)<br/>Safety, landings, delay, workload"]
    W -- traffic picture --> P
    SC["Safety check<br/>blocks unsafe instructions"]
    V -- proposed instructions --> SC
    SC -- instructions --> W
    W -- live positions --> R
    W -- outcomes --> S
    S -- score to learn from --> AI
```

Both layers start as hand-written rules. The vectoring layer is replaced by a learned model first (stages 1–3) and the planner once holds arrive (stage 4), so there is a working controller to watch at every stage.

**One controller, and logs it can't touch.** A single AI controller works all the traffic, as one approach controller does today. A team of agents, one per aircraft, is a later comparison (see Roadmap). The session log is written only by the simulated world and the safety check, never by the controller, like a flight data recorder the crew can't switch off. Each log's checksum is saved with its scores, so a log changed afterwards would show.

**Two real jobs.** At Gatwick the work is split between two controllers. The Intermediate Director takes aircraft off the WILLO and TIMBA stacks and merges them into one stream, around Mayfield for westerlies and just north of WILLO for easterlies. Traffic is turned onto base and handed on descending to 4,000 ft at 210 kt or less. The Final Director puts the stream onto the ILS. Our planner and vectoring layers follow the same split, and our single AI does both jobs, which the benchmark says when it compares it with the real controllers. These details come from controller guides and are to be confirmed by a Gatwick controller.

## Why have an agent if code can do it?

It's a fair question, and it's the central question of the project. Stage 0's hand-written rules controller handled about 30 arrivals an hour of clean, made-up traffic, then broke at about 40 an hour (scenarios `busy_30_per_hour` and `busy_40_per_hour`). Hand-written rules work well for the situations you think of in advance. The trouble is that each new thing needs its own rules, and those rules start interfering with each other:

- The stress test broke for two reasons, no holds and running out of altitudes. Each fix is another rule.
- Then add wind, go-arounds that need slotting back in, a runway change mid-session, a storm across the downwind, a heavy that needs a bigger gap, and an aircraft that's slow to respond. Every combination needs handling, and in practice rule-based systems get brittle and full of special cases.
- Rules are also "good enough" rather than best: first come, first served, a fixed pattern and a fixed safety margin. A learned controller might find tighter spacing, a better landing order or fewer track miles. At Gatwick, even one or two extra landings an hour would matter a lot.
- An agent that learns from practice rather than by copying people isn't limited to what controllers already do. Game-playing AIs such as AlphaGo found moves no human played, and an approach controller might likewise find spacing or sequencing that controllers don't use. It is also tested on situations real days rarely show, such as rescuing a sequence that has gone wrong.

## How the AI learns

The AI learns by practising: it works thousands of simulated sessions, each one is scored, and over time it keeps doing what scores well. At first its instructions are close to random. A simulated hour of traffic runs in seconds, so millions of practice decisions are realistic on a laptop.

| Scored item | Effect on score | Why |
| --- | --- | --- |
| Loss of separation (under 3 NM and 1,000 ft, or under the wake minimum on final) | Large penalty | Safety comes before everything else |
| Entering a storm cell | Large penalty | Aircraft must be kept clear of weather |
| Unstable approach or go-around | Medium penalty | Teaches it to deliver aircraft at the right height and speed |
| Aircraft landed | Reward | The point of the job |
| Each minute an aircraft spends in the sector | Small cost | Stops it parking everyone in a hold forever |
| Each instruction issued | Small cost | Rewards fewer, cleaner instructions, as a good controller gives |
| Instruction blocked by the safety check | Medium penalty | Teaches it not to lean on the safety net |
| Spacing on target and aircraft on profile, every few seconds | Small reward along the way | The result of a decision can take minutes to show: a descent started late at 30 NM only goes wrong at 5 NM. Small rewards along the way make it easier to learn which decision was to blame |

The score is a number, and the AI will do whatever pushes it up, even something silly (reward hacking). Only punish separation losses and it leaves everyone in the hold: no conflicts, no landings. Only reward landings and it rushes aircraft in too close. So the terms pull against each other, the safety check stops the worst actions outright, and every run is checked as described under Training process. The costs for time and track miles stay small: at a busy airport, sending aircraft the long way round is how a good sequence is built, and the score mustn't punish it.

Design choices made up front, so later stages don't force a rewrite:

- **Relative inputs.** The AI sees each aircraft as a controller does: the gap to the one ahead and how fast it is closing, the gap it needs, track miles to touchdown, height and speed against the profile, and its margins above the minimum altitude and inside the RMA. Positions are measured from the runway in use, not as latitude and longitude. "A medium 4 NM behind a heavy and closing" then means the same thing wherever it happens, which helps the AI cope with traffic it hasn't seen and keeps a move to another airport possible. Which inputs work best is tested, not assumed: each stage compares the chosen set with a fuller one on the test days.
- **Any number of aircraft.** Each aircraft is described the same way and the model looks across the whole list, so it works the same with 2 aircraft or 30, and the order of the list doesn't matter. The alternative, a fixed view of the nearest few aircraft, is simpler but caps how many it can see.
- **Realistic timing.** In stage 1 the AI looks at the traffic every 10 seconds. "Do nothing" is always a valid choice and every instruction has a small cost, so it learns its own rhythm: quiet when the picture is fine, busy when it isn't, as a controller works. Shorter intervals are tried once training works. Aircraft turn at the standard 3° per second, and simulated pilots take a few seconds to respond.
- **Realistic instructions.** Speeds in 10 kt steps and headings in 5° steps, as controllers give them. Finer steps (2–3 kt, 2°) are a later experiment: aircraft can't hold speed that precisely, and unusual values such as heading 247 bring more readback errors, which the simulated pilots will make.
- **Same physics in training and on screen.** The world the AI practises in is the world we watch.
- **Model-free first, model-based later.** Stage 1 uses PPO (a standard reinforcement-learning method), with a small network of tens of thousands of parameters and no GPU. The long-term direction is model-based learning, which is closest to a controller's mental picture of where the traffic will be: a learned model predicts how each aircraft will move after an instruction, and the AI plans ahead with it. That model arrives in stage 2, then a fully model-based method such as DreamerV3 is compared with PPO. Project Bluebird's probabilistic, physics-informed aircraft model (trained on NATS flight records, open in BluebirdATC) is the closest published example of such a model, and its design is read before ours is built: what it predicts, how it represents uncertainty, and how it was checked against real tracks.
- **Scaled scores.** Raw scores are scaled down before training, the fix atc_app needed when its training became unstable.
- **Any airport.** Airports plug in as data (runways, arrivals, holds, approaches, minimum altitudes), so Gatwick is the first airport rather than the only one. Local facts are never learned: the safety check enforces them and the AI sees them as inputs, such as "800 ft above the minimum altitude".
- **A safety check outside the AI.** A fixed, rule-based check sits between the AI and the aircraft and blocks any instruction that would break separation, terrain or airspace limits. The AI trains with it in place, and every block is counted and reported, so it is clear how much the AI relied on it. It knows each runway's RMA (radar manoeuvring area): once inside it, an aircraft may not be vectored out, and outside it an aircraft may only be turned towards it, sent direct to a fix or held. It also applies the minimum altitude for where each aircraft is, and keeps vectored arrivals south of the extended centreline, away from the departure routes to the north. Real controllers do the same: in our data, over 99% of 26L arrivals and about 97% of 08R arrivals never went more than 1 NM north of it. When vectoring arrives in stage 2, the check's look-ahead is compared with Project Bluebird's [geometric safety filter](https://github.com/project-bluebird/geometric_safety), which uses reachability (every position an aircraft could reach under any allowed instruction) to rule out unsafe instructions. It is MIT-licensed, so its code can be used with credit if it does better.

## Training process

The AI learns mostly by trial and error in the simulator, with a head start from the rules controller. Real data supplies the traffic it practises on and the controllers it is compared with.

**What the AI sees and does.** Every 10 seconds in stage 1, and more often later, it gets the traffic picture in relative terms (see Relative inputs above), plus the runway in use, the wind and the airspace limits. Once pilots can make mistakes it also sees the last few moments, so it can notice an aircraft that isn't doing what it was told. It answers with instructions (heading, altitude, speed, hold, cleared for the approach) or with nothing. The scoring above tells it afterwards how well that went.

1. **Start small and build up.** Each roadmap stage adds one thing and starts from the previous stage's model, the way a trainee builds up (curriculum learning).
2. **Head start from the rules controller.** At the start of each stage the AI briefly copies the rules controller (behaviour cloning), so it doesn't begin from random instructions.
3. **Practice.** Many simulations run in parallel. In each one the AI makes its own decisions and is scored, and training nudges it towards what scored well (PPO). This is where it can overtake the rules controller.
4. **Check.** Test it on days it never practised on, and watch replays as well as scores.

**Never the same session twice.** An agent that practises the same traffic learns that traffic, not the job. So training takes a different real hour each time, from the training days, with that hour's or another hour's real winds, varied pilots and a varied start time. The test days are never used for practice. There is plenty of real data: adsb.lol has every day since late December 2023, so more days can be added whenever training needs them.

**Two test sets.** One day in four of each kind (storms, strong wind, easterlies, fog, busy summer, ordinary) is kept back for testing only (14 of the first 60 days; 16 of the 76 now). Both storm days fell into training, so a storm day still needs adding to the test set. And because new days keep arriving, the most recent weeks make a second test set (14 days so far) that rolls forward and that no version of the agent has ever seen, which is closest to real use. Before it is used, it is checked for a spread of weather and both runway directions, since recent weeks can all look alike.

**Tuning the score, and catching tricks.** The score is a small function with a weight for each term. Each round goes the same way: train, test on the held-back days, look at each measure on its own and at the replays, close any loophole that has appeared, and train again. Separate measures stop a good total from hiding one that got worse: landings per hour, time in the hold and separation losses are always tracked on their own. A brilliant score whose traffic flow looks nothing like real Gatwick's is treated as suspicious. Every training run is recorded with its weights, seed, code version and results, alongside the diary's scores.

Where real data fits:

- **Traffic:** real Gatwick arrival streams for practice and testing: their times, types, mixes and bunching. Each arrival is handed to our controller the first time it is within 40 NM and at or below FL150. That handover point is our assumption: in reality it depends on what the previous sector has arranged, so it is one of the questions for a Gatwick controller. Guides describe it this way: London Terminal Control offers each arrival at the stack, at the level above the highest aircraft holding (or minimum stack level plus 1,000 ft if nobody is holding), and tells it to hold; approach cancels the hold when it takes the aircraft off. In heavy holding, Terminal Control keeps the upper levels and passes aircraft down as they descend.
- **Comparison:** the same days, as handled by real controllers.
- **Optional teacher:** controller instructions inferred from ADS-B (turns, level-offs, speed changes), as NTU Singapore has done, as an extra head start. It is not the main teacher. ADS-B shows what aircraft did, not what controllers said, so instructions have to be guessed. Copying people caps the agent at their level and brings their habits with it. And real days are mostly tidy, so they rarely show a messy sequence being rescued.

Copying alone can only match the controllers it watched, and never learns what happens after a bad decision. Trial and error alone starts slow and random, and may find odd strategies. Practice in the simulator does the main teaching, with the real controllers as the yardstick.

## Simulated pilots

The agent will exploit any flaw in the simulator, such as pilots who respond instantly or descend better than real aircraft. So the simulated pilots are built to be as imperfect as real ones:

- **How they fly, from real arrivals** (from stage 2): pilots respond after 3 to 6 seconds, and each has its own bank angle, descent rate and rates of slowing down and speeding up, drawn from what real Gatwick arrivals do, with less bank in small turns as real autopilots fly them ([diary entry of 11 November](../diary/2026-11-11-stage2-01-how-aircraft-respond/README.md)). Until then this line said speed drift and real descent rates were already in. They weren't: every stage 1 result used BlueSky's own values, the same for every aircraft (25° of bank, 1,500 ft/min, and speed changes of 2 to 3 kt a second, four to five times faster than real aircraft). Holding an assigned speed only within ±10 kt isn't in yet: it can't be measured from ADS-B, which doesn't show the speed a pilot was given.
- **Occasional mistakes, at realistic rates:** turning the wrong way, a level bust (cleared to 3,000 ft but descending to 2,000 ft), and readback errors, more often on unusual values. The rates come from published studies, not guesses.
- **Readbacks.** Pilots read each instruction back, sometimes wrongly, and the controller hears the readback. Our simulator doesn't have readbacks yet, so this is new work. The agent needs to hear them as an input too.

Controllers catch these by watching that each aircraft does what it was told (conformance monitoring), and the agent has to learn the same. A new measure, how long it takes to spot and correct a deviation, counts it. Every controller, human or AI, gets the same mistakes in the same session, because they come from the session's seed. Mistakes start in stage 2, once the agent gives headings and levels.

## Controller tools

Real controllers work with support tools, and the benchmark gives the same tools to a human and to the AI, since removing them would handicap the human and make the comparison meaningless:

The tools work on two horizons: a last-minute safety net about two minutes ahead, and medium-term planning tools ten minutes ahead.

| Tool | Horizon | What it does |
| --- | --- | --- |
| STCA (short-term conflict alert) | About 2 minutes | Flags a pair of tracks likely to conflict, laterally and vertically, with a flashing border round their labels. A separate alert fires if separation is actually lost. It also covers traffic the sector doesn't control, and brings a filtered-out track back onto the display |
| Sector conflict tool | 10 minutes, 10 NM | A chart of time against closest distance for every pair of the sector's flights, with a dotted line at the separation minimum. Pairs that would break it show red, the rest green. For a red pair the time shown is when separation is first lost, since that is when action is needed |
| Vertical assistance window | 10 minutes | For the selected flight, a side view of time against level: its own profile, and the flights that come within 10 NM of it (green) or within the separation minimum (red), including traffic the sector doesn't control |
| Traffic probe | While a clearance is being chosen | The two medium-term tools re-run for a clearance being considered, before it is given, so the controller sees what it would cause |
| Vector lines and halos | A few minutes | Where each aircraft will be, and a ring of the separation minimum around a chosen aircraft |

All of these reuse one prediction: "if this aircraft did X, who would it come close to?" Each tool is mostly a different display of it. The medium-term tools describe how it works: a flight's path follows its heading if it is on one and its route if not, and vertically it covers the band from its current level to its cleared level. Two flights conflict when their paths come within 10 NM in the next 10 minutes and their level bands overlap. We build that prediction on the safety check's existing look-ahead, which already handles a proposed heading, the wind and holds, and add cleared levels and routes. BlueSky has conflict detection built in, but it is switched off by default and projects every aircraft in a straight line at its current track and vertical speed (default 5 NM, 1,000 ft, 5-minute look-ahead, adjustable per aircraft). It doesn't know about cleared levels, turns, the ILS or holds, so an aircraft descending to level off 1,000 ft above another would set it off. It is used as a cross-check.

For the AI, the tools become inputs, such as the predicted closest approach to each other aircraft, and the probe lets it check a clearance before giving it. For people, they double as the controller explainability layer below. The benchmark can be run with and without the tools. STCA alerts per hour become a measure for our controllers, not a large penalty: STCA can alert even when separation is already assured, and a heavy penalty would teach the AI to be over-cautious. They aren't computed for the real controllers, because the real STCA settings aren't known; that is a question for a Gatwick controller. STCA comes first, in stage 2, when the AI starts vectoring, and the medium-term tools follow.

## Explainability

People need to see why the AI made each call, at three levels:

- **Developers.** Plot the AI's own running estimate of how well the session is going (the critic's value) along each replay, to see when it "thought" things were going wrong. Change one input, such as the wind, and see whether its decisions change, to find what it relies on.
- **Controllers.** Show intent, not maths: the planned landing sequence, the gap it is aiming for behind each aircraft, and where it expects each one to go. A controller can then spot a bad plan before anything happens and step in. The radar screen gets a mode where a person takes over one aircraft or the whole session from the AI. Model-based learning helps here, since there is a real prediction to show.
- **Regulators.** Logs the AI can't touch, exact replay of any session from its seed, and a safety check small and simple enough to verify on its own. Even if the network is hard to explain, the part guaranteeing safety isn't.

## Measuring success

The AI succeeds when it is never unsafe, lands traffic at least as efficiently as a hand-written rules controller, and matches or beats what real controllers achieve. Every measure is tracked across many sessions, never a single run.

| Measure | Target | Compared against |
| --- | --- | --- |
| Separation losses per 100 sessions | 0 | Hard requirement at every stage |
| Arrival pairs meeting the wake minimum on final | 100% | Hard requirement from stage 3 |
| Approaches stable at 1,000 ft | 95% or more | Rules controller |
| Average gap above the minimum at the runway | Smaller than the rules controller | Rules controller and real controllers |
| Landings per hour at a given demand | Equal to or above the rules controller | Rules controller and real controllers |
| Extra track miles and delay per arrival | Below the rules controller | Rules controller and real controllers |
| Instructions per arrival | Below the rules controller | Rules controller |
| STCA alerts per hour | Below the rules controller | Rules controller, from stage 2 |
| Time to spot and correct a pilot's deviation | Shorter than the rules controller | Rules controller, from stage 2 |

Five baselines put the numbers in context:

1. **Random controller.** A sanity floor: if the AI can't beat random instructions, something is broken.
2. **Rules controller.** Hand-written in stage 0. It assigns landing slots and vectors tactically to hit them. This is the bar the AI must clear.
3. **Imitation controller.** Copies how aircraft were actually flown in the ADS-B data, as Auto-ATC does. Shows whether learning from practice beats copying, and puts the work directly alongside the closest existing system.
4. **Real controllers, recorded.** Measured from real ADS-B arrivals at Gatwick: spacing achieved on final, track miles flown, time in holds. Because the AI works the same recorded arrivals from the boundary, each replayed day is a direct comparison: identical traffic, handled once by the AI and once by real controllers.
5. **Real controllers, live.** If Gatwick's approach controllers at NATS agree, they work the same scenarios on our radar screen and are scored exactly as the AI is. This is the strongest comparison, and the hardest to arrange. It comes late in the project, and is set up as controllers are assessed in training simulators:
   - **The same scenario and seed** for the human and the AI, with the same tools.
   - **Several controllers,** since people vary, each given a scenario they haven't seen before, which the AI then flies too. Repeating a scenario inflates a person's score.
   - **Varied conditions:** weather, emergencies, go-arounds and low visibility. These are where the most will be learned, since that is where the AI is likely weakest and people strongest.
   - **Fallbacks:** VATSIM UK's volunteer controllers if Gatwick's aren't available, or controllers at another airport such as Jersey if a Gatwick simulator isn't.

The targets are starting points, to be tuned once we see real numbers.

## Roadmap

Eight stages take the project from two aircraft to the full demo, then to a second airport. Each stage adds one new thing to watch and ends in a gate: a test from Measuring success that must pass before the next stage starts.

| Stage | What's new on screen | Gate to pass |
| --- | --- | --- |
| 0 · Foundations | Simulator, safety check, radar screen and rules controller; real controllers scored | The rules controller lands two arrivals safely, start to finish, on screen |
| 1 · Speed, then base turns | 1a: the AI adjusts only speeds. 1b: it also chooses when each aircraft turns base. Wind, pilot speed (±10 kt) and descent rates vary | The AI's spacing on final beats the rules controller's |
| 2 · Vectoring onto final | Downwind, base and intercept, using headings in 5° steps, altitudes and speeds. First a learned model of how each aircraft moves after an instruction, which the AI then plans with. STCA on the scope, and pilots who sometimes make mistakes | 95% of approaches stable at 1,000 ft, every intercept at 45° or less |
| 3 · Traffic and wake | A busy hour of arrivals in mixed sizes, with bigger gaps behind heavy aircraft (time-based on days from March 2025), and the other real traffic (Gatwick departures, Heathrow, overflights) replayed around them | No separation losses, with each other or with the other traffic, and every pair at its wake minimum, over 100 sessions |
| 4 · Holds, go-arounds and emergencies | Holds stack up at peak demand and empty in order; go-arounds are re-sequenced; an emergency or priority aircraft is moved to the front | Stacks built and emptied in order, every priority aircraft landed first, with no separation losses |
| 5 · Runway change and low visibility | A wind shift mid-session; the AI switches runways and re-sequences the traffic. Low visibility procedures, with their larger spacing | Runway change completed, and low-visibility spacing kept, with no separation losses |
| 6 · Storms: the end vision | Moving storm cells; aircraft vectored around them or given delay vectors | No aircraft enters a storm cell, with no separation losses |
| 7 · Second airport (still open) | The Gatwick-trained AI moved to another airport, with a new layout. Geneva, with its terrain, and Jersey, with less traffic, more turboprops and one runway, are both candidates | — |

**Before stage 2.** Stage 2 is where the AI starts giving headings and altitudes, so its design starts from what has been learned and from the nearest open work:

- **What stage 1 taught.** Time everything with the wind; count only the choices that have an effect; test on enough sessions to tell a real difference from chance; and check, before training, how much room the new controls leave above a good rule. And build the AI as an adjustment to the planner: each choice has "as planned" as its default, so copying the rule is exact, and the AI learns when to depart from the plan. Copying a rule step by step fails as soon as the AI meets a moment the rule never showed it (stage 1b's second run). A departure the AI can only take at one moment is too rarely tried to be learned (stage 1b's "not yet"), so each alternative needs enough chances to be tried. Stage 1 ended level with the rules on both speed and base turns ([diary entry of 11 November](../diary/2026-11-11-stage1-08-base-turn-ai/README.md)).
- **BluebirdATC's training environments.** How Project Bluebird's Gymnasium environments represent the airspace and each aircraft, which actions their agents can take, and how their rewards are built, all read before ours are designed. Its code is AGPL-3.0, which would carry over to this MIT-licensed project, so the ideas are used and the code isn't.
- **A learned model of how aircraft respond**, and **the safety check's look-ahead** compared with Bluebird's geometric safety filter (both under How the AI learns).

**Other traffic.** The real data already holds the aircraft we don't control: Gatwick's departures, Heathrow's traffic and overflights. They come in three steps. First, replay them along their real tracks as traffic we can't instruct, so the safety check and the scores see any conflict with them; they don't react to us, so this measures risk rather than modelling it. Second, mark the areas and levels they use (departure routes, Heathrow's airspace to the north) as no-go volumes in the safety check, once a Gatwick controller has said which matter. Guides give a start: Gatwick's departures fly their routes through the RMA and normally stay below 6,000 ft until they have left it, so arrivals stay at or above minimum stack level until clear of the departure routes, and on easterlies the Seaford departures are worked by approach and climbed to 6,000 ft. Third, with the runway model, simulate Gatwick's departures on their real departure routes and times, so they also take their real slots on the runway. The gaps real controllers leave for departures behave as times, not distances, both before and after March 2025: about 2.5 minutes for one departure and 3.5 for two, so in a headwind the distance closes up.

**Moving to another airport.** Only the skill should carry over, not local knowledge. Runway directions, stack levels, minimum altitudes and holds are loaded as data for each airport, and the safety check enforces them. The skill (spacing, energy, sequencing) carries over if the AI's inputs are relative, which is why they are relative from the start. Expect a short top-up of practice at the new airport, like a controller's local validation but much shorter. A true generalist would practise on many airspaces from the start, even made-up ones, so it can't memorise Gatwick. For now the project trains at Gatwick only.

**Scenarios for stages 4 to 6** (the user's direction, 6 December 2026). The surprises of those stages are put into sessions as the hard hours are: drawn by seed, harder and more often than real days have them, with sets kept aside for testing. Two are added to what the stages already name:

- **An emergency put into the traffic.** An arrival starts squawking 7700 at a drawn moment and has priority to the runway. The AI is scored on how soon that aircraft lands, on what it costs the others, and on safety as ever.
- **The landing rate changed during a session.** For a spell the runway takes fewer aircraft an hour: larger spacing on final, as in low visibility or a strong headwind, or the runway closed for some minutes. The AI has to hold and feed the traffic to the new rate, and pick the old rate up again afterwards.

Both are measured against real days where the data has them: days with a low landing rate, the real go-arounds (127 on the 46 training days), and any real emergency inbound. A lower landing rate means holding, and the stacks are where the trained network is weakest today (the hard hours), so the stack work comes first.

**Later comparisons and ideas,** once the single AI controller works:

- **A team of agents** against the single controller. The natural first team is two, an Intermediate and a Final Director, as Gatwick splits the job today; one agent per aircraft is a further step. This could change how AI air traffic control is done, but is much harder to train stably.
- **A fully model-based method** (such as DreamerV3) against PPO with a learned prediction model.
- **Finer instruction steps** (2–3 kt, 2°) against the standard 10 kt and 5°, with the extra readback errors counted.
- **The benchmark with and without controller tools,** for both the AI and people.

Stage 1 can start from BlueSky-Gym's MergeEnv and stage 6 from its StaticObstacleEnv, which shortens both. Stage 2's gate uses the European limit of joining final at an angle of 45° or less (EASA AMC2 ATS.TR.155). How long each stage takes depends on who joins the team, one of the open questions.

## The live page (design; built after stage 6)

Decided by the user on 6 December 2026: the live page is designed now, built once stage 6 is done, and runs ten minutes behind the real traffic. Until then the work is the controller.

**What it shows.** A radar screen and little else, as a controller's position has it:

- **The radar.** The aircraft the AI is controlling, each with its data block and trail, on the Gatwick map the replay already draws.
- **The weather.** The METAR, laid out with the runway in use as an ATIS is. The real ATIS if a source for its text is found (none was on 6 December).
- **The tactical list.** The aircraft the AI has, in its landing order.
- **The instruction feed.** Every instruction as the AI gives it.
- **An aircraft, when clicked.** The AI's copy and the real aircraft together, each with the track it has flown, and the instructions that aircraft has had.
- **Weather radar, as an overlay.** Rain over the map, to see how the real aircraft and the AI's fly relative to it. Vectoring round weather is stage 6.

**Ten minutes behind, and what the delay is for.** A real controller cannot foresee a go-around, and the AI does not have to either: it has to deal with one. The delay is there so that its world can be given the real day's surprises at the right moment. On the thirteen live hours flown by 5 December the AI's copy landed before the real aircraft for 45 of 211 aircraft, more than five minutes before for one, and never more than eight. Ten minutes behind, how each real approach ended is known before the AI's copy reaches the runway. The delay also gives the spotter ten more minutes of each aircraft's real track before it has to say whether it is a Gatwick arrival, shows a change of runway before the AI's world needs it, and has the real track ready to draw beside the AI's.

**What the AI's world takes from the real one.** Everything a controller does not decide is taken from the real day; everything a controller decides is the AI's own.

| Taken from the real day | The AI's own |
| --- | --- |
| The arrivals: which, when, where and how high | Headings, levels and speeds |
| The wind | Holds, and when aircraft leave them |
| The runway in use, and a change of it | The landing order |
| A runway closed, and the landing rate | The spacing on final, inside the rate |
| Weather cells | The way round them |
| An emergency (a 7700 squawk) | Who gives way, and how |
| A crew's go-around | Where that aircraft goes back into the sequence |

A real go-around is given to the AI's copy of that aircraft on its first approach, marked in the feed as the real crew's, and counted apart from the go-arounds the AI's own flying brings about. The feed does not say why a crew went around, and some go-arounds follow from the spacing of the real sequence, which the AI's copy did not have; they are fewer than one approach in a hundred (282 among the 37,086 arrivals of the 106 days), so the scores move little either way.

**What is there, and what is to build.**

| There already | To build |
| --- | --- |
| The recorder of the live feed, the spotter, and the runner that flies the hour in real time (thirteen live hours by 5 December, never more than about 25 seconds behind the clock) | A runner that goes on for days: through quiet nights, gaps in the feed and restarts |
| The replay's radar, with the AI's tracks and the real ones | The page fed while the hour is flown, with the list, the feed and the clicked aircraft |
| Every instruction, by aircraft, in the session's log | The ten-minute buffer, and the real day's surprises passed into the AI's world |
| The METAR read for the pressure setting | A change of runway followed (shadow mode cannot yet) |
| | Squawk codes kept by the recorder (it drops them today, so a 7700 would not be seen) |
| | Departures' use of the runway: the simulator has none, so the AI has more of the runway than the real controllers |
| | A machine that is always on to run it (a few cores), and the page on lecuirot.je reading from it: where it runs is not decided |
| | An allowance from adsb.lol for a feed all day (its keyless allowance covers about an hour a day at the rate used here) |

**Sources, as checked on 6 December 2026.** The METAR is published openly. No public feed of Gatwick's ATIS text was found. RainViewer's radar tiles are free for personal and educational use with a credit, and were restricted in January 2026: its terms are to be read again before anything is published. adsb.lol publishes no fixed limit and plans keys for those who feed it; its data is under the ODbL and is credited on the page. adsb.fi's feed is for personal, non-commercial use and is not relicensed, so it is not used for a public page.

**What the page says of itself.** That it is a simulation beside the real traffic, ten minutes behind it; that nothing on it is an instruction to a real aircraft; and where the positions come from. It sets the AI's flying beside the real controllers' without saying or implying that they got anything wrong.

**Order, when its time comes.** First the page with the controller as it then stands, behind by ten minutes. Then the runway changes, closures and landing rate taken from the real day. Then the weather overlay.

## How stage 0 was built

The first plan was to rebuild atc_app's training world on BlueSky, retrain its agent and rerun its benchmark, then add Gatwick. Stage 0 went straight to Gatwick instead, which got to a working benchmark sooner:

1. **A closed-loop world on BlueSky,** where instructions take effect at real turn and climb rates, with simulated pilots, holds and the ILS.
2. **Gatwick as data:** its airspace, holds, RMAs and minimum-altitude areas from VATSIM UK's sector file, and its procedures from VATSIM UK's guides and the UK AIP.
3. **The rules controller, the safety check and the radar replay.**
4. **The data side:** every arrival on 106 chosen days from adsb.lol (60 at first, 76 until 3 December 2026), real winds from NOAA's GFS, and the real controllers scored on every hour with the same code.

The [project diary](../diary/README.md) records each step. Retraining atc_app's agent in our world, and offering the world back to atc_app, remain open to its author if he is interested. Nothing depends on them.

## Gatwick stage 0 spec

The full spec is in [stage0-gatwick-spec.md](stage0-gatwick-spec.md). Stage 0 hands each real arrival to the AI the first time it is within 40 NM of Gatwick and at or below FL150, and ends when the aircraft is established on the ILS for 26L or 08R. It is built from VATSIM UK's Gatwick procedures and the UK AIP.

## Stage 1: speed, then base turns

Stage 1 puts the first learning agent in charge of one thing at a time: speed in 1a, then speed and when to turn base in 1b. The rules controller keeps the routing, altitudes, landing order and ILS clearances. The agent's job is to deliver each aircraft exactly the required gap behind the one ahead: 3 NM, or the wake minimum if larger. Departures aren't modelled yet, so there are no 6 or 8 NM gaps to leave for them. Speed first keeps the learning problem small and proves the training setup, but it isn't how controllers mainly space traffic: they mostly use vectors, which is why 1b follows quickly.

### A less tidy world

Stage 0's world had no variation, so timing was easy. Stage 1 adds the following, and the rules controller faces exactly the same conditions:

| Variation | Range | Why it matters |
| --- | --- | --- |
| Wind | Real winds at every height from NOAA's GFS weather model: the same hour as the real traffic for benchmark sessions, hours from past years for training | Changes ground speed, so timing that works in still air comes out wrong |
| Pilot speed | Assigned speed held only within ±10 kt | Gaps drift, so the controller has to keep correcting |
| Descent rate | From real Gatwick arrivals: typically 800–1,000 ft/min when descending, with the slowest tenth of flights near 550 and the fastest near 1,300, varying by type | A slow descender can reach the intercept too high and have to go around, so its descent must start earlier |
| Release times and aircraft types | Real arrival streams from the training days, a different hour each session, plus random made-up traffic for extra variety | The agent can't memorise one traffic pattern |

The wind needs no made-up range: it is whatever Gatwick actually had. Strong wind is rare (since mid-2023 Gatwick's reported surface wind reached 15 kt only 4% of the time), so training includes extra windy hours. Descent rates come from real arrivals too; start with the real spread, then widen it once the agent copes.

**What stage 1 actually ran with.** Only the wind and the real arrival streams. The pilot speed and descent rate rows were planned but never built (found at the start of stage 2): every aircraft descended at 1,500 ft/min and changed speed at 2 to 3 kt a second. Speed control therefore took effect much faster in stage 1 than it would in reality, for the AI and the rules alike. Stage 2 builds real descent rates, speed changes and bank angles in (see Simulated pilots).

### First: the rules controller in the new world

Before any learning, the stage 0 rules controller flies stage 0's scenarios in the new conditions, about 200 sessions each, and the results go in the diary. Stage 0's own results stand: every variation is a switch, off by default, so they still reproduce.

Then the rules controller gets the fixes any competent programmer would make, such as timing with the wind rather than still air and starting descents earlier with a margin, and is frozen. That frozen version is what the agent has to beat: beating a rules controller that ignores the wind would prove nothing. Recording both versions also adds to the case for an agent, since every fix is another rule.

### 1a: speed only

- **What the agent does:** every 10 seconds, for each aircraft, it chooses a speed as a controller says it ("speed 180"), from 160 to 250 kt in 10 kt values. Choosing the aircraft's current speed means leaving it alone, and every speed instruction has a small cost. Speeds stay within the published bands (up to 250 kt on the downwind, 160–180 kt on base and intercept, the pilot's own speeds inside 7 NM), and everything goes through the safety check. (The first runs offered "10 or 20 kt faster or slower, or leave it": the AI learned to leave every speed alone.)
- **What it sees, for each aircraft, in relative terms:**
  - planned track miles to touchdown, from the rules controller's path, updated whenever that path changes, and the time to go
  - its speed, and how fast it is closing on the aircraft ahead
  - the gap to the aircraft ahead, the gap it needs (3 NM, or the wake minimum if larger), and the gap to the aircraft behind
  - its wake category
  - its height and speed against the planned descent (its energy, like a controller's three-to-one check). The planned descent follows a controller's rule of thumb: continuous descent to be established on the ILS at 3,000 ft, normally no lower than 6,000 ft at 20 NM from touchdown. It is a rough guide to whether an aircraft is on the right path, not a target or a gate
  - its margins: height above the minimum altitude, and distance inside the RMA
  - its position measured from the runway in use, and the wind along its path

  No memory of past moments yet: pilots don't make mistakes until stage 2. The gaps are distances: time-based spacing only changes the gaps behind heavy and super aircraft (see Open questions), which come in stage 3.
- **Paths are fixed,** with every downwind south of the extended centreline, so speed is the only lever. The traffic is arranged so that speed alone can make the gaps, which is up to about 2 minutes of delay per aircraft.
- **Competitor:** a speed-only rules controller on the same paths.
- **Holding stacks work like real ones** (from run `stage1a-04`): the lowest aircraft leaves first, no aircraft is given a level until the one below it has left it, and an aircraft that would arrive at a taken level is climbed to its own. Before this, about a third of the speed-only controller's separation losses involved the stack, which no speed controller could prevent.
- **Runs so far** are in [the training runs log](../diary/training-runs.csv). The first full run (`stage1a-03`, a million decisions) ended no better than its head start and more random, because the reward for keeping its options open counted every aircraft place, including empty ones (diary entry [2026-11-09](../diary/2026-11-09-stage1-05-first-training/README.md)).

### 1b: speed plus when to turn base

Stage 1a showed why this comes next: with paths fixed, the AI matched a good speed rule but couldn't beat it, because most separation losses are decided by the gap each aircraft joins final with, which speed can't change ([diary entry of 10 November](../diary/2026-11-10-stage1-06-speed-alone/README.md)). In 1b the AI sets that gap.

- **Adds one decision per aircraft:** every 10 seconds, for each aircraft on the downwind, "turn base now" or "not yet". A later turn lengthens the path and an earlier one shortens it, which is how controllers set the gap and absorb larger delays. It can't turn so early that the final is shorter than 11 NM, and it must turn before the base would leave the RMA; if it hasn't by then, the turn is made for it. It keeps choosing speeds as in 1a. The rules controller still does the headings, descents and ILS clearance, and the planner still decides when aircraft leave the hold (one new control at a time; hold release is a candidate for a stage 1c).
- **Adds to what it sees,** for each aircraft on the downwind: how far behind the aircraft ahead it would land if it turned base now, and how much room is left before it must turn.
- **Allows real bunches of arrivals,** up to the busy-hour stress tests.
- **The world it works in, from the checks.** Everything is timed with the wind, which on its own cut the rules controller's separation losses by about 40% ([diary entry](../diary/2026-11-10-stage1-07-base-turn-checks/README.md)). The planner releases aircraft from the hold as soon as their slot can be made with the longest downwind and speed. The rules then sit at two ends of a trade-off: releasing carefully gives 113 losses and 1,695 landings on the test sessions, releasing eagerly and stretching downwinds gives 1,752 landings but 160 losses. The agent's job is to make eager release safe.
- **Competitor:** the rules controller with the same controls and the same eager release: speed first, then a longer downwind when speed can't absorb the delay, timed with the wind. The careful version is reported alongside as the safety reference. Stage 0's controller timed everything for still air, and the agent must beat a rules controller that has been given the obvious fixes.
- **Two checks before any training.** How much the base turn matters (the same test sessions with every aircraft turning at a fixed point, against base turns planned to the slot), and how good the competitor is (it must beat stage 1a's speed-only controller, or the comparison is too easy).
- **Time-boxed.** What carries into stage 2 is what the agent sees, the competitor, the head start and the testing; the base-turn decision itself is replaced by headings there. If one or two runs don't beat the competitor beyond chance, 1b is written up and the project moves on to stage 2.

### Training and testing

1. A head start: the agent first copies the rules controller (in 1a the speed-only one), with its speed changes counting more than the times it leaves a speed alone.
2. Practice with PPO, many simulations in parallel, never the same session twice. Only the aircraft whose speed the agent gives count, both in what it learns from and in its reward for keeping its options open, and a penalty for moving away from its head start fades over the run, so it changes only where practice shows clearly that it should.
3. Scoring:
   - a reward per landing
   - a penalty for how far each gap is from the target, much larger if too close
   - small rewards along the way for gaps on target and aircraft on profile
   - small costs per instruction and per minute in the sector
   - large penalties for separation losses, blocked instructions and go-arounds, including those caused by arriving too high
4. Testing on sessions the agent never practised on, from the 14 held-back days and the most recent weeks: 120 for each saved copy, with every total given as the agent minus the competitor and a 95% range, because separation losses swing so much from session to session that 40 sessions could not tell a real difference from chance; about 200 for the final word.
5. Every run recorded with its reward weights, seed, code version and results, so each change to the score can be traced to its effect.

**Gates.** 1a: across the test sessions, gaps closer to the target than the speed-only rules controller, with no separation losses, no wake infringements and no more speed instructions. No speed controller can pass it: most losses happen at the holding stacks and on final inside 7 NM, where speed can't reach. 1b, rewritten so that it asks only for what the agent's controls can reach, and judged on the 120 test sessions: as many landings as the competitor (no fewer beyond chance), with fewer separation losses away from the holding stacks and fewer gaps inside the minimum, both beyond chance, and no more go-arounds; the nearer its losses come to the careful rule's, the better. On the busy-hour stress tests, at least as many landings per hour. Losses at the stacks are reported apart.

**Diary.** "Watching it learn": the same scenario recorded at 0, 10,000, 100,000 and 1 million practice decisions, from near-random speed changes to clean, even gaps.

**Training time, measured.** With BlueSky stepping every 0.5 s (which gives the same results as its default 0.05 s on the tests and the Storm Darragh hour), the training world makes about 25 decisions a second on one core and 57 on four, while downloads shared the processor. A million decisions is about 5 hours of simulation on a 4-core computer, a little more with the learning. Data: a million decisions at one every 10 seconds is about 2,800 hours of traffic, nearly three times the 1,050 hours on the 46 training days. Each hour is varied every time it is used (winds, pilots, start time), and more days can be downloaded from adsb.lol if the agent starts to learn the traffic rather than the job.

**How stage 1 ended.** Level with the rules on both speed and base turns, the gates not passed ([1a](../diary/2026-11-10-stage1-06-speed-alone/README.md), [the checks](../diary/2026-11-10-stage1-07-base-turn-checks/README.md), [1b](../diary/2026-11-11-stage1-08-base-turn-ai/README.md)). What carries forward is listed under Before stage 2.

## Stage 2: vectoring onto final

Stage 2 hands the AI the controller's real job: the headings, levels and speeds that take each aircraft from the hold or the handover onto final. It is where the room to improve is largest. On the busy hour of 30 May 2026 the real controllers had no separation losses and 17.5 minutes per arrival; the rules controllers timed with the wind had 3 to 5, and 18.4 to 18.8 minutes. Stage 1 found little room above a good rule for speed or the base turn alone. The real controllers show there is room for vectoring.

### What the AI does

- **The planner proposes, the AI adjusts.** The rules controller (timed with the wind, its holding stacks working like real ones) still plans the sequence, releases aircraft from the hold and proposes a heading, level and speed for every aircraft. Every 10 seconds, for each aircraft in the sequence, the AI chooses:
  - heading: as planned, or 5° or 10° left or right of the planned heading
  - level: as planned, or 1,000 ft above or below it
  - speed: as planned, or 10 or 20 kt slower or faster, inside the published limits

  "As planned" is always choice 0, so copying the planner is exact, and every alternative can be taken at every step. In stage 1b, "not yet" could only be taken in the 10 seconds before a planned turn and was almost never tried.
- **One instruction, not many.** A choice is said to the pilot only when the clearance it gives differs from the one the aircraft already has, and choices that agree over several steps make one instruction, the way Project Bluebird adds up small turns into one clearance (in their tests this halved the commands, with no loss in safety). Each instruction has a small cost, and the AI sees how long it is since each aircraft's last one.
- **The safety check stays.** Every instruction still goes through it. Its look-ahead is compared with Project Bluebird's geometric safety filter (MIT licence), which tests a heading or level against each other aircraft, and every case where the two disagree is recorded.

### What it sees

Stage 1b's picture of each aircraft, plus what vectoring needs: its heading and track against the planned path, how far off that path it is, the distance and angle to the intercept, its height against the descent profile, and the time since its last instruction. Its neighbours stay in the transformer, which already looks across every aircraft at once, with the gap, bearing and closing speed to each.

### First: a model of how aircraft respond

Before the AI vectors, a learned model predicts where each aircraft will be over the next 2 minutes after a heading, level or speed instruction, trained on the simulator and checked against real Gatwick tracks. Like Project Bluebird's aircraft model, it gives a spread of whole futures for a flight, not one guess, and it is scored against a constant-velocity guess on held-back days. It serves the safety check's look-ahead and the AI's inputs first, and model-based planning later (How the AI learns).

**Built (11 November, [diary entry](../diary/2026-11-11-stage2-01-how-aircraft-respond/README.md)).** First the measurements it needed: how the 16,000 arrivals on the training days turn, descend and change speed. They showed the simulator's pilots were far too good (see Simulated pilots), so the simulator now has pilots who fly like real arrivals (`World(pilots="measured")`). The model (`approach.response`) flies each draw with its own pilot from the same measurements. Two minutes after an instruction:

- **In the simulator** (320 random instructions), its best guess is typically 0.06 NM out after a turn and 0.05 NM after a speed change, against 0.28 and 0.52 NM for the safety check's old look-ahead and 2.6 and 0.5 NM for constant velocity. The truth is inside the middle 80% of its draws 79% of the time.
- **On real tracks from the test days** (2,306 turns, descents and speed changes, taken from where each change starts, with the heading, level and speed the aircraft ended with), it is 0.69 NM out against 1.01 for the old look-ahead and 5.6 for constant velocity, and heights are 330 ft out against 1,176. Heights are well calibrated; sideways the draws are too narrow for real aircraft (the truth is inside their middle 80% only 45% of the time even with a forecast-wind error), which matters for the live feed, not the simulator.
- **As the safety check's look-ahead,** on 500 close encounters with real winds and measured pilots, 101 of which lost separation: the old look-ahead missed 11 and raised 4 false alarms; the model missed 3 and raised 3. Bluebird's filter certified 364 pairs safe, and none of them lost separation, so it can clear most pairs cheaply before the model looks at the rest. The safety check can use the model (`lookahead="model"`); it makes a session about a third slower.

**What realistic pilots do to the rules controllers.** On the busy hour of 30 May 2026 the eager rule still lands all 28, but with 7 separation losses instead of 5, 6 go-arounds instead of 3 and 22.3 minutes per arrival instead of 18.8 (the real controllers took 17.5). On a first run over the 120 test sessions (before the bank angle was refined), the fixed-turn rule's go-arounds went from 51 to 316 and its losses from 113 to 285. Its descents were planned for 1,500 ft/min, so aircraft reach the localiser too high to capture the glide path, and the holding stacks empty slowly because aircraft take longer to vacate each level. The competitor needs the fixes any competent programmer would now make before stage 2's checks mean anything.

### Competitor, checks and gate

- **Competitor:** the rules controller doing all the vectoring, timed with the wind, planning its descents for real descent rates, with speed first and then a longer downwind and aircraft released from the hold as soon as their slot can be made (on the 120 test sessions with measured pilots it landed 1,717 with 81 losses of separation away from the stacks, against 1,613 and 82 with the base turn planned to the slot), flown through the same path as the AI with "as planned" everywhere (`rules_vector`). "As planned" is then the competitor exactly. Sent the usual way the rules controller repeats clearances the aircraft already has, which the safety check blocks.
- **Checks before training:** that "as planned" flies exactly like the competitor; and the real controllers on the same 120 test sessions as a target, scored with the same code.
- **Gate:** the roadmap's (95% of approaches stable at 1,000 ft, every intercept at 45° or less), plus, beyond chance on the 120 test sessions, fewer separation losses away from the holding stacks than the competitor, with as many landings and no more go-arounds.
- **Time box:** two training runs. Pilots who sometimes make mistakes, and STCA on the scope, come once the first runs work.

### Steps

1. The model of how aircraft respond, and the comparison with Bluebird's safety filter. **Done**, with pilots who fly like real arrivals.
2. The competitor for realistic pilots. **Done, except the stacks.** The rules controller now plans height as well as time (`descent="plan"`): an aircraft leaves the hold only if a path inside the RMA is long enough to reach its join point a little below the glide path, its downwind runs long enough for the height still to lose, and its descent comes as soon as the distance left needs it. Measured pilots now also slow to their approach speed from 5 NM at the rates real ones do (most of the remaining go-arounds were small aircraft still too fast at 1,000 ft). The holding stacks are left as they are: at real descent rates they hold aircraft longer and lose more separations, but the gate counts losses away from the stacks, which the AI doesn't control, and three attempts to rework them made things worse. Running stacks well at real descent rates moves to stage 4, which is about holds.
3. The vectoring choices, inputs and instruction counting in the training world, with measured pilots and the new look-ahead. **Built** (`approach.ai.vector`): see What the AI does and What it sees.
4. The checks: "as planned" against the competitor; the real controllers as the target.
5. Head start (copying "as planned", with a little of each choice's weight left on the others so practice tries them) and two training runs, tested on 120 sessions.
6. Replays of the AI vectoring the busy hours with the real tracks underneath, the diary, and the stage 2 post.

The live demo can be built alongside, with the rules controller first: adsb.lol's live feed, aircraft handed to the simulator as they cross 40 NM, the radar in a browser, the real tracks continuing in grey. The AI takes over once stage 2 works.

### Where the minutes go (15 November)

The look-ahead controller (forked copies of the simulator, each small change tried before it is made) is far safer than the competitor, but no quicker, and the real controllers are much quicker than both.

**Three simulator bugs, fixed first.** Chasing one practice hour in which 8 of 22 aircraft never landed found:

- a pilot stuck on its outbound turn in a hold: it turned in calm air, descended into a 37 kt wind, and BlueSky's autopilot crabbed to keep the track, so the heading never came within the 5 degrees the pilot waited for. It flew 85 NM out, blocking the queue behind it for 25 minutes. A turn in a hold now ends on the heading or the track.
- two airframes broadcasting one callsign in the same hour (5 times in 76 days): the second took over the first, which flew off 139 NM. Each now has its own name.
- no wind above about 13,400 ft, the weather model's top level, where arrivals are handed over: they flew in calm air, then met the full wind lower down. The top level's wind now holds above it, as the planner and the safety check already assumed.

The first two are rare (about 1 holding aircraft in 3,000); the third touched every arrival. Minutes per arrival also counted only aircraft that landed before the session ended; a second figure now counts every aircraft to its landing or the end. Results before 15 November used the old simulator.

**On the fixed simulator** (12 practice hours, every aircraft counted):

| | Minutes per arrival | Landed (of 182) | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Competitor (the planner alone) | 25.9 | 176 | 30 | 8 | 8 |
| Look-ahead | 25.7 | 182 | 2 | 1 | 1 |
| Look-ahead releasing early from the stacks | 25.5 | 180 | 1 | 1 | 0 |

Releasing early saved 3 minutes per arrival on the old simulator, but with 9 go-arounds in the same hours: aircraft released too high to get down in time. With the planner's height check on every early release, and a veto on any release whose copies show new trouble over the next 15 minutes, it makes 25 releases and turns down 164, and the saving is gone.

**Against the real controllers** on the 120 test sessions (old simulator): 17.8 minutes per arrival, the competitor 24.7. The gap is there even in the quietest hours (13.5 against 18.8 with 1 to 6 arrivals) and grows with traffic (19.7 against 28.0 with 19 or more).

- **Quiet traffic.** The same aircraft, holding in neither world (388 of them): the simulated one takes 1.9 minutes longer. It flies 3 NM less to reach final but 30 kt slower, and establishes 2.2 NM further out (13.1 NM against 11.0), with its final flown slower; the longer final is mostly the planner stretching it to lose height. Real arrivals that never hold fly 59.8 NM in 16.0 minutes.
- **Holding.** 72% of the competitor's arrivals hold, 13% of the real ones. Only 3% of its holding happens with nothing on the downwind, base or final: it holds because it believes the approach is full.
- **Busy spells.** Time between landings: the competitor's median 3.03 minutes and mean 3.76, the real controllers' 2.52 and 2.81, with a long tail (a quarter of its gaps over 4.8 minutes, against 3.2). The gap was already planned when the follower left its stack (3.43 minutes on average; it then lands 0.2 minutes later than planned). In the long gaps the follower left its stack 7.8 minutes before the leader landed, against 10.8 in the short ones.
- **Why followers leave late.** In idle-runway spells with aircraft holding, the next to land was held back by being too high to get down in time in 36% of the minutes, by an aircraft ahead of it in the queue still holding in 30%, and by not yet being inside the RMA in 19%. Each release also waits for the stack to step down: the next aircraft may descend into a level only once the one below is 950 ft clear of it, then descend 1,000 ft itself.

**What was tried on the competitor** (120 training sessions, every aircraft counted, 26.19 minutes per arrival as it is): judging "can it get down in time" by time at the planned speeds in the wind instead of by miles at the ground speed of the moment (which in a hold swings with the wind from leg to leg), 25.85, better in 71 sessions and worse in 29, safety the same; keeping 250 kt on the way to the stack when there is no wait, 26.38 (aircraft that arrive sooner hold longer). The two release orders tried on 14 November were no better either (in `RulesController`'s documentation).

**What this means.** The AI adjusts the competitor's vectors, and adjusting them can't recover minutes that are lost before an aircraft leaves its stack. The time is in how the stacks are run and when aircraft leave them, which the roadmap left to stage 4 after three hand-written reworks made things worse. The next step is to bring that forward: let the look-ahead decide releases from the stacks with the time-based height check, including from above the lowest level when an aircraft can be taken off laterally clear of the one below, as real controllers do, and adopt the competitor improvements that hold up into a new competitor before the 120-session tests are re-run on the fixed simulator.

### The test on the fixed simulator, and why high arrivals hold (16 November)

**The 120 test sessions** (1,785 arrivals), every aircraft counted:

| | Minutes per arrival | Landed | Losses of separation (away from the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Look-ahead (early releases, time-based height check) | 23.8 | 1,777 | 10 (7) | 2 | 2 | 1 |
| Its competitor (the planner with the same check) | 25.4 | 1,711 | 251 (101) | 63 | 60 | 9 |
| The planner as it was | 25.9 | 1,713 | 258 (104) | 65 | 64 | 9 |
| Real controllers | 17.8 | 1,776 | 4 (4) | 14 | 0 | 0 |

Against its competitor every difference is beyond chance (95% intervals from resampling the sessions): 1.6 minutes per arrival quicker (0.7 to 2.6), 66 more landed, 241 fewer losses of separation, 61 fewer go-arounds, 58 fewer gaps inside the minimum, 8 fewer wake infringements. It released 323 aircraft early and turned down 1,318 early releases its copies showed trouble from. Against the real controllers it has fewer go-arounds (2 against 14, beyond chance) and a similar number of losses of separation (10 against 4, within chance), but takes 6.0 minutes per arrival longer (4.8 to 7.2), slower in 108 of the 120 sessions.

**The gap is there at every level of traffic.** On these sessions: 18.6 minutes against the real controllers' 13.5 with 1 to 6 arrivals in the hour, 25.7 against 19.5 with 19 or more (the competitor 18.7 and 28.5: the look-ahead's gains are in the busy hours). On 120 training sessions, aircraft the planner did not hold took about as long as the real flights, even in quiet hours (16.8 minutes from handover to landing against 16.2); those it held took 22.2 against 16.2. What decides whether it holds is height at handover: in quiet hours 12% of the aircraft handed over below 9,000 ft held, and 67% of those above 12,000 ft, against about 1 in 10 real ones. They reach their stack still at a median 10,200 ft, and "too high to get down in time" is the first reason in two thirds of the quiet-hour holds.

**How real controllers bring high arrivals in.** Real arrivals handed over above 12,000 ft in quiet hours, not held, fly a nearly direct path from handover to a base or a short final, joining at about 10 to 12 NM, at 300 kt and more over the ground at first, descending at 1,500 to 2,000 ft/min early on: 58 NM in 14.4 minutes, where the simulated ones held and took 22.4. Real descents are faster higher up: the typical rate per flight is 832 ft/min between 3,500 and 7,000 ft and 1,024 above 7,000, with the fastest quarter over 1,400 between 11,000 and 15,500. The simulated pilots fly one rate, drawn from the 3,500 to 11,000 ft measurements (median 901), at every height.

**Tried on the planner** (120 training sessions, the planner alone with the time-based height check: 24.65 minutes per arrival, 295 losses of separation):

- checking a stack level against the whole stack before clearing an aircraft down into it, rather than only aircraft within 6 NM (36 of 63 of the planner's losses on 24 training sessions were at a stack, most just under 3 NM apart): it froze the stacks (27.8 minutes, 190 fewer landed); within 10 NM of the fix only, 25.15 minutes and more losses at the stacks (162 against 147);
- letting the first aircraft of a stack with no wait descend below the stack on the way in: no difference (24.53, better in 37 sessions and worse in 46), since the aircraft that hold are still above the stack when they reach it;
- pilots who descend at the real rate for their height (each keeping its place in the spread): 24.07 minutes, better in 79 sessions and worse in 34, safety about the same; and with the planner also trusting the faster rates it sees, 24.43, no better.

**What this means.** Descent rates by height are a fidelity fix worth about half a minute per arrival; they go into the simulator (measured with `approach.data.response`) before the next full test. The rest is in decisions no planner setting reached: real controllers take high arrivals straight in, release from any level of a stack when there is room, and take whichever aircraft can make the next slot. The next step is to give those decisions to the look-ahead: releases from above the lowest level when laterally clear, and a route straight to base for an aircraft that can make its slot.

### Descent rates by height, and the stack moves (17 November)

**Pilots who descend at the real rate for their height.** Measured on the training days (16,000 flights, `approach.data.response`, `descent.by_height_ft`), the typical rate per flight is 783 ft/min between 3,500 and 7,000 ft, 1,010 between 7,000 and 11,000 and 1,287 between 11,000 and 16,000; the fastest tenth 1,118, 1,536 and 1,977. The simulated pilots now descend at the rate for their height, each keeping its place in the spread at every height, and the response model (the safety check's) and the look-ahead's redrawn pilots do the same. Before, a pilot flew one rate, drawn from the 3,500 to 11,000 ft measurements, at every height.

**Two new look-ahead moves** (`--stack-moves`): taking an aircraft off a stack above the lowest when it is at least 4 NM from every aircraft below it there, and bringing an aircraft on its way to its stack straight onto its downwind. Both judge whether the aircraft can get down in time at the real rates for each height, are judged in copies over 20 minutes (long enough to see the aircraft land), are made only where every copy shows no new trouble, and wait two minutes before another try once tried and not made.

| Every aircraft counted | Minutes per arrival | Landed | Losses of separation | Go-arounds |
| --- | --- | --- | --- | --- |
| **12 dev training sessions** (182 arrivals) | | | | |
| Planner, earlier simulator | 25.0 | 179 | 44 | 13 |
| Look-ahead, earlier simulator | 23.6 | 181 | 2 | 1 |
| Planner, descents by height | 22.6 | 182 | 26 | 10 |
| Look-ahead, descents by height | 22.4 | 181 | 1 | 1 |
| Look-ahead with the stack moves (first version) | 21.6 | 182 | 2 | 0 |
| **24 fresh training sessions** (401 arrivals) | | | | |
| Planner, descents by height | 23.9 | 397 | 57 | 11 |
| Look-ahead, descents by height | 22.8 | 401 | 1 | 0 |
| Look-ahead with the stack moves (first version) | 23.1 | 401 | 3 | 0 |
| Look-ahead with the stack moves (as revised) | 22.6 | 401 | 1 | 0 |
| Real controllers | 19.9 | 401 | 0 | 4 |

- Realistic descents are worth most to the planner: 2.4 minutes per arrival on the dev hours, with fewer losses of separation and go-arounds, since fewer aircraft are too high to leave their stack. The look-ahead's time advantage over it shrinks (much of what it saved was rescuing aircraft that were too high); its safety advantage stays.
- The first version of the stack moves judged every release, the ordinary ones too, over 20 minutes and retried it only after two: it made 20 ordinary releases instead of 80 on the fresh hours and lost more than the new moves gained. As revised, ordinary releases are judged as before and the new moves only add to them: 0.21 minutes per arrival quicker (within chance: the 95% interval is -0.56 to +0.15), quicker in 7 sessions and slower in 9, the gains of 1.3 to 1.6 minutes all in four busy hours, with the same safety. It took 10 aircraft off a stack above the lowest and brought 27 straight in.
- On these fresh hours the look-ahead is now 2.7 to 2.9 minutes per arrival behind the real controllers, against 4.2 on the earlier simulator.

**Running the experiments.** The session's container restarts every few hours, and is also reclaimed when the session looks idle (a background process alone does not keep it alive); a session in progress is lost at a restart. The look-ahead now flies its copies several at once within a session (`--copy-workers`, the same choices since the copies are seeded and kept in order), so with one session at a time on four processors each finishes about three times sooner and a restart loses less.

### The test on the updated simulator (18 November)

**The 120 test sessions** (1,785 arrivals) on the simulator with descents by height, the look-ahead with the stack moves, every aircraft counted:

| | Minutes per arrival | Landed | Losses of separation (away from the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Look-ahead with the stack moves | **22.1** | **1,781** | 17 (8) | **2** | 2 | **0** |
| Its competitor (the planner, time-based height check) | 24.2 | 1,727 | 213 (85) | 51 | 62 | 8 |
| Real controllers | 17.8 | 1,776 | 4 (4) | 14 | 0 | 0 |
| *16 November, earlier simulator:* look-ahead | 23.8 | 1,777 | 10 (7) | 2 | 2 | 1 |
| *16 November, earlier simulator:* competitor | 25.4 | 1,711 | 251 (101) | 63 | 60 | 9 |

- **Against its competitor** every difference is beyond chance: 2.1 minutes per arrival quicker (1.2 to 3.0), quicker in 71 sessions and slower in 32, 54 more landed, 196 fewer losses of separation, 49 fewer go-arounds, 60 fewer gaps inside the minimum, 8 fewer wake infringements.
- **Against the real controllers** the gap is now 4.4 minutes per arrival (3.3 to 5.5), against 6.0 on 16 November. It has fewer go-arounds (2 against 14, beyond chance). It has more losses of separation, 17 against 4, and that difference is now beyond chance (3 to 24 more). Away from the stacks it is 8 against 4, within chance.
- **Against itself on the earlier simulator** it is 1.6 minutes per arrival quicker (1.3 to 2.0). The competitor gained 1.2 from the realistic descents alone, so the stack moves add a few tenths, as on the fresh practice hours. It made 268 ordinary early releases, took 21 aircraft off a stack above the lowest and brought 117 straight in.
- **Its losses of separation rose from 10 to 17**, within chance (2 fewer to 17 more), and the rise is at the stacks: 9 against 3. Away from the stacks it is 8 against 7. Three of the nine stack losses came in sessions where it made neither new move, so they are not all from the new moves.

**Tracing the losses at the stacks.** The nine test sessions with a loss at a stack were flown again exactly as in the test, for diagnosis only, and each came out the same. None of the nine stack losses involved either new move. Almost all were a climb or descent past another aircraft just under 3 NM away (2.0 to 2.9 NM), with 800 to 900 ft between them as one settled toward its level:

- 5 came within 3 minutes of the look-ahead holding one of the pair at another level in its stack, or taking that back. Neither move had to pass the "no new trouble in any copy" veto that releases pass, and taking a hold back needed no gain at all;
- 3 were an aircraft leaving a stack on its downwind and descending close to one still in or arriving at a stack (once over the other stack), with no look-ahead move on either;
- 1 was two aircraft settling into adjacent levels of the same stack.

The two losses away from the stacks in these sessions were two aircraft released from the same stack 30 seconds apart, and a base and a downwind both just adjusted by the look-ahead.

**Next, on training hours (not the test):** holding at another level, and taking it back, made only where every copy shows no new trouble (`--careful-stacks`), first on the 24 fresh training sessions and then on 48 new ones with and without it.

On the 24 fresh training sessions (401 arrivals) it made no difference: 22.6 minutes per arrival both ways (within chance, 0.15 quicker to 0.12 slower), all 401 landed, 2 losses of separation against 1 (1 at a stack both ways), no go-arounds. It vetoed about twice as many moves (1,105 against 572) but still held at another level about as often (183 against 174): those moves are mostly made when the copies already see trouble, and they rarely add new trouble in a copy. These hours have too few losses to show an effect either way. The 48 new sessions were dropped on 19 November, when landing in release order (below) took away most of the planner's losses; they are flown instead without and with the new planner settings.

**Two changes to how the planner lets aircraft leave a stack**, tried on the planner alone, where losses are common enough to show an effect quickly (96 other training sessions, 1,587 arrivals, every aircraft counted). On the 24 fresh sessions, the planner alone had 57 losses of separation: about a third inside the stacks as aircraft settle into levels, a fifth an aircraft leaving a stack, a fifth aircraft merging on the downwind, the rest on base and final.

| Planner alone | Minutes per arrival | Landed | Losses of separation (at the stacks) | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| As it is | 25.08 | 1,517 | 243 (119) | 72 | 58 |
| Lowest leaves first, also for aircraft on their way to the stack within 10 NM of it | 25.22 | 1,517 | 250 (123) | 78 | 61 |
| ... wherever they are | 25.18 | 1,520 | 251 (122) | 79 | 61 |
| The way out flown 4 minutes ahead before a release; it waits if it would pass too close to another aircraft | 25.37 | 1,514 | 229 (128) | 72 | 65 |

Neither helped. Holding back aircraft not yet in the stack changed only about 10 of the 96 sessions, and within 10 NM it added 6 go-arounds (beyond chance). Checking the way out changed 46 sessions but moved the losses rather than removing them: 14 fewer in all and 9 more at the stacks, both within chance, and 0.3 minutes per arrival slower (within chance). Both stay as options (`lowest_first`, `release_check`), off. Like the three stack reworks before them, rules written by hand for the stacks move trouble around; the look-ahead's copies remain the way the stacks are made safer.

**Faster when nothing ahead is waiting.** The planner's slot speeds only ever slowed an aircraft down: with nothing ahead it flew the standard 220 kt on its downwind and 170 on final, where 250 and 180 are allowed. With `free_speed`, an aircraft whose landing is at least a minute later than the gap behind the one ahead needs flies the top of its band. On the same 96 training sessions, the planner alone:

| Planner alone | Minutes per arrival | Landed | Losses of separation (at the stacks) | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| As it is | 25.08 | 1,517 | 243 (119) | 72 | 58 |
| Top of the band on the downwind and final (`fast`) | **23.65** | **1,545** | 297 (125) | 97 | 77 |
| ... on the downwind only (`downwind`) | 24.03 | 1,546 | 305 (122) | 112 | 74 |
| ... on the downwind only while it could still get down in time at that speed (`fast_safe`) | 23.90 | 1,539 | 297 (135) | 96 | 72 |

The time saved is large and beyond chance: 1.4 minutes per arrival (0.9 to 2.0), quicker in 81 sessions and slower in 13, and 28 more landed. But the planner alone can't fly the faster traffic safely: 54 more losses of separation (beyond chance, 6 to 108), almost all away from the stacks, and 25 more go-arounds (within chance). Neither keeping final at the standard speed nor the height check helped. Away from the stacks is where the look-ahead's copies do best, so `fast` was then tried with the look-ahead on the 24 fresh training sessions (23 with traffic, 401 arrivals), against the same look-ahead at standard speeds ([`runs/lookahead/fresh24_sim4_fast.json`](../runs/lookahead/fresh24_sim4_fast.json)):

| Look-ahead | Minutes per arrival | Landed | Losses of separation (at the stacks) | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Standard speeds | 22.58 | 401 | 1 (1) | 0 | 0 |
| Top of the band when nothing ahead waits (`fast`) | **21.70** | 401 | 3 (2) | 0 | 0 |

With the look-ahead flying it, `fast` keeps most of the time it saves: 0.9 minutes per arrival quicker (beyond chance, 0.1 to 1.7), quicker in 18 sessions and slower in 5. Its 2 extra losses of separation are within chance (0 to 5), with no go-arounds or gaps inside the minimum either way; the planner it adjusts, alone, had 63 losses against 57. It goes into the bundle of fixes for the next 120-session test, with its extra losses watched there.

### Shadow mode on the live feed (18 November)

The end goal is an AI that controls real arrivals as they happen. The first step is shadow mode: the AI controls today's real Gatwick arrivals in the simulator, in real time, while the real controllers control the real ones, and the two are compared afterwards.

- **The live feed.** adsb.lol serves every aircraft its receivers can see now, free and without a key. A recorder (`approach.live.feed`) polls it every 5 seconds and keeps every aircraft within 50 NM below 20,000 ft, in the same form as an archived day, so the real arrivals are found in a recording exactly as in the 76 days.
- **Which aircraft are Gatwick arrivals.** The feed doesn't say where an aircraft is going, and most aircraft entering the handover region (40 NM, 15,000 ft) are not Gatwick arrivals: Heathrow arrivals and departures, Gatwick departures, aircraft passing through. As each one enters, the spotter (`approach.live.spotter`) compares its position, height, ground speed, track and vertical rate with every aircraft that entered the region on the training days, and calls it an arrival if most of the 25 most like it landed at Gatwick. Judged on the 14 recent days (none in its table), it found 98.7% of the 4,409 arrivals as they entered, and 2% of the aircraft it called arrivals were not; waiting up to 5 minutes before deciding found 99.5%. For live use the table holds the training and recent days (191,065 entries, 20,399 arrivals).
- **The AI in real time.** Each arrival spotted is handed to the simulator where it really is, at its real height, speed and track, as in the benchmark's sessions, in the hour's GFS forecast winds, and the look-ahead flies it with the settings of the latest 120-session test (from 19 November, with the four planner changes below), keeping pace with the clock (`approach.live.shadow`). Unlike the benchmark, its copies see only aircraft already handed over, not those due in the next few minutes, and the runway is the one in use when it starts.
- **The comparison.** Afterwards the real arrivals are found in the recording, the real controllers are scored on them with the same code, and each aircraft's minutes from handover to landing are set side by side, with a radar replay of the AI's hour and the real tracks behind it.

**A first 6-minute trial** (18:00 UTC, runway 26L): both real arrivals in the window were spotted, none was missed and nothing else was handed over. The AI flew both with no losses of separation, never more than 10 seconds behind the clock; the Emirates 777 took 14.7 minutes from handover to landing against 12.0 in reality, and the easyJet A320, held at WILLO, was on short final when the trial ended.

**The first full hour** (18:22 to 19:22 UTC, runway 26L, in the GFS forecast for 18:00; [`runs/shadow/2026-11-18T1822`](../runs/shadow/2026-11-18T1822/)):

| | AI | Real controllers |
| --- | --- | --- |
| Arrivals handed over in the hour | 14 | 14 |
| Landed | 14 | 14 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival, handover to landing | 20.5 | 15.0 |
| Track miles per arrival | 72 | 57 |
| Aircraft held in a stack | 8 | 0 |

- **Spotting.** Of the 145 aircraft that entered the handover region in the hour, the spotter called 14 Gatwick arrivals, each at least 92% sure. All 14 were real arrivals, and no real arrival was missed.
- **Keeping up.** The AI was never more than 52 seconds behind the clock.
- **Where the 5.5 minutes went.** About 2.2 minutes per arrival were holds: the real controllers held nobody, and the AI sent 8 of the 14 to the WILLO and TIMBA stacks. About 1.1 minutes were a longer final: the AI joined it 16 NM out against 15, and spent 6.7 minutes on it against 5.6. The rest was a longer way round before final. Even the first arrival, with nothing ahead of it, took 17.9 minutes against 15.6.
- **What it means.** The gap is the same kind as on the benchmark's test sessions: 4.4 minutes there, in busier hours, with the copies seeing the aircraft due next. So the next job is the same: find out why the planner holds aircraft that the real controllers brought straight in, on an hour this quiet.

### Why the live hour's aircraft were held: expedite descent (18 November)

The live hour was re-flown offline from the arrivals the shadow run handed over, as fast as the computer goes. The planner alone (no look-ahead, and nothing seen before handover in either case) held 7 aircraft and took 21.5 minutes per arrival, so the holds come from the planner, not from the look-ahead's missing foresight. Tracing its release conditions every 30 seconds found three causes:

- **Not yet inside the RMA.** An aircraft on its way to its stack is released only once inside the RMA, so the first arrival, with nothing ahead of it, flew 5 minutes towards WILLO first.
- **Too high.** Aircraft reached their stack too high to get down in time on any path inside the RMA, and held to lose height. EZY86ZG, handed over at 15,000 ft, descended at about 750 ft/min in the simulator and about 1,300 in reality, and reached WILLO at 11,000 ft.
- **Overtaken while holding.** While one held to lose height, a lower aircraft behind it was released first, so it waited longer still. Each such hold left a gap in the landings that every later arrival inherited: the AI's first landing came 2.4 minutes after the real one, and its last 7 minutes after.

Releasing aircraft before they enter the RMA made things worse (`release_where`): those released far out took the first landing slots, and the aircraft nearer the runway, handed over just after, held behind them. On 96 training sessions (the planner alone), releasing within 10 NM of the RMA took 26.45 minutes per arrival against 26.02 (within chance), and anywhere 27.54 (beyond chance).

**Real arrivals descend faster when they must.** The simulated pilots each descend at one rate for each height, drawn from the spread of real rates, whatever their distance to go. Real arrivals don't. On the 16 training days measured, their rate rises with the height they have to lose for every mile still to fly:

| Height to lose per NM still to fly (ft) | Real descents | Median rate (ft/min) | Fastest tenth (ft/min) |
| --- | --- | --- | --- |
| Under 150 | 25,049 | 556 | 1,120 |
| 150 to 200 | 75,368 | 823 | 1,379 |
| 200 to 250 | 57,429 | 1,115 | 1,692 |
| 250 to 300 | 14,297 | 1,481 | 2,175 |
| 300 to 350 | 991 | 1,935 | 2,600 |

Per flight, on all 46 training days, arrivals higher than a 3 degree path to touchdown descended at a median 1,664 ft/min between 11,000 and 16,000 ft (against 1,287 for every descent there) and 1,286 between 7,000 and 11,000 (against 1,010). Below 7,000 ft, where they are slowing down too, they descended no faster. As an upper bound, with every simulated pilot drawn from the fastest quarter of real rates, the planner alone took 24.27 minutes per arrival against 26.02 on the 96 training sessions, with 167 losses of separation against 260.

Controllers get this with an instruction, so the simulator now has one: **"expedite descent"**. A measured pilot told to expedite descends at the rate real arrivals short of distance reach, at the same place in that spread as its usual rate and never slower, until it reaches the level it is cleared to. The look-ahead's copies redraw it with the pilot, the model of how aircraft respond predicts an expedited aircraft at those rates, and the safety check vets the instruction for separation like a new level. The planner (`expedite`) tells an aircraft to expedite when it is too high to get down in time on any path and expediting would get it down: on its way in with its slot free, or as it is released, instead of holding it to lose height. It is asked for only above 6,000 ft.

| Planner alone, 96 training sessions | Minutes per arrival | Landed | Losses of separation (at the stacks) | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| As it is | 26.02 | 1,507 | 260 (129) | 99 | 65 |
| With expedite descent | **25.00** | 1,508 | **219** (113) | **66** | 67 |

It is better on all three counts, each beyond chance: 1.0 minutes per arrival quicker (0.6 to 1.5), quicker in 66 sessions and slower in 19; 41 fewer losses of separation (3 to 79); 33 fewer go-arounds (15 to 52). On the live hour, re-flown with three sets of pilots, the planner alone took 19.8 minutes per arrival with expedite against 21.0 without, and 17.9 with expedite and `free_speed="fast"` together, with 0 to 2 losses of separation; the real controllers took 15.0. On the 96 training sessions, expedite and `fast` together took 23.74 minutes per arrival, 2.3 quicker than the planner as it is (beyond chance, 1.7 to 2.9; quicker in 86 sessions, slower in 8) and 1.3 quicker than with expedite alone, landing 23 more; but as before, the planner alone can't fly the faster traffic safely: 274 losses of separation and 98 go-arounds, against expedite alone's 219 and 66 (both beyond chance), and about as many as the planner as it is (260 and 99). With the look-ahead, `fast` kept most of its time at little cost in losses, so expedite and `fast` together are now being tried with the look-ahead on the 24 fresh training sessions, before both go into the bundle for the next 120-session test.

With the look-ahead flying them, on the 24 fresh training sessions (23 with traffic, 401 arrivals; [`runs/lookahead/fresh24_sim4_expfast.json`](../runs/lookahead/fresh24_sim4_expfast.json)):

| Look-ahead | Minutes per arrival | Landed | Losses of separation (at the stacks) | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Standard speeds | 22.58 | 401 | 1 (1) | 0 | 0 |
| `fast` | 21.70 | 401 | 3 (2) | 0 | 0 |
| Expedite descent and `fast` | **20.51** | 401 | 1 (0) | 1 | 1 |

Expedite on top of `fast` is 1.2 minutes per arrival quicker (beyond chance, 0.6 to 1.8), quicker in 18 sessions and slower in 3, with 2 fewer losses of separation and 1 more go-around (both within chance). Against the look-ahead at standard speeds without expedite it is 2.1 minutes quicker (1.3 to 2.9), quicker in 20 sessions and slower in 2, with as many losses. So both keep their time with the look-ahead, without the extra losses the planner alone has with them.

### Landing in release order, and straight in (19 November)

**Seeing arrivals before handover makes no difference.** Live, the look-ahead's copies see only aircraft already handed over; in the benchmark they also see the arrivals due in the next few minutes. Re-flown with expedite descent and `free_speed="fast"`, the live hour took 19.15 and 18.35 minutes per arrival with the copies seeing only handed-over aircraft (two sets of pilots), and 18.84 and 18.59 with them seeing every arrival due, with no losses of separation either way. So predicting arrivals before handover from the live feed isn't worth building yet. On this quiet hour the look-ahead was slower than the planner it adjusts: 18.75 minutes against 18.0, which had 0 to 2 losses of separation in each of five sets of pilots against the look-ahead's none.

**Where the planner's time still goes on the live hour.** With expedite descent and `fast`, the planner alone took 18.0 minutes per arrival against the real controllers' 15.0. Holding is down to 0.3 minutes per arrival, and the time on final is about the same (5.9 minutes against 5.5). The rest is getting to final: 12.0 minutes and 49 NM against 9.4 minutes and 43 NM. Over the first six minutes after handover the simulated aircraft were about 30 kt slower over the ground (284 and 247 kt against 313 and 279), because the planner slows every arrival to 220 kt at once; but keeping 250 kt on the way in (`inbound_speed="keep"`) gained only 0.2 minutes on this hour, and choosing who goes next by who can land soonest (`sequence="soonest"` or `"skip"`) nothing.

**Arrivals already lined up with the runway.** Two arrivals were handed over 39 NM east, on the extended centreline: EJU95KL on it at FL104, EJU36EF 4 NM south of it at FL95. The real controllers had them on the localiser 2.1 and 4.2 minutes later, 30 and 22 NM out, and they landed 12.0 and 11.7 minutes after handover. The planner sent both towards TIMBA, 15 NM south of the final, held EJU36EF there, and they joined final 8.5 and 15.3 minutes after handover. EJU36EF also lost its place: the landing order is fixed by each aircraft's first estimated landing, and EZY76BZ, from the north-west, was first estimated at 15.6 minutes when it needed 20, so EJU36EF waited behind it. On the 46 training days, 3.4% of the arrivals on runway 26L (388) were handed over within 8 NM of the centreline more than 25 NM out; the real controllers landed them a median 12.1 minutes later, and held 2% of them.

So the planner can now bring such an arrival straight in (`straight_in`): one within 8 NM of the extended centreline on the final approach side, heading roughly the way of the final, goes direct to a short leg along the course on its own side of the centreline and then onto the localiser, joining at the shortest final that lets it get down (on an expedited descent if need be), with its intercept inside the RMA. It goes when its slot is free or speed alone can make it; it then lands behind every aircraft already released, and ahead of those still on their way to a stack or holding, which wait one slot more, as when a real controller brings one straight in.

**Landing in release order.** Re-flown with the straight-in, EJU78WM went around in 4 of 5 sets of pilots. It had held at TIMBA while RYR49FR, first estimated to land later, was released from WILLO; once EJU78WM was released, the planner put it back ahead of RYR49FR in the landing order, by their first estimates. By then RYR49FR was on its base turn and couldn't fall in behind: EJU78WM came within 1.3 NM of it on final and went around. This can happen whenever one aircraft holds while another leaves the other stack, with or without straight-ins. Now (`released_order`) an aircraft released from its stack lands behind every aircraft already released.

| Planner alone, 96 training sessions | Minutes per arrival | Landed | Losses of separation (at the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| As it was on 18 November | 26.02 | 1,507 | 260 (129) | 99 | 65 | 14 |
| With expedite descent | 25.00 | 1,508 | 219 (113) | 66 | 67 | 14 |
| With expedite and `fast` | 23.74 | 1,530 | 274 (126) | 98 | 71 | 14 |
| ... and landing in release order | 22.72 | 1,539 | 159 (119) | 36 | 19 | 5 |
| ... and straight in | **22.66** | 1,539 | **153** (115) | 38 | **18** | 5 |

Landing in release order is what matters: against expedite and `fast` alone it is 1.0 minutes per arrival quicker (0.6 to 1.5; quicker in 56 sessions, slower in 12), with 115 fewer losses of separation (75 to 162), 62 fewer go-arounds (40 to 85), 52 fewer gaps inside the minimum and 9 fewer wake infringements, all beyond chance. The losses away from the stacks fall from 148 to 40: most of the planner's losses there, and most of its go-arounds, came from aircraft put back ahead of one already on its way in. The straight-in on top changed 22 sessions, by little (all within chance), since few arrivals are handed over on the final line. Together, against the planner as it was on 18 November, they are 3.4 minutes per arrival quicker (2.7 to 4.1), quicker in 89 of the 96 sessions, with 107 fewer losses of separation, 61 fewer go-arounds and 32 more landed, and still no aircraft leaving the RMA or going below a minimum altitude.

On the live hour, with both, the planner alone took 17.35 minutes per arrival (five sets of pilots) against 18.0 without them, with 3 losses of separation in all against 5 and no go-arounds; EJU95KL and EJU36EF took 11.5 to 13.0 minutes. The real controllers took 15.0. The look-ahead on top of the planner with all four changes, its copies seeing only aircraft already handed over as live, took 17.52 and 17.75 minutes per arrival (two sets of pilots) with no losses of separation or go-arounds, against 18.75 with expedite and `fast` alone and 20.5 in the live run.

**Is the look-ahead slower than the planner on quiet hours in general?** No: on the benchmark it is as quick in quiet hours and gains in busy ones. In sessions with 1 to 6 arrivals it took 17.49 minutes per arrival against the planner's 17.66 on the 120 test sessions (15 such sessions; the planner had 1 loss of separation and 1 go-around, the look-ahead none) and 17.64 against 17.66 on the 48 new training sessions (7), and on the 24 fresh ones, with expedite and `fast`, the two were the same in both quiet sessions. With 19 or more arrivals it was 1.9 to 3.3 minutes quicker. On the live hour its few tenths of a minute are most likely the price of avoiding the planner's occasional losses of separation there (3 in five sets of pilots, against none).

**What still separates it from the real controllers on the live hour.** With all four changes the look-ahead took 17.5 minutes per arrival against the real 15.0. It landed the aircraft in the real controllers' order apart from one, and most of the difference comes from two arrivals from the south-east and the aircraft behind them:

- **EZY71HM**, handed over at FL139 38 NM south-east with nothing ahead of it, held a lap at TIMBA as too high and then flew east to lose height: 17.6 minutes to land against 11.1. Its real crew came down at 1,300 to 1,600 ft/min, then at 3,000 ft/min for a minute between 7,800 and 4,800 ft (faster than nine real arrivals in ten at that height), and joined final 9 NM out. The simulated pilot, near the median (1,000 to 1,200 ft/min), could not have got down on any path the planner may use, even expediting. The three that came after it (CFG2CD, EXS8PF and IBE09KT) each landed 4 to 5 minutes later than in reality. Planning each aircraft's descent at the measured median rate for each height, scaled by how fast it is seen descending, instead of its rate now capped at 1,100 ft/min, was slower on this hour (18.5 minutes per arrival against 17.35, the planner alone, five sets of pilots, with more holds), so it was dropped.
- **EJU78WM**, handed over at FL125 from the same direction, was brought in by the real controllers ahead of two others, on a final 18 NM out, its intercept up to 0.9 NM over the RMA's edge; it took 14.2 minutes against 20.5. The planner's longest final from the south is 14.5 NM: the RMA's south-east edge runs at about 26° to the final, so a longer final puts the intercept over it, and the safety check lets a heading take an aircraft at most 0.5 NM over the edge. Real controllers keep arrivals inside the RMA (0.6% of arrivals on westerly hours in the 60 days scored went more than 1 NM outside), but use its edge for long finals. [Question 1](questions-for-a-gatwick-controller.md) for a Gatwick controller now asks about this case, before the safety check is changed for it.

**The look-ahead with all four changes, on the 24 fresh training sessions** (seed 2027; the same sessions as the table under expedite descent above):

| Look-ahead, 24 fresh training sessions | Minutes per arrival | Landed | Losses (at the stacks) | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Standard speeds (18 November) | 22.58 | 401 | 1 (1) | 0 | 0 |
| Expedite descent and `fast` | 20.51 | 401 | 1 (0) | 1 | 1 |
| All four changes | **20.30** | 401 | **0** | **0** | **0** |

Against the look-ahead of 18 November it is 2.3 minutes per arrival quicker (1.9 to 2.8), quicker in all 23 sessions with arrivals, with no losses of separation, go-arounds or gaps inside the minimum. Against expedite and `fast` alone, landing in release order and straight in add 0.2 minutes (within chance; quicker in 15 sessions, slower in 4) and take away the one loss of separation, go-around and short gap. The planner under it, alone, took 21.96 with 42 losses of separation: the look-ahead still does the work of keeping it safe. As before, the gain is in the busy hours: with 19 or more arrivals 21.15 against the planner's 22.55, with 6 or fewer the same.

**On the 48 new training sessions** (seed 2028, 753 arrivals; [`runs/lookahead/train48_sim4_bundle.json`](../runs/lookahead/train48_sim4_bundle.json)) the look-ahead with all four changes took 19.76 minutes per arrival against 21.85 with the settings of the last 120-session test, but had 13 go-arounds against 4. Each was traced:

- **Too fast at 1,000 ft (5).** With `fast`, an aircraft with nothing ahead of it waiting flew its downwind at 250 kt and was slowed only for its base turn. A pilot who slows down slowly (the simulated pilots' rates are drawn from real ones) was still more than 25 kt above its approach speed at 1,000 ft, and went around. Now (`slow_room`) a downwind aircraft keeps more than 180 kt only while a slow pilot (0.32 kt a second) could still slow to 180 kt in the track left before it joins final, less 1 NM; and, with descents planned by time, only while it would still get down at that speed.
- **Expedite cancelled (3).** The look-ahead's `hold_level` move had briefly climbed an aircraft told to expedite, which ends the expedite, as any new level does. The planner said "expedite" only once, so it went on planning an expedited descent the pilot was no longer flying, and the aircraft reached final too high. Now it says it again whenever its plan needs it and the aircraft isn't expediting.
- **A slow pilot told to expedite (1).** The planner planned an expedited descent at the median rate of real arrivals short of distance. Now, from 30 seconds after the instruction, it scales that by the rate the aircraft is seen to descend (between half and twice). VLG6VX in session 4, descending at 550 to 800 ft/min while expediting, still goes around.
- **A business jet given a light aircraft's approach speed (4).** The simulator gave light business jets (wake category light: Citations, Learjets, the Phenom 300, the Hawker 800) the 90 kt approach speed of a small propeller aircraft. NJE990K, a Citation in session 36, couldn't slow to it in time and went around four times, under every controller. They now approach at 120 kt. 17 of the 26,000 real arrivals of the 60 days are of these types; the bug was in every earlier run, so the table also gives the totals without session 36.

| Look-ahead, 48 new training sessions | Minutes per arrival | Landed | Losses (at the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Settings of the last 120-session test | 21.85 | 751 | 1 (1) | 4 | 0 | 0 |
| All four changes | 19.76 | 752 | 2 (0) | 13 | 0 | 0 |
| ... with `slow_room` and the go-around fixes | **20.13** | **753** | 4 (2) | **2** | 1 | 1 |
| *Without session 36:* | | | | | | |
| Settings of the last 120-session test | 21.86 | 734 | 1 (1) | 0 | 0 | 0 |
| All four changes | 19.74 | 735 | 2 (0) | 8 | 0 | 0 |
| ... with `slow_room` and the go-around fixes | 20.19 | 735 | 4 (2) | 2 | 1 | 1 |

The fixes take away 11 of the 13 go-arounds (2 to 23, beyond chance) for 0.4 minutes per arrival (0.05 to 0.7; slower in 36 sessions, quicker in 10), the cost of slowing down on the downwind in time for the slowest pilots. Against the settings of the last 120-session test the look-ahead is now 1.7 minutes per arrival quicker (1.3 to 2.1), quicker in 46 of the 48 sessions, with 2 fewer go-arounds and 3 more losses of separation, both within chance (−11 to +4 and −1 to +7). With 19 or more arrivals it took 21.26 minutes against 22.97 (19 sessions), with 6 or fewer 17.25 against 18.32 (7). The planner under it, alone, took 21.46 minutes with 51 losses of separation and 8 go-arounds ([`runs/lookahead/train48_sim4_slow.json`](../runs/lookahead/train48_sim4_slow.json)).

**Next:** the next 120-session test with all four changes and `slow_room` ([below](#the-test-with-the-planner-fixes-20-november); shadow mode uses them too); meanwhile, on the training sessions, tracing the 4 losses of separation (sessions 4, 7, 24 and 28).

### The second live hour (19 November)

The look-ahead with all four changes flew the real Gatwick arrivals of a second hour, 10:28 to 11:28 UTC, on runway 26L in the GFS forecast for 10:00 ([`runs/shadow/2026-11-19T1024`](../runs/shadow/2026-11-19T1024/)). The look-ahead practice runs were paused for the hour so it kept pace with the clock; it was never more than 16 seconds behind.

| | AI | Real controllers |
| --- | --- | --- |
| Arrivals handed over in the hour | 12 (one not an arrival) | 11 |
| Landed | 12 | 11 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival, handover to landing (the 11 arrivals) | 16.25 | 13.49 |
| Track miles per arrival | 58 | 51 |
| Aircraft held in a stack | 3 | 0 |

The gap is 2.8 minutes per arrival, against 5.5 on the first live hour (20.5 against 15.0, before the four changes).

- **Spotting.** Of the 219 aircraft that entered the handover region, the spotter called 12 Gatwick arrivals. All 11 real arrivals were among them; the twelfth, KQA109, a Kenya Airways 787, was departing Gatwick: the feed saw it take off from 26L, and as it levelled at 15,000 ft it crossed the top of the region and was called an arrival (88% sure). The AI flew it in and landed it, taking a slot the real arrivals behind it didn't have to give up. Now the spotter never judges an aircraft the feed has seen on the ground at Gatwick, or climbing away within 3 NM of it, on that visit: on the 14 recent days this skips 4,588 of 44,147 entries and changes nothing else (still 98.7% of arrivals found, and the same 87 called arrivals that were not), and on both live recordings it drops only KQA109. Re-flown without it (the planner alone, five sets of pilots), the hour took 17.26 minutes per arrival against 17.34: it cost the aircraft behind it about 2.5 minutes, the hour about 0.1.
- **Where the 2.8 minutes went.** Most of it follows from one aircraft. EZY58UG, handed over at 13,600 ft 31 NM south-east with nothing ahead, was held at TIMBA as too high and landed 18.6 minutes after handover against 11.6. Its real crew, already descending at 2,000 ft/min at handover, came down from 13,500 to 5,200 ft in 5 minutes (about 1,650 ft/min) at 260 to 300 kt over the ground, on a nearly direct line to a base and a 9 NM final. The simulated pilot (in the planner-alone re-flight traced, at about 770 ft/min while slowing to 220 kt) was still at 11,700 ft on entering the RMA near TIMBA; even expediting it could not have got down on the planner's longest final from the south, so it held. The runway then stood empty for 7 minutes, where the real controllers landed EZY58UG; the AI landed THY6YE next, at about its real time, and every arrival after it 1.5 to 5.7 minutes later than in reality, two of them (PGT75UJ and NSZ62Q) after holding for their slots. The same thing happened to EZY71HM on the first live hour.
- **The simulated pilots' descent rates.** A simulated pilot's rate is drawn at random from the measured spread, whatever the aircraft was doing when handed over. But on the 46 training days, of the 11,016 arrivals handed over above 11,000 ft and not held, those descending at more than 2,000 ft/min at handover came down to 7,000 ft at a median 1,221 ft/min, and those level or under 500 ft/min at 764 (rank correlation 0.44; 0.59 over the first 3 minutes). Drawing each pilot's place in the spread partly from its rate at handover (a normal copula with correlation 0.5), re-flown with the planner alone, made this hour quicker (16.42 minutes per arrival against 17.26; EZY58UG 13.9 against 16.7) but the first live hour slower (17.85 against 17.35): EZY71HM was handed over descending at only 960 ft/min, and its real crew later came down at 1,300 to 3,000. It would change the simulator every result has been measured in, so it needs the training hours, not two live ones, to decide it; it is an open question for now.

### The test with the planner fixes (20 November)

**The 120 test sessions** (1,785 arrivals) with the four planner changes of 18 and 19 November (expedite descent, `fast`, landing in release order and straight in) and `slow_room`, the look-ahead with the stack moves on top, as shadow mode now flies, every aircraft counted ([`runs/lookahead/test120_sim4_slow.json`](../runs/lookahead/test120_sim4_slow.json)):

| | Minutes per arrival | Landed | Losses of separation (away from the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Look-ahead with the planner fixes | 20.5 | 1,783 | 8 (3) | 12 | 1 | 0 |
| The planner under it, alone | 21.7 | 1,755 | 152 (53) | 26 | 20 | 2 |
| Real controllers | 17.8 | 1,776 | 4 (4) | 14 | 0 | 0 |
| *18 November:* look-ahead | 22.1 | 1,781 | 17 (8) | 2 | 2 | 0 |
| *18 November:* the planner under it, alone | 24.2 | 1,727 | 213 (85) | 51 | 62 | 8 |

- **Against the 18 November test** it is 1.6 minutes per arrival quicker (1.3 to 2.0, beyond chance), quicker in 105 of the 116 sessions with arrivals and slower in 11. Its losses of separation fell from 17 to 8, 5 of them at the stacks against 9: within chance, just (19 fewer to none). Its go-arounds rose from 2 to 12, beyond chance (1 to 21 more); they are traced below.
- **Against the real controllers** the gap is now 2.7 minutes per arrival (1.6 to 3.8), against 4.4 on 18 November and 6.0 on 16 November. Its 8 losses of separation against their 4 are now within chance (3 fewer to 11 more), as are its 12 go-arounds against their 14.
- **The planner alone gained most:** 2.5 minutes per arrival quicker than on 18 November, with 61 fewer losses of separation, 25 fewer go-arounds and 42 fewer gaps inside the minimum. The look-ahead on top of it is 1.2 minutes per arrival quicker again (0.6 to 1.8) and takes away 144 of its 152 losses of separation and 14 of its 26 go-arounds, all beyond chance. It released aircraft early from a stack 157 times (268 on 18 November), took 22 off a stack above the lowest and brought 101 straight in: with the planner's own expedite and straight-in, it has less left to do.
- **Light business jets.** The approach speed fix of 19 November changes the two test sessions with one (27 and 104, a Learjet 60 in each) for every simulated controller; the real controllers' figures are unchanged.

**By traffic level** (minutes per arrival, each session weighted by its arrivals):

| Arrivals in the session | Sessions | Look-ahead | 18 November | Planner alone | Real controllers | Gap to the real controllers |
| --- | --- | --- | --- | --- | --- | --- |
| 1 to 6 | 15 | 16.46 | 17.38 | 16.45 | 13.47 | 3.0 |
| 7 to 12 | 20 | 18.79 | 20.15 | 18.66 | 15.88 | 2.9 |
| 13 to 18 | 41 | 19.39 | 20.72 | 20.12 | 16.34 | 3.1 |
| 19 or more | 40 | 21.93 | 23.91 | 23.83 | 19.46 | 2.5 |

The gap to the real controllers is now about the same at every traffic level, 2.5 to 3.1 minutes per arrival, and in quiet hours the look-ahead and the planner alone are level. So what is left is not how the busy hours are sequenced but how each aircraft is flown from handover to the runway: its path, its speeds and its descent. That is where the next work goes, starting from the quiet sessions, where nothing else is in the way.

**Tracing the go-arounds.** The 10 test sessions with a go-around were flown again exactly as in the test, for diagnosis only, and each came out the same:

- **10 were too fast at 1,000 ft**, at 165 to 177 kt where 25 kt above the approach speed is the most allowed (165 kt for most types). With `fast`, an aircraft with nothing ahead of it waiting flew 180 kt on its intercept and final down to 7 NM, where the pilot takes over its own speeds. A pilot slow to slow down (the simulated pilots' rates are drawn from real arrivals', and these were near the slowest tenth both while descending and from 5 NM to the approach speed) could not lose enough by 1,000 ft. Six of the ten were two aircraft going around again on their next approaches, flown the same way: EFW5JM four times in session 27 and TOM3AE twice in session 25. `slow_room` fixed the same thing on the downwind, but not on final.
- **2 were too high:** EZY12YV (session 32), climbed back to 3,000 ft by a look-ahead move as it turned onto final, met the glide path from above 7.2 NM out; RYR6DK (session 100) joined the final only 4.9 NM out.

Real arrivals flew their finals slower than that. Of 2,260 arrivals of types with a 140 kt approach speed on 8 training days, established on final, the median was 174 kt at 10 NM, 170 at 9, 165 at 8, 163 at 7 and 161 at 5; one in seven was faster than 175 kt at 7 NM. A new planner option, `final_room`, keeps the speed on the intercept and final no faster than one the slowest simulated pilot (0.277 kt a second, the slowest the simulator draws while descending) could slow from to 160 kt by 5 NM, less half a mile: 180 kt only beyond about 9 NM and 170 kt to 7 NM, close to the real medians. The go-arounds were found on the test hours, but the fix is measured on training hours only. On 96 training sessions (the planner alone, seed 2027) it costs no time (0.02 minutes per arrival, within chance, −0.13 to +0.13), but those sessions had only 3 go-arounds of this kind, against 12 for spacing (4 more of those with it, within chance). On the same sessions with every pilot slow to slow down (each pilot's slowing, level, descending and from 5 NM, drawn from the slowest fifth of the real rates, the same pilot both ways), it took away 49 of the 51 go-arounds too fast at 1,000 ft (62 go-arounds in all against 16, beyond chance, 25 to 72 fewer) and was 0.34 minutes per arrival quicker (0.14 to 0.58, beyond chance): slower in 51 sessions, by the seconds of slowing earlier, and much quicker where it saved a go-around. The planner alone had 14 more losses of separation with it (none to 29 more, within chance, just). With the look-ahead, on the 48 new training sessions ([`runs/lookahead/train48_sim4_final.json`](../runs/lookahead/train48_sim4_final.json)), against the same look-ahead with `holders` and without `final_room`:

| Look-ahead, 48 new training sessions | Minutes per arrival | Landed | Losses (at the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| With `holders` | 20.11 | 753 | 1 (0) | 2 | 1 | 0 |
| ... and `final_room` | **20.08** | 753 | **0** | **1** | **0** | 0 |

- 0.03 minutes per arrival quicker (0.33 quicker to 0.22 slower, within chance), quicker in 13 sessions and slower in 21, by seconds in most. One go-around fewer (session 21's; session 4's remains) and one loss of separation fewer, both within chance.
- Session 28's loss of separation didn't happen. `final_room` does nothing for that kind of loss, so this is most likely the knock-on of slower finals changing the timing of what follows, not a fix for it.
- The planner under it, alone, took 21.32 minutes per arrival against 21.53 (0.87 quicker to 0.16 slower), with 41 losses of separation against 47 (16 fewer to 3 more) and the same 8 go-arounds; all within chance.

`final_room` is now on main. It is a planner option, off unless asked for; the runs after this one use it, and shadow mode will once these results have been seen.

**Next, on training hours:** the same-stack safety check and the `holders` stack check (now running on the 48 new training sessions), then `final_room`; and tracing the test's 8 losses of separation, for diagnosis only.

### Holders in the same stack (21 November)

**The 4 losses of separation on the 48 new training sessions** (the look-ahead with all four changes and `slow_room`, `train48_sim4_slow`) were each traced:

- **Session 24, two holders in one stack.** With the model look-ahead, the safety check took a holding aircraft to stay at its level, so a climb or descent in a hold was never checked; and two aircraft on opposite sides of the same racetrack, more than 3 NM apart, could be cleared through each other's level, though the hold soon brings them together.
- **Session 7, a holder the planner didn't know about.** The look-ahead's `hold_level` move had climbed an aircraft holding at TIMBA to FL120, but the planner still took it as the bottom of the stack and cleared the next arrival, still far off, down to FL80 through it: 891 ft apart two minutes later, beyond the safety check's two-minute look-ahead. Only the training world's own check counts it; the scoring does not.
- **Session 4, during a go-around.** Two aircraft close together inside the runway area as VLG6VX went around (the slow pilot told to expedite, [above](#landing-in-release-order-and-straight-in-19-november)). The scoring does not count it.
- **Session 28, away from the stacks.** A Dash 8 and an A320neo converging on their way in while descending at different rates.

**The same-stack safety check** fixes the first. In the safety check's model look-ahead a holding aircraft now climbs and descends to its cleared level, and two aircraft holding within 10 NM of each other count as one above the other, whatever their distance apart now (WILLO and TIMBA are 17 NM apart, and a hold reaches about 8 NM from its fix). On the 48 training sessions (seed 2028, 753 arrivals; [`runs/lookahead/train48_sim4_samestack.json`](../runs/lookahead/train48_sim4_samestack.json)):

| Look-ahead, 48 new training sessions | Minutes per arrival | Landed | Losses (at the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| With `slow_room` and the go-around fixes | 20.13 | 753 | 4 (2) | 2 | 1 | 1 |
| ... and the same-stack check | 20.34 | 753 | **2 (1)** | 2 | **0** | **0** |

- Session 24's loss is gone, and so is session 4's (its go-around remains). Session 7's remains: the `holders` planner check below is for it. Session 28's remains.
- **It costs no time beyond chance:** 0.20 minutes per arrival (0.07 quicker to 0.63 slower), the same in 29 sessions, quicker in 9 and slower in 10. Nearly all of it is one session: session 6, the busiest (28 arrivals), took 4.9 minutes per arrival more. The check blocked none of the look-ahead's instructions there; its copies of the future, flown with the stricter check, came out differently, and the look-ahead chose differently from early on. Without session 6 the two are level (19.87 against 19.85).
- The planner under it, alone, took 21.62 minutes per arrival against 21.46, with 54 losses of separation against 51 (both within chance: 0.01 quicker to 0.46 slower, and 3 fewer to 11 more). The planner's own instructions also go through the safety check, which now holds back some of them near the stacks.

The same-stack check is now on main and in every run after this one.

**`holders`, for session 7.** A new planner option, `stack_check="holders"`, treats every aircraft holding in a stack, at the level it is cleared to, as one an arrival may not be cleared down through on its way to that stack. With the look-ahead on the same 48 training sessions ([`runs/lookahead/train48_sim4_holders.json`](../runs/lookahead/train48_sim4_holders.json)):

| Look-ahead, 48 new training sessions | Minutes per arrival | Landed | Losses (at the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| With the same-stack check | 20.34 | 753 | 2 (1) | 2 | 0 | 0 |
| ... and `holders` | **20.11** | 753 | **1 (0)** | 2 | 1 | 0 |

- Session 7's loss is gone; the one left is session 28's, away from the stacks. The gap inside the minimum is new, in session 45.
- 0.23 minutes per arrival quicker (0.80 quicker to 0.27 slower, within chance), quicker in 13 sessions and slower in 10. The losses and go-arounds are within chance too: 1 fewer loss (3 fewer to none), the same go-arounds.
- The planner under it, alone, took 21.53 minutes per arrival against 21.62, with 47 losses of separation against 54 (30 at the stacks against 32) and 7 gaps inside the minimum against 9; all within chance (0.40 quicker to 0.10 slower; 19 fewer to 4 more losses).

`holders` is now on main. It is a planner option, off unless asked for; the runs after this one (`final_room`, then early release) use it, and shadow mode will once these results have been seen.

### Releasing the next arrival before it reaches the RMA (21 November)

**Where the busy hours' time goes.** On 96 training sessions (the planner alone with the 20 November bundle, seed 77), every gap between two landings in a busy spell was compared with the shortest the spacing rules allow, and the aircraft landing second was looked at 10 minutes before the first landed. Of 1,272 busy gaps (3.10 minutes on average, 1.62 more than the shortest allowed), in 18% the second aircraft was still on its way to its stack, outside the RMA; those gaps hold 31% of the extra time, 2.9 extra minutes each on average against 1.2 when it had already been released. The planner releases an aircraft towards its downwind only once it is inside the RMA, so the runway waited for it. Terminal Control often takes an arrival off its route earlier.

An earlier try (19 November) released aircraft anywhere, or within 10 NM of the RMA, and did worse or no better: aircraft released far out took the first landing slots, and those nearer the runway, handed over just after, held behind them. The new option releases one outside the RMA only when no aircraft still waiting to be released is ahead of it in the queue, so it takes no one's place: `release_where="first"` from anywhere, `"first_near"` only within 10 NM of the RMA.

**Results**, the planner alone on 96 training sessions (seed 2027, 1,614 arrivals; the test hours were not used):

| Release outside the RMA | Minutes per arrival | Landed | Losses of separation (at stacks) | Go-arounds |
| --- | --- | --- | --- | --- |
| Never (as before) | 22.58 | 1,563 | 145 (105) | 19 |
| `first`, from anywhere | 22.20 | 1,584 | 150 (95) | 36 |
| `first`, with the release check and the re-sequence fix below | 21.98 | 1,584 | 125 (87) | 16 |
| `first_near`, within 10 NM | 21.66 | 1,584 | 128 (87) | 17 |
| `first_near`, with the re-sequence fix below | **21.63** | 1,584 | 126 (88) | **13** |

- **`first` from anywhere** doubled the go-arounds (17 more, 3 to 32, beyond chance). Traced on training sessions: aircraft were released at the handover, about 30 NM out at FL150 and 280 to 310 kt, on a path planned for an expedited descent; an aircraft expediting barely slows down, and they were still 1,000 to 1,500 ft above the glide path and over 200 kt at 12 NM. One released north-west of the airport flew across the final approach course to its downwind on the south side, was turned in too close and missed the localiser. So `first` now releases an aircraft outside the RMA only when it is no faster than 250 kt, already on its downwind's side of the final approach course, and able to get down on its usual descent rather than an expedited one: 16 go-arounds and 0.60 minutes per arrival quicker than before (0.10 to 1.37, beyond chance).
- **A planner fault, found on the way.** An aircraft that misses the localiser is brought round again, but its approach clearance stands, and on its way round it can capture the localiser after all. The planner still flew it as if on its downwind: 250 kt all the way down the glide path, and it went round at 246 kt. Now an aircraft established like that is flown as cleared, with the final approach speeds. With releases only inside the RMA this never happened on these 96 sessions (the results are identical with and without the fix); with `first_near`, 13 go-arounds with it against 17 without.
- **`first_near` with the fix is the best:** 0.96 minutes per arrival quicker than releasing inside the RMA only (0.37 to 1.77, beyond chance), quicker in 62 sessions and slower in 10, with 21 more aircraft landed in the hour (none to 59 more), 6 fewer go-arounds (14 fewer to 2 more) and 19 fewer losses of separation (54 fewer to 7 more), both within chance. The check made for `first` cost `first_near` 0.34 minutes per arrival (0.15 to 0.56, beyond chance) with no fewer go-arounds or losses, so it applies to `first` only: within 10 NM of the RMA, an arrival is already low and slow enough.

Per-session results: `runs/planner/release96.csv`.

**With the look-ahead**, on the 48 new training sessions (seed 2028, 753 arrivals; [`runs/lookahead/train48_sim4_release.json`](../runs/lookahead/train48_sim4_release.json)), against the same look-ahead with `final_room` and releases only inside the RMA:

| Look-ahead, 48 new training sessions | Minutes per arrival | Landed | Losses (at the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| With `final_room` | 20.08 | 753 | 0 | 1 | 0 | 0 |
| ... and `first_near` | **19.77** | 753 | 3 (1) | 1 | 0 | 0 |

- **0.31 minutes per arrival quicker** (0.03 to 0.62, beyond chance), quicker in 29 sessions and slower in 12, and quicker at every traffic level: 0.41 in the 19 sessions with 19 or more arrivals.
- **3 losses of separation against none** (sessions 19, at a stack, 29 and 46), within chance, but only just (none to 7 more). The go-arounds are the same in number (1), in a different session (16 against 4).
- **The 3 losses, traced** (each session flown again exactly as in the run, for diagnosis only; each came out the same). All three are an aircraft descending to its downwind past another near a stack, which neither the look-ahead's copies nor the safety check caught in time:
  - *Session 29, early release.* The Boeing 787 SVA101, released 3 NM outside the RMA and 8 NM east of TIMBA, was cleared to 3,000 ft with an expedited descent at the same moment as EZY81LT was released from the TIMBA hold, also to 3,000 ft. EZY81LT turned from its outbound leg the short way, through the east, towards SVA101, which was coming down faster from 650 ft above: 2.9 NM and 59 ft, just inside the minimum. The look-ahead saw it 8 seconds before and stopped SVA101 at 4,000 ft, too late.
  - *Session 19, early release at the RMA's edge.* EZY6324, which the look-ahead had climbed to FL120 to keep it above the TIMBA stack, was released 30 seconds later 0.6 NM outside the RMA and turned north on an expedited descent to 3,000 ft, past EFW4PL holding at TIMBA, through its level: 2.2 NM and 848 ft. `holders` stops an aircraft being cleared down into its stack through a holder's level, not past it on the way to its downwind.
  - *Session 46, inside the RMA.* The look-ahead released RYR4JT from the WILLO hold to descend to 3,000 ft, on a track 2 NM north of TOM34K's on the downwind, 1,650 ft below it; RYR4JT came down through its level: 2.7 NM and 879 ft.
  So two of the three involve an aircraft released outside the RMA near TIMBA, and early release adds more such moments, but the kind of loss is not new: descents past a nearby aircraft are what the planner's own release check (`release_check="path"`, 18 November) was for, and on the planner alone that moved losses around rather than removing them. 3 in 753 arrivals (0.4%) is about the look-ahead's rate on the 20 November test (8 in 1,785) and above the real controllers' there (4 in 1,776). The losses are too few on 48 sessions to measure a fix by; one would be measured first by the planner alone's losses involving an aircraft released outside the RMA.
- The planner under it, alone, took 21.02 minutes per arrival against 21.32 (0.61 quicker to 0.05 slower), with 47 losses of separation against 41, 13 go-arounds against 8 and 14 gaps inside the minimum against 8, all within chance; and 2 wake infringements against none, within chance just. On these 48 sessions early release helped the planner alone less than on the 96 (0.29 minutes per arrival against 0.96), and made it no safer.

`first_near` is now on main, with its re-sequence fix. It is a planner option, off unless asked for; shadow mode will use it once these results have been seen.

### The busy gaps against the real controllers', and closer spacing (21 November)

**The real controllers' busy gaps.** The same measure of busy gaps on the real landings of the same 96 training sessions (seed 77): 1,123 gaps, 2.65 minutes on average (median 2.43), only 7% of them longer than 4 minutes, and that with departures between some of them, which the simulator doesn't have yet. The planner alone left 3.10 minutes (median 2.73), 18% longer than 4 minutes, both with the 20 November bundle and with `holders`, `final_room` and `first_near` added.

With all of those, in 60% of the planner's busy gaps the aircraft landing second was already on its downwind 10 minutes before the first landed, and those gaps hold 48% of the extra time, 1.29 minutes each. It had been released a median 11.4 minutes before the first landed. The longest gaps are the rarer cases: the second aircraft still outside the RMA (3.4 extra minutes), the one ahead of it still holding (3.1), too high (2.5 to 3.4) or not yet handed over (3.9). So most of the extra time is now in how closely aircraft already on their way to final are spaced.

**Not the final approach.** Split into stages, the planner's arrivals took 4.12 minutes over their last 8 NM against the real arrivals' 3.41, but leaving out go-arounds the medians are the same (3.33 against 3.36). The rest is the go-arounds (21, about 20 minutes each, 0.28 minutes per arrival) and the measure itself: an aircraft counts as inside 8 NM the first time it is within 8 NM along the centreline and 1 NM either side of it, at any height, and arrivals for WILLO from the north cross the extended centreline high on their way.

**Closer spacing.** The planner plans each landing slot at the spacing minimum plus 1 NM. Planning closer, the planner alone on 96 training sessions (seed 2027, 1,614 arrivals) with `holders`, `final_room` and `first_near`:

| Planned margin over the minimum | Minutes per arrival | Landed | Losses of separation (at stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| 1 NM (as now) | 21.63 | 1,584 | 126 (88) | 13 | 28 | 3 |
| 0.5 NM | 20.24 | 1,611 | 220 (77) | 70 | 126 | 12 |
| None | 20.31 | 1,610 | 332 (63) | 146 | 224 | 27 |

- **Half a mile** is 1.39 minutes per arrival quicker (0.64 to 2.24, beyond chance) and lands 27 more, but with 94 more losses of separation (54 to 137 more) and 57 more go-arounds, all beyond chance. The losses it adds are away from the stacks, on the way to final and on it (143 against 38): the planner alone can't hold spacing that tight once the pilots' speeds and descents vary.
- **No margin** is no quicker than half a mile, with more of everything else.

**Half a mile with the look-ahead (22 November).** The look-ahead with `holders`, `final_room` and `first_near` on the 48 training sessions (seed 2028, 753 arrivals), planning at half a mile (`runs/lookahead/train48_sim4_margin`) against 1 NM (`train48_sim4_release`):

| Planned margin over the minimum | Minutes per arrival | Landed | Losses of separation (at stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| 1 NM | 19.77 | 753 | 3 (1) | 1 | 0 | 0 |
| 0.5 NM | 19.17 | 753 | 3 (0) | 0 | 2 | 0 |

- **Quicker, and no less safe on these sessions.** 0.60 minutes per arrival quicker (0.33 to 0.88, beyond chance), quicker in 34 sessions and slower in 5. The same number of losses of separation (4 fewer to 4 more), one go-around fewer and two gaps inside the minimum against none (0 to 5 more), all within chance, the gaps just.
- **The look-ahead keeps the spacing the planner alone can't.** The planner under it, alone with half a mile, had 95 losses of separation against 47 (19 to 79 more), 38 go-arounds against 13 and 37 gaps inside the minimum against 14, all beyond chance, for 0.88 minutes per arrival (0.13 to 1.78 quicker). With the look-ahead on top, its landing gaps were 2.26 NM from the target on average against 2.68; it gave more speed instructions (0.56 per arrival against 0.35) and released fewer aircraft early from the stacks (43 against 67).
- **The 3 losses and 2 close gaps, traced.** Re-flown, each session came out as in the run. None of the losses is on the way to final or on it, where the planner alone's extra losses with half a mile were; all three are descents past a nearby aircraft near the stacks, the kind seen with early release:
  - *Session 29* is the same loss as with 1 NM: SVA101 and EZY81LT near TIMBA, now 2.8 NM and 59 ft.
  - *Session 12.* EZY73CL, released from the TIMBA hold to 3,000 ft on a heading of 015, came down across EZY8254's path, which had left the same hold two minutes before at 250 kt: 1.6 NM and 878 ft.
  - *Session 4.* AUR607Y, an ATR 72 the look-ahead had held at 10,000 ft, was released to 3,000 ft with an expedited descent and came down at 1,400 ft/min beside VLG6VX, about 3 NM to its west and descending at 600 ft/min on a parallel heading: 2.8 NM and 868 ft.
  - The two gaps inside the minimum are on final, both between medium aircraft with a 3 NM minimum: EZY94CF 2.64 NM behind EZY78JL at its landing (session 24), and EFW5JJ 2.99 NM behind EZY35GT (session 35). In both the aircraft ahead slowed to its approach speed early, while the one behind was still at 160 to 170 kt with 4 to 6 NM to go. Both stayed above the 2.5 NM allowed on final, so neither was a loss of separation; but they are what planning half a mile closer costs on final, with no more room for how each pilot slows.

`margin_nm` is now on main (cef5242). It is a planner option, off unless asked for; shadow mode will use it once these results have been seen.

### Stopping a descent where it is (22 November)

All six losses traced with early release and half a mile were an aircraft descending past another near the stacks, and the look-ahead had no way to stop a descent part-way. A new move, `level_off`, does that for an aircraft on its downwind: it stops it at the level it is passing (the next thousand feet above its cleared level). It is kept only while the aircraft could still get down on its longest downwind with half a mile to spare, assuming an expedited descent above 6,000 ft, and its downwind is lengthened while it is level. Like an early release, it is judged over 15 minutes of copies. On the 48 training sessions, with everything else as in `train48_sim4_margin` (`runs/lookahead/train48_sim4_leveloff`):

| | Minutes per arrival | Landed | Losses of separation (at stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Without `level_off` | 19.17 | 753 | 3 (0) | 0 | 2 | 0 |
| With it | 19.23 | 753 | 4 (1) | 1 | 1 | 1 |

- **Not better, so not merged.** It was 0.06 minutes per arrival slower (0.07 quicker to 0.17 slower), quicker in 6 sessions and slower in 20. It had one more loss of separation (2 fewer to 4 more), one more go-around (0 to 3 more) and one fewer gap inside the minimum, all within chance. The look-ahead used the move 48 times. It took away session 4's loss, but sessions 12 and 29 kept theirs, and two new losses, a go-around and a wake infringement came with it. The bar for merging was fewer losses and no worse elsewhere, so the move stays on its own branch (`level-off`).
- **Traced.** Re-flown, each session came out as in the run.
  - *Session 35: the move caused the loss.* EZY93NG, on a straight-in path from the south-east, was descending through about 7,200 ft towards 6,000 ft. It was stopped at 7,000 ft, the level at which EZY59QB was holding at TIMBA about 7 NM away. As the holder turned in its pattern, they met at 2.9 NM and the same level. The move picks its level from the aircraft's own height and doesn't look at who is at that level nearby. The 15 minutes of copies that judged it didn't foresee the holder's turn.
  - *Session 43: the move helped cause the go-around.* EZY92KJ was stopped at 6,000 ft on its downwind for three minutes. While it was level, the look-ahead also put it 1,000 ft higher for a time and lengthened its path twice. After release it descended at about 550 ft/min, joined the localiser 6.5 NM out still more than 1,000 ft above the glide path, and was unstable at 1,000 ft. At 6,000 ft no expedited descent was assumed, so the half-mile allowance was all there was for a slow-descending pilot.
  - *Session 24: not the move itself.* VLG46TQ, released from WILLO at 7,000 ft, had its descent blocked by the safety check while EZY94CF passed 1,000 ft below it at 240 kt. EZY94CF was then cleared down, and VLG46TQ was cleared down 20 seconds later. EZY94CF came down at 600 ft/min and VLG46TQ at 1,170 ft/min, and they lost separation at 0.7 NM and 884 ft. Neither had been levelled off; the session had gone differently earlier on. It is the kind of loss where two aircraft close sideways lose their height difference, like session 28's. A safety check using each aircraft's seen descent rate would have known EZY94CF had barely started down.
  - *Session 7: not the move itself.* ICE6H, a Boeing 757, joined the localiser 3.7 NM behind BAW25K, a Boeing 777, about 16 NM out. RECAT-EU, in force at Gatwick that day, needs 4 NM between them. The gap opened to 4.15 NM by the time the 777 landed, so the landing spacing was not inside the minimum and the scoring at the runway did not count it. Neither aircraft had been levelled off. In the run without the move, the 777 had been sent straight in about 7 minutes earlier.
- **What it would need.** Before it is tried again, two things would need to change. The level it stops at must be clear of holders and other traffic nearby. The room it leaves must allow for slow descents below 6,000 ft. On these sessions the losses it targets are 3 or 4 in 753 arrivals.

### The test with the planner changes of 21 and 22 November

**The 120 test sessions** (1,785 arrivals) with everything in the 20 November test plus the planner changes found on training hours since: the `holders` stack check, `final_room`, releasing at `first_near` and planning half a mile over the minimum (`margin_nm` 0.5), the look-ahead with the stack moves on top, every aircraft counted ([`runs/lookahead/test120_sim4_margin.json`](../runs/lookahead/test120_sim4_margin.json)):

| | Minutes per arrival | Landed | Losses of separation (away from the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Look-ahead with the 21 and 22 November changes | **19.8** | 1,785 | 11 (6) | **5** | 2 | 0 |
| The planner under it, alone | 20.1 | 1,779 | 172 (98) | 64 | 84 | 8 |
| Real controllers | 17.8 | 1,776 | 4 (4) | 14 | 0 | 0 |
| *20 November:* look-ahead | 20.5 | 1,783 | 8 (3) | 12 | 1 | 0 |
| *20 November:* the planner under it, alone | 21.7 | 1,755 | 152 (53) | 26 | 20 | 2 |

- **Against the 20 November test** it is 0.71 minutes per arrival quicker (0.43 to 0.99, beyond chance), quicker in 81 of the 116 sessions with arrivals and slower in 27. Its go-arounds fell from 12 to 5 (19 fewer to 3 more) and its losses of separation rose from 8 to 11 (5 fewer to 11 more), both within chance. All 3 extra losses are away from the stacks (6 against 3); at the stacks it had 5, as before. It had 2 gaps inside the minimum against 1 and no wake infringements.
- **Against the real controllers** the gap is now 2.0 minutes per arrival (0.9 to 3.0), against 2.7 on 20 November; it was quicker than them in 20 sessions and slower in 95. Its 11 losses of separation against their 4 are within chance, just (1 fewer to 16 more), and its 5 go-arounds against their 14 are within chance too (21 fewer to 1 more).
- **The planner alone is quicker but much less safe on its own.** Planning half a mile closer made it 1.6 minutes per arrival quicker than on 20 November, but it had 98 losses away from the stacks against 53, 64 go-arounds against 26 and 84 gaps inside the minimum against 20, as on training hours. The look-ahead on top takes away 161 of its 172 losses of separation and 59 of its 64 go-arounds (both beyond chance) and is 0.32 minutes per arrival quicker again (0.75 quicker to 0.12 slower, within chance). So with these settings the look-ahead is what keeps the spacing, not a refinement on top of a planner that is safe without it. It released aircraft early from a stack 96 times (157 on 20 November), took 16 off a stack above the lowest (22) and brought 74 straight in (101).

**By traffic level** (minutes per arrival, each session weighted by its arrivals):

| Arrivals in the session | Sessions | Look-ahead | 20 November | Planner alone | Real controllers | Gap to the real controllers |
| --- | --- | --- | --- | --- | --- | --- |
| 1 to 6 | 15 | 16.08 | 16.46 | 16.13 | 13.47 | 2.6 |
| 7 to 12 | 20 | 18.52 | 18.79 | 18.24 | 15.88 | 2.6 |
| 13 to 18 | 41 | 18.88 | 19.39 | 19.10 | 16.34 | 2.5 |
| 19 or more | 40 | 20.95 | 21.93 | 21.50 | 19.46 | 1.5 |

Most of the time gained is in the busiest hours, where closer spacing matters most: the gap there fell from 2.5 to 1.5 minutes per arrival. In the quieter hours it is still about 2.6, much as before, so what is left there is still how each aircraft is flown from handover to the runway.

**The losses of separation:** 5 at the stacks (sessions 7, 32, 72, 74 and 89) and 6 away from them (sessions 16, 49 twice, 91, 107 and 114); by traffic level, 0, 1, 3 and 7 against the real controllers' 0, 0, 1 and 3. **The go-arounds:** sessions 1, 8, 9, 54 and 107. **The gaps inside the minimum:** sessions 9 and 15. Each was flown again exactly as in the test and traced, for diagnosis only (nothing is tuned on these hours), and each came out as in the test. Sorted by how they happened:

- **Most of the losses: a quicker descent from above onto a slower one below (6 of the 11).** In each, two aircraft close sideways were both descending, the upper one faster, and the safety check took the lower one to be coming down at the typical rate for its height, or its expedited rate, when it was coming down more slowly:
  - *Session 91.* CCA851, an Airbus A350 released from TIMBA to 3,000 ft with an expedited descent, came down at only 750 to 950 ft/min. CSN5093, a Boeing 787 handed over behind it, was stopped by the look-ahead at 9,000 ft, 0.7 NM from it and 1,650 ft above, then cleared down with an expedited descent on a parallel heading and came down at 1,850 ft/min: 2.4 NM and 871 ft.
  - *Session 114.* VLG20RC, released from TIMBA, came down at about 760 ft/min. LAV8142, released early on its way in and converging from the west, was cleared down once the check had blocked it for 20 seconds, and came down at about 1,200 ft/min: 2.7 NM and 885 ft.
  - *Session 49, twice.* EJU71LP was released from TIMBA 40 seconds after entering the hold, 1.2 NM from EZY38QT and 1,450 ft above it, onto the same way in. The two flew north side by side, the upper at about 1,000 ft/min and the lower at about 800: 2.5 NM and 893 ft, and again at 2.9 NM and 564 ft as they turned towards final.
  - *Session 74, at a stack.* EZY93HL, holding at TIMBA, came down from FL120 at about 930 ft/min. EZY83ZL, handed over 2 minutes before and on its way to the same stack, was cleared down above it and came down at about 2,100 ft/min: 2.7 NM and 826 ft.
  - *Session 89, at a stack.* RYR46EW, released from WILLO with an expedited descent, came down at only 800 to 880 ft/min, and its right turn out of the stack swung it south towards it. EZY65GK, cleared down above it 20 seconds after the check had blocked that, came down at 1,560 ft/min: 2.6 NM and 898 ft.

  Starting each aircraft from the rate it is seen descending at (the `seen-rates` branch, 21 November) made no difference to the planner alone, where these convergences are a small share of many losses. With the look-ahead on top they are now most of what is left.
- **A holding aircraft's movement not foreseen (2, at stacks).** The safety check's model keeps a holding aircraft at its fix.
  - *Session 7.* The look-ahead had kept VLG7654 up at FL110 on its way to WILLO, above EFW47C holding there, then took it off the stack from above (heading 065, 3,000 ft, expedited), clear of the fix. It came down at over 2,000 ft/min, and EFW47C's turn in the hold took it 4 NM towards that path: 2.6 NM and 837 ft.
  - *Session 72.* EZY62HR, coming down slowly in the WILLO hold, was released while still within 1,000 ft of EZY93YK holding above it. Its left turn out of the hold went through north, towards EZY93YK: 2.4 NM and 869 ft. The check counts two aircraft holding in the same stack as one above the other; with less than 1,000 ft already between them, no turn could bring a loss sooner, so none could be blocked.
- **A stack level changed back and forth (session 32, and session 74 above).** The look-ahead climbed TSC122 to FL80 on its way to WILLO, and two minutes later took that back, at no gain. The planner sent TSC122 down to FL70, and 5 seconds later the look-ahead stopped it again, so it climbed back to FL80, head-on to UBT54W. UBT54W, a Boeing 787 brought straight in, was descending through that level: 2.8 NM and 797 ft. In session 74 the look-ahead held EZY93HL at another level and took it back five times in 18 minutes. A move is taken back whenever that scores no worse in the copies; it needs no gain.
- **Released onto the aircraft ahead (2).**
  - *Session 16.* EZY68PA was released early from WILLO to 6,000 ft, 2.3 NM behind EFW97U, which was level at 6,000 ft at 250 kt and pulling away. The gap reached 3 NM about 20 seconds too late: 2.8 NM and 892 ft.
  - *Session 107 (runway 08R): the ILS clearance isn't checked.* EZY47MP was released early from WILLO almost on top of EZY48PQ, 0.5 to 2.7 NM from it and 1,000 ft above, and the check blocked its descent for three minutes. Both turned onto base together, 1.3 NM apart, EZY47MP still 1,000 ft above. It was then cleared for the ILS, which the safety check doesn't review. It caught the localiser 13 NM out and came down the glide path onto EZY48PQ, 1.3 NM ahead at 3,000 ft: 1.3 NM and 883 ft. Then it went around, too close to the aircraft ahead.
- **Four of the five go-arounds: a turn onto the intercept from the wrong side (sessions 1, 8, 9 and 54).** Each aircraft passed the threshold without landing, having caught the localiser only 1.5 to 2.6 NM out at 3,000 ft. Session 8, flown again with the planner's workings logged: EZY81HB, from the north-west, was sent across the airport to the end of its downwind on the south side, and came at it from inside the downwind at 230 kt true airspeed. The planner starts each turn early, by r·tan(turn/2), so the aircraft rolls out on the new leg. For its 145° turn onto base that was 5.6 NM, longer than the base leg itself (4.6 NM). So it was turned onto base 5.5 NM short of the corner, and the safety check blocked that heading. 5 seconds later, already inside the turn distance for the next point (2.9 NM from it, against 3.5), it was given the intercept heading: a 180° turn from where it was heading. It turned the short way, away from the final, and joined 2 NM out. Sessions 1, 9 and 54 show the same two instructions 5 seconds apart.
  - *A cap on the early start, tried on training hours* (the `turn-lead` branch, the planner alone on 96 sessions, seed 2027). Starting a turn no earlier than half the leg it turns onto took away every late join (4 to none) and both go-arounds from one. But it had 37 more losses of separation (15 to 63 more) and 17 more go-arounds (4 to 30 more), both beyond chance, and was 0.44 minutes per arrival slower (0.21 to 0.71), even with only turns over 120° capped. Every north-west arrival reaches the end of its downwind from inside it, at 125° to 132°, and cutting that corner early is how they are normally flown. Capping it lengthens all of their paths and puts them behind their slots. Not merged: what it needs is a path for an aircraft starting inside its downwind, or a check of where it would join before it is cleared onto the intercept.
- **The two gaps inside the minimum, both just inside it, behind a small Embraer.** TAP34A, an E190 (session 9) and an E195 (session 15), slowed to its approach speed early, at about 125 kt with 3 to 4 NM to go. The medium jet behind it (TAP1328, an A320; NSZ2766, a 737 MAX 8) was still at 158 to 170 kt. Both landed 2.95 and 2.98 NM behind, against a planned 3.5 and a minimum of 3. Both stayed above the 2.5 NM allowed on final, so neither was a loss of separation. They are the same kind as the two traced on training hours with half a mile: what planning half a mile closer costs when the aircraft ahead slows early.

**Next, on training hours only.** In order of how much of what is left each could take away:

1. **Seen descent rates in the safety check, with the look-ahead on top** (6 of the 11 losses): the `seen-rates` branch on the 48 training sessions, against `train48_sim4_margin`.
2. **A move taken back only with a gain** (sessions 32 and 74): the look-ahead takes a stack level back only when that scores better by MIN_GAIN, as when it is made.
3. **Holding aircraft moving in the check's model** (sessions 7 and 72): a holder anywhere on its racetrack, and a turn out of a stack not let through just because the stack is already less than 1,000 ft apart.
4. **The ILS clearance reviewed by the safety check** (session 107), as headings and levels are.
5. **A path for an aircraft starting inside its downwind** (4 of the 5 go-arounds), replacing the early corner cut.

### Seen descent rates with the look-ahead (24 November)

**The 48 training sessions** (753 arrivals) flown as `train48_sim4_margin`, with the safety check starting each aircraft seen descending at the rate it is seen at (the `seen-rates` branch; [`runs/lookahead/train48_sim4_seen.json`](../runs/lookahead/train48_sim4_seen.json)):

| | Minutes per arrival | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, safety check with seen rates | 19.2 | 753 | 4 | 0 | 2 |
| Look-ahead, as `train48_sim4_margin` | 19.2 | 753 | 3 | 0 | 2 |

**One more loss of separation and nothing better, so not merged.** Sessions 4, 12 and 29 kept their losses, and session 43 gained one. Both sessions were flown again with seen rates and traced:

- *Session 43: a different path, and an ILS clearance nobody checked.* The two runs part about 20 minutes in, when the look-ahead first chooses differently. On this path EZY92KJ and VLG6305, both from WILLO, came along the downwind 3 to 4 NM apart and turned left onto final for 26L together. VLG6305 was cleared for the ILS first and caught the localiser 16.8 NM out. EZY92KJ, on the inside of the turn, was cleared 25 seconds later, crossed the final heading south-west and caught it 13.9 NM out, about 2 NM ahead of VLG6305 and 1,000 ft below. Both were descending to their cleared levels, the one behind slightly quicker (613 against 554 ft/min): 2.0 NM and 897 ft. The safety check doesn't review an ILS clearance or a speed, so nothing in it was checked. It is the same kind as test session 107; the `ils-check` run below tests exactly this.
- *Session 4: a holder released is checked as if it stays at its fix.* AUR607Y, an ATR 72, was held by the look-ahead at FL90 in the WILLO hold. VLG6VX, released from TIMBA to 3,000 ft with an expedited descent, passed just north of WILLO heading west, coming down at only 600 to 700 ft/min, below the slowest tenth of expedited descents. With VLG6VX 3.1 NM away and 1,300 ft below, the look-ahead took back AUR607Y's hold at no gain (0.0), and the planner turned it out of the hold onto a heading of 280, the same way, and sent it down to 3,000 ft. It came down at 1,100 to 1,180 ft/min: 2.2 NM and 875 ft, 66 seconds later and well inside the check's two minutes. The check let both instructions through because its model keeps an aircraft shown as holding at its fix, and AUR607Y still showed as holding until its pilot turned. So the descent was judged as if AUR607Y would come down where it was, 3 NM from VLG6VX's path, not on a heading towards it. Checked flying the heading it had been given, the descent is blocked with seen rates (2.2 NM and 994 ft in about 60 seconds), though still let through with the typical pilot's rates.

**So the check needs to fly a released holder on its heading, as well as starting from seen rates.** Built on the `leaving-hold` branch, on top of `seen-rates`: in the model of how aircraft respond, a heading takes an aircraft out of its hold, and the check remembers holders it has let be turned out until they no longer show as holding. A first idea, a more cautious check (the aircraft told to descend at a quick rate, the one near it kept at its seen rate), was dropped: with the holder flown on its heading, seen rates alone block session 4's descent.

**Taking a move back only with a gain won't work as written** (item 2 above). In `train48_sim4_margin`, 93% of the stack holds the look-ahead took back had a gain under 1 (median 0.17), so requiring MIN_GAIN would keep nearly every hold to the end. But 48 of the 150 were held again within 3 minutes, so the back and forth is real. It needs another design, such as a hold kept for some minimum time once made.

**Next, on training hours only.**

1. **The ILS clearance reviewed by the safety check** (session 43 here, test session 107): stopped after 16 sessions, not merged ([below](#the-ils-clearance-reviewed-by-the-safety-check-24-november)).
2. **A released holder flown on its heading, with seen rates** (session 4 here): the `leaving-hold` branch, running now (`train48_sim4_leave`).
3. **Holding aircraft moving in the check's model** (test sessions 7 and 72).
4. **The back and forth at the stacks** (test sessions 32 and 74), with a new design.
5. **A path for an aircraft starting inside its downwind** (4 of the 5 test go-arounds).

### The ILS clearance reviewed by the safety check (24 November)

**Stopped after 16 of the 48 training sessions, because it could no longer win.** With the safety check also reviewing ILS clearances (the `ils-check` branch, `--safety model+ils`), the first 16 sessions ([`runs/lookahead/train48_sim4_ils_first16.csv`](../runs/lookahead/train48_sim4_ils_first16.csv)) against the same 16 of `train48_sim4_margin`:

| | Minutes per arrival | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, check reviews ILS clearances | 19.7 | 262 | 3 | 1 | 0 |
| Look-ahead, as `train48_sim4_margin` | 19.5 | 262 | 2 | 0 | 0 |
| Competitor, check reviews ILS clearances | 20.2 | 262 | 33 | 15 | 12 |
| Competitor, as `train48_sim4_margin` | 20.2 | 262 | 35 | 15 | 12 |

Three losses of separation already match all 48 sessions of `train48_sim4_margin` (sessions 4, 12 and 29), so the run could not end with fewer, and it was stopped to start the `leaving-hold` run 6 hours sooner. Not merged. Sessions 4 and 12 kept their losses; session 3 gained a loss and a go-around. The competitor (the planner flying alone) lost 2 fewer, a small help but not what the change was for.

- *Session 3: a clearance that takes effect after the check has stopped looking.* Flown again and traced, no ILS clearance for either aircraft was blocked: the runs took different paths, as the look-ahead flies its copies with the same check, so its choices change too. On this path EZY47DT and EJU92DV, both A319s sent to WILLO, were brought round east of the airport close together. EZY47DT, at 5,000 ft heading east, was given an almost U-turn onto its intercept heading (285) and cleared for the ILS. Turning through north it crossed the final approach line too steeply to catch it and was brought round again by the planner, still cleared, so it caught the localiser and glide path on its way back, 13.4 NM out, 160 seconds after its clearance. The check looks 2 minutes ahead, so the descent at capture was beyond it when the clearance was reviewed. Later headings were checked, but the clearance stood whatever heading was given, so none of them brought the descent sooner and none was blocked. Caught from above, EZY47DT came down at about 1,400 ft/min towards EJU92DV, at 4,000 ft and turning in behind it: 2.7 NM and 862 ft. EJU92DV caught the localiser behind it, 14.4 NM out, and went around, too close to the aircraft ahead.

**So reviewing a clearance when it is given is not enough.** Session 3 here, session 43 of `train48_sim4_seen` and test session 107 are the same kind: the higher of two aircraft turning onto final together catches the glide path and comes down onto the lower. A clearance needs either to be given only when the aircraft will catch the localiser within the check's 2 minutes, or to be reviewed again before it does, with a way to take it back (keep the aircraft at its level).

**Next, on training hours only.**

1. **A released holder flown on its heading, with seen rates** (session 4 of `train48_sim4_seen`): 5 losses against 3, not merged ([below](#a-released-holder-flown-on-its-heading-24-november)).
2. **ILS clearances given or reviewed nearer the capture** (session 3 here, session 43 of `train48_sim4_seen`, test session 107). First, what happens when an aircraft goes through the localiser: the same safety as before, and merged ([below](#turning-an-aircraft-back-onto-the-localiser-25-november)). As a real controller would, the planner turns it straight back onto the localiser from the north side at 30° once it is 0.3 NM through, keeping its clearance (`overshoot` "rejoin"). Arrivals are brought onto final from the south, because the departure routes are to the north, so the overshoot is to the north on either runway. It does this only if the aircraft would still catch the localiser at least 6 NM out, no more than 300 ft above the glide path, and land at least the spacing minimum ahead of the aircraft behind. Otherwise, or if it misses again or the safety check blocks the turn back, it is brought round on its downwind as before, now with its approach clearance cancelled (`cancel_missed`, a new instruction in the simulator), so it is cleared again only on its new intercept heading.
3. **Holding aircraft moving in the check's model** (test sessions 7 and 72).
4. **The back and forth at the stacks** (test sessions 32 and 74), with a new design.
5. **A path for an aircraft starting inside its downwind** (4 of the 5 test go-arounds).

### A released holder flown on its heading (24 November)

**The 48 training sessions** flown as `train48_sim4_margin`, with the safety check starting from seen descent rates and flying a holder that has been given a heading on that heading, though it still shows as holding (the `leaving-hold` branch, `--safety seen`; [`runs/lookahead/train48_sim4_leave.json`](../runs/lookahead/train48_sim4_leave.json)):

| | Minutes per arrival | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, check flies a released holder on its heading, seen rates | 19.2 | 753 | 5 | 0 | 1 |
| Look-ahead, seen rates only (`train48_sim4_seen`) | 19.2 | 753 | 4 | 0 | 2 |
| Look-ahead, as `train48_sim4_margin` | 19.2 | 753 | 3 | 0 | 2 |
| Competitor, check flies a released holder on its heading, seen rates | 20.1 | 751 | 80 | 35 | 48 |
| Competitor, as `train48_sim4_margin` | 20.1 | 751 | 95 | 38 | 37 |

**Two more losses of separation, so not merged.** Session 4's loss, the one the change was for, is gone, and so are the close landing gaps in sessions 24 and 35; session 43 has a new one. Sessions 12 and 29 kept their losses, as in every run since `train48_sim4_margin`. Session 43 has a loss, as with seen rates alone, and sessions 10 and 31 gained one each. The competitor, the planner flying alone under the same check, lost 15 fewer, with 11 more close landing gaps; both are within chance on 48 sessions.

**Three safety-check changes in a row have each fixed the loss they were for and gained others** (seen rates, ILS clearances, and this one). In the two traced before (session 43 with seen rates, session 3 with ILS clearances), the new loss came from a different path, not from the change itself: the look-ahead flies its copies with the same check, so its choices differ from early on. With 3 to 5 losses in 48 sessions, one or two either way is within chance, so these runs can show a change is not clearly better but not that it is worse. Sessions 10 and 31 were flown again and traced, and both are the commonest kind in the test: a quicker descent from above onto a slower one below.

- *Session 31: the change at work, then a different path.* EZY32AB and EZY31FC, an A320 and an A319, both held at TIMBA. EZY32AB was released first and came down at 618 ft/min, slower than about nine in ten real arrivals at that height. When the look-ahead released EZY31FC, the check, now flying it on its heading, blocked its descent to 3,000 ft (1.4 NM and 933 ft in about 105 s), the change doing its job, and it was sent to 6,000 ft instead. On the downwind EZY31FC was 2.4 NM behind and beside EZY32AB and 1,600 ft above it when the planner sent it down to 3,000 ft. It came down at about 1,050 ft/min, a typical rate: 2.7 NM and 871 ft, 113 seconds later. The check let the descent through, taking EZY32AB's slow rate to ease back towards the typical one, as real arrivals' rates do; the simulated pilot kept it. The look-ahead's copies saw no trouble 5 seconds later, because each copy draws EZY32AB's crew afresh from the whole spread, so in most copies it came down at a typical rate. They saw it a minute later and stopped EZY31FC at 4,000 ft, too late.
- *Session 10: a late arrival released down through the downwind's level.* EZY96LY was handed over only 18 NM south at FL150, held at WILLO and released down to 3,000 ft, coming down at 1,100 to 1,350 ft/min. EZY35GL, on the downwind at 6,000 ft 5 NM to the north, was sent down to 3,000 ft as the two converged, and came down at 610 ft/min, again slower than about nine in ten: 2.8 NM and 759 ft, 53 seconds later.

**What the look-ahead knows about each crew.** A controller sees each aircraft's vertical speed on radar, and on these two sessions the crew below was seen coming down slowly for minutes. The look-ahead's copies ignore that: every pilot is drawn again from the whole spread at every look. So the next change is to let the copies start each crew seen descending at the rate it is seen at, easing back to a fresh draw over about two minutes as real arrivals' rates do (the measured 120 s; the safety check's seen rates use the same model). Built on the `seen-copies` branch (`--seen-copies`): 4 losses of separation against 3, not merged ([below](#copies-that-start-each-crew-at-its-seen-descent-rate-25-november)).

**The simulated pilots were too steady** (measured 25 November). Each simulated pilot keeps its place in the spread of descent rates for the whole flight. Real crews don't. On 12 training days (5,965 real descents of 2 minutes or more), measured from the height lost over one-minute windows, the correlation of a crew's place between windows 1, 2, 4 and 6 minutes apart is 0.52, 0.24, 0.10 and 0.12, where a simulated pilot's is 1. Of the slowest fifth, 54% are still in the slowest fifth a minute later, 39% two minutes later and 30% after four, against 20% by chance. A place that drifts back to the middle with a time constant of about 50 seconds, plus a lasting part of 7% of the spread for the crew's own habit, fits all six correlations within 0.02 (`python -m approach.data.response --drift 12`). So the simulator has made slow descenders far more lasting than real ones, and with them the commonest loss of separation left, a quicker descent from above onto a slow one below. Drifting pilots are built on the `pilot-drift` branch (`pilots="drifting"`, `--pilots drifting`): each starts where it is drawn now, the other draws are unchanged, and its place then drifts as measured. The planner alone on the 48 training sessions, with the planner of `train48_sim4_rejoin`: 88 losses of separation against 92, 39 go-arounds against 36, 60 close landing gaps against 36, and 19.5 minutes per arrival against 20.1, quicker in 33 of the 48 sessions. With the look-ahead (`train48_sim5_drift`): 2 losses of separation against 3 and 18.5 minutes per arrival against 19.3, and merged ([below](#drifting-pilots-with-the-look-ahead-25-november)). The 120 test sessions are being flown again with them (`test120_sim5_drift`). If it holds up, drifting pilots become the simulator's standard and the 120 test sessions are flown again with them.

### Turning an aircraft back onto the localiser (25 November)

**The 48 training sessions** flown as `train48_sim4_margin`, with the planner turning an aircraft that goes through the final approach line back onto it from the north side, or bringing it round with its approach clearance cancelled (the `cancel-missed` branch, planner options `overshoot` "rejoin" and `cancel_missed`; [`runs/lookahead/train48_sim4_rejoin.json`](../runs/lookahead/train48_sim4_rejoin.json)):

| | Minutes per arrival | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, turned back or brought round with the clearance cancelled | 19.3 | 753 | 3 | 0 | 2 |
| Look-ahead, as `train48_sim4_margin` | 19.2 | 753 | 3 | 0 | 2 |
| Competitor, turned back or brought round with the clearance cancelled | 20.0 | 751 | 92 | 36 | 36 |
| Competitor, as `train48_sim4_margin` | 20.1 | 751 | 95 | 38 | 37 |

**The same safety with the look-ahead, a little better without it, and merged.** The look-ahead kept the same three losses of separation (sessions 4, 12 and 29) and the same two close landing gaps (sessions 24 and 35). It is not better by the usual test, which asks for fewer losses, but it is how a real controller handles an overshoot, it takes away the unplanned capture behind the ILS run's session 3 loss (below), and the live hours should fly what a real controller would. So it is merged, and shadow mode now uses it.

**It is rare.** Flown again with the planner alone, 6 of the 751 arrivals went through the final approach line. Without the change, 4 of the 6 were brought round still cleared and caught the localiser on their way round, the way session 3 of the ILS run lost separation. With it, 2 were turned straight back onto it and 4 were brought round with their clearance cancelled, and none caught it by surprise. Sessions 9 and 43 each had 2 fewer losses of separation, and session 41 one more.

**Session 17: one straight-in judged differently.** With the look-ahead, only 6 sessions came out differently, and session 17 accounts for almost all of the 0.16 extra minutes per arrival: 27.6 minutes per arrival against 24.1. No aircraft went through the localiser in either flight. The two flights part 21 minutes in, when the look-ahead brought WUK4UW straight in from its stack without the change and held it with the change. Re-flown to that moment, two of the three copies judging the move came out the same either way. In the third, EZS68ZE went through the localiser on its intercept. Without the change it caught it on its way round, still cleared, with no new trouble. With the change it was brought round with its clearance cancelled, lost separation twice with EZY37GX, just released from its stack, and went around. An efficiency move is made only if no copy shows new trouble, so the straight-in was not made, and nine of the arrivals after it took 6 to 20 minutes longer each.

**What this shows next.** An aircraft brought round in a busy sequence can run into the traffic behind. The look-ahead's copies now see that, where before the unplanned capture often hid it. So the next planner change for overshoots is the path an aircraft takes when it is brought round, not the turn back.

### Copies that start each crew at its seen descent rate (25 November)

**The 48 training sessions** flown as `train48_sim4_margin`, with the look-ahead's copies starting each crew seen descending at the rate it is seen at, easing back to a fresh draw over about two minutes (the `seen-copies` branch, `--seen-copies`; [`runs/lookahead/train48_sim4_seencopies.json`](../runs/lookahead/train48_sim4_seencopies.json)). The planner is the one before the turn back onto the localiser, as in `train48_sim4_margin`:

| | Minutes per arrival | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, copies start each crew at its seen rate | 19.2 | 753 | 4 | 2 | 0 |
| Look-ahead, as `train48_sim4_margin` | 19.2 | 753 | 3 | 0 | 2 |

The competitor, the planner flying alone, does not use copies and is the same in both (95 losses of separation, 38 go-arounds, 37 close landing gaps, 20.1 minutes per arrival).

**One more loss of separation and two go-arounds, so not merged.** Sessions 4 and 12 lost their losses of separation, though session 4 had a go-around instead, and the close landing gaps in sessions 24 and 35 are gone. Session 29 kept its loss, as in every run since `train48_sim4_margin`. Session 24 gained two losses (one at a stack), session 46 one, and session 36 a go-around. As in the three safety-check runs before it, the flights part early on and the new events come from different paths, and one or two either way is within chance on 48 sessions.

**What it says about the copies.** In these runs each simulated pilot keeps its place in the spread of descent rates for the whole flight, so the rate it is seen at is close to a perfect guide to how it will go on descending, much more so than for a real crew (above). Even so, knowing it made no clear difference. So the uncertainty in the copies' descents is not what the remaining losses come from. With real crews, whose rates drift back to the middle in about 50 seconds rather than two minutes, it would be worth even less. It stays on its branch. If drifting pilots become the standard, the idea can be tried again with the easing set to the measured 50 seconds.

### Drifting pilots with the look-ahead (25 November)

**The 48 training sessions** flown as `train48_sim4_rejoin`, today's planner, with drifting pilots: each crew's place in the spread of descent rates wanders as real crews' does (above; `--pilots drifting`; [`runs/lookahead/train48_sim5_drift.json`](../runs/lookahead/train48_sim5_drift.json)):

| | Minutes per arrival | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, drifting pilots | 18.5 | 753 | 2 | 0 | 4 |
| Look-ahead, steady pilots (`train48_sim4_rejoin`) | 19.3 | 753 | 3 | 0 | 2 |
| Competitor, drifting pilots | 19.5 | 751 | 88 | 39 | 60 |
| Competitor, steady pilots | 20.1 | 751 | 92 | 36 | 36 |

**A change to the simulator, not the controller.** It does not make the AI better. It makes the practice world closer to the real one, measured from real tracks, so the results above are not a contest. With the look-ahead, sessions 4, 12 and 29, which have lost separation in every run since `train48_sim4_margin`, had none, and sessions 13 and 21 had one each (21's at a stack). The close landing gaps moved from sessions 24 and 35 to 25, 28, 36 and 43. In 36 and 43 the gap was also inside the wake turbulence spacing. Arrivals were quicker in 37 of the 48 sessions and slower in 10, by 0.8 minutes per arrival on average and by up to 4.1 in one session. The planner flying alone gained 0.6 minutes, so most of the time comes from the world, not from the look-ahead's choices. A slow descender no longer stays slow for the whole approach, and the arrivals behind it wait less.

**Close landing gaps are up**, a lot with the planner alone (60 against 36) and a little with the look-ahead (4 against 2). A crew whose rate changes reaches the final approach earlier or later than planned, and the planner's spacing does not allow for that yet. That is the next thing to look at.

**Merged, as an option** (`pilots="drifting"`; the default is unchanged, so earlier results can be repeated). Shadow mode now flies drifting pilots, and the 120 test sessions are being flown again with them and today's planner (`test120_sim5_drift`). The third live hour was waiting for an adsb.lol key: without one, the feed allows 500 requests a day for each internet address, and this machine shares its address. It was flown that evening from adsb.fi's feed instead ([below](#the-third-live-hour-25-november)).

### The third live hour (25 November)

The look-ahead flew the real Gatwick arrivals of a third hour, 17:09 to 18:09 UTC, with today's settings: drifting pilots, the turn back onto the localiser after an overshoot, and the approach cancelled when it can't be ([`runs/shadow/2026-11-25T1708`](../runs/shadow/2026-11-25T1708/)). Gatwick was landing on runway 08R, towards the east, the first live hour on that end. The forecast was the GFS 12Z run for 17:00. The practice runs were paused for the hour, and the AI was never more than 14 seconds behind the clock.

The hour was recorded from [adsb.fi](https://adsb.fi)'s open data feed rather than adsb.lol's. adsb.lol's keyless allowance, 500 requests a day for each internet address, was used up on this machine's shared address. adsb.fi serves the same fields without a key, one request a second, for personal, non-commercial use ([its terms](https://github.com/adsbfi/opendata)); `python -m approach.live.feed --source adsbfi` records from it. Its terms don't allow its data to be relicensed, so the files that hold its positions (the spotter's judgements, the real controllers' session and the radar replay) are kept locally. The AI's session, the summary and the aircraft-by-aircraft comparison are in the run folder.

| | AI | Real controllers |
| --- | --- | --- |
| Arrivals handed over in the hour | 10 | 11 |
| Landed | 10 | 11 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival, handover to landing (the 10 both flew) | 17.84 | 15.31 |
| Track miles per arrival | 66 | 61 (all 11) |
| Aircraft held in a stack | 3, for under a minute each | 0 |

The gap is 2.5 minutes per arrival, against 2.8 on the second live hour and 5.5 on the first.

- **Spotting.** Of the 170 aircraft that entered the handover region, the spotter called 10 Gatwick arrivals, all of them real. It missed one: RYR956, a Ryanair 737 that took off from Stansted at about 17:43 and flew straight to Gatwick, probably to position for a later flight. It entered the region 40 NM north-east, climbing through 6,200 ft, and the spotter judged it 16% likely to be a Gatwick arrival. Its real crew took 24.0 minutes from there to landing.
- **Where the 2.5 minutes went.** Two arrivals from the south-west account for 17.2 of the 25.3 extra minutes: AUR8LG, an ATR 72 turboprop, took 22.5 minutes against the real 13.0, and EZY53NC took 19.1 against 11.4. Landing on 08R, the final approach comes in from the west. The real controllers flew both straight north-east from handover, 40 NM south-west, onto the final 10 to 13 NM out: about 41 track miles each. The planner sends every arrival from the south-west to its stack, WILLO, 10 NM south of the airport. From there it turned them west on a downwind and back round onto the final, and held each at WILLO for under a minute on the way. The straight-in path doesn't take them, because it is only for arrivals within 8 NM of the extended centreline, and these were about 22 NM south of it. Real controllers' short cut is a path straight to a base leg from the approach side of the airport, and that is the next thing to try, on the training hours that land on 08R.
- **The other eight.** Arrivals from the south-east flew much the same path as the real ones, west along the south of the airport and onto a base west of it, and took 0.7 to 2.5 minutes longer. Two were quicker: EZY9096 from the north-west by 0.3 minutes and RYR81UL by 1.6.

### The planner's seen descent rate fading, with the look-ahead (25 November)

The planner works out how long an aircraft needs to get down from the median descent rate for its height, scaled by how fast the crew is seen descending, and until now it kept that scale for the whole way down. Real crews' rates fade back towards the middle within a minute or two ([above](#drifting-pilots-with-the-look-ahead-25-november)), so with the option `seen_rate="fading"` (branch `planner-fade`) the scale fades the same way, keeping only the part that lasts. Flying alone on the 48 training sessions with drifting pilots, the planner did better with it on every count. The same 48 sessions flown as `train48_sim5_drift` with the look-ahead and the option ([`runs/lookahead/train48_sim5_fade.json`](../runs/lookahead/train48_sim5_fade.json)):

| | Minutes per arrival | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, seen rate fading | 18.1 | 753 | 2 | 2 | 2 |
| Look-ahead, as `train48_sim5_drift` | 18.5 | 753 | 2 | 0 | 4 |
| Competitor, seen rate fading | 19.0 | 751 | 83 | 34 | 44 |
| Competitor, as `train48_sim5_drift` | 19.5 | 751 | 88 | 39 | 60 |

**Level on losses of separation and two more go-arounds, so not merged.** The losses moved: session 21's is gone and session 11 has one. The go-arounds were in sessions 3 and 29. The close landing gaps in sessions 25, 28, 36 and 43 are gone and sessions 15 and 20 have one each; 15's was also inside the wake turbulence spacing, so there was one such gap against two. Arrivals were quicker in 34 of the 48 sessions and slower in 12, by 0.3 minutes per arrival on average. The planner alone gained 0.5.

**What it says.** With the look-ahead watching, the planner's better estimate shows up mostly as time rather than safety: the look-ahead was already catching most of what the old estimate got wrong. Two go-arounds against none, like the moved losses, is within chance on 48 sessions, but the rule is fewer losses and no worse elsewhere. The go-arounds haven't been traced yet. The option stays on its branch, to be tried again alongside the next change. That change is a planner that plans an expedited descent on a quicker crew (`expedite_rate="p75"`): flying alone, it had 59 losses of separation against 88, and it is being flown with the look-ahead now (`train48_sim5_p75`).

### Why arrivals from the south-west aren't brought straight in, and crews that start where their real crews were (25 November)

**Combining the planner options.** The planner alone on the 48 training sessions with drifting pilots, each option on top of the quicker-crew expedite (`expedite_rate="p75"`), runway by runway (the 11 sessions landing on 08R, and the 37 on 26L):

| Planner alone | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival (08R / 26L) |
| --- | --- | --- | --- | --- |
| Today's planner | 88 | 39 | 60 | 18.68 (20.93 / 18.01) |
| `p75` | 59 | 37 | 45 | 18.23 (20.63 / 17.52) |
| `p75` and straight in from further off (`straight_reach="wide"`) | 71 | 45 | 45 | 18.18 (20.53 / 17.48) |
| `p75` and the seen rate fading | 74 | 35 | 51 | 18.02 (20.92 / 17.15) |
| all three | 71 | 42 | 51 | 17.89 (20.85 / 17.01) |

Neither addition helped on top of `p75`, and on 08R, where nearly all of the AI's gap to the real controllers is, none of them gained more than half a minute.

**Why the south-west arrivals still go round by WILLO.** Traced on session 14 (08R, a quiet hour): EJU72VD, an A319 handed over 37 NM south-west at FL150, was sent to WILLO, held for 40 seconds, flown west on a downwind and round onto the final: 19.6 minutes. Its real crew took 11.7, flown straight north-north-east onto the final 14 NM out. The straight-in check, with `wide`, saw the path to an 11 NM join take 351 seconds against 529 needed to get down on an expedited descent, so it refused it, and within two minutes, flying towards WILLO, the aircraft was too close for any straight-in join. The real crew had been descending at 2,112 ft/min when it was handed over and came down at 1,600 to 2,400 ft/min all the way to 6,600 ft, a fast crew throughout.

That turns out to be how real controllers choose. On the training days, 82% of the arrivals handed over at FL120 or above were already descending, at a median 1,408 ft/min. Of those handed over on the approach side more than 8 NM off the final approach line, the share brought straight in rises with the rate:

| Descent rate at handover (ft/min) | Arrivals | Brought straight in | Minutes to landing (median) |
| --- | --- | --- | --- |
| level (under 300) | 1,005 | 9% | 21 |
| 300 to 1,000 | 1,270 | 15% | 18 |
| 1,000 to 1,500 | 1,238 | 26% | 16 |
| 1,500 to 2,000 | 1,893 | 37% | 14 |
| over 2,000 | 954 | 53% | 13 |

In the simulator every arrival started level, its crew's place in the spread of descent rates drawn without regard to its real crew's, so the planner never saw what a real controller sees at handover. (The table of descent rates itself was checked as well: real crews brought straight in descend in each height band at about the rates the simulator's expedited descents are drawn from, 1,330 and 1,646 ft/min at the middle of the two upper bands against 1,286 and 1,664, and leaving the final approach out of the measurement changes the lowest band by 4 ft/min. So the table stands.)

**Crews that start where their real crews were** (`pilots="drifting_handover"`, branch `handover-descent`). A simulated crew handed over descending now starts at the place in the usual spread at its height that its real crew's rate puts it, then drifts as the others do; one handed over level is drawn exactly as before. Arrivals carry their real vertical rate at handover, in replayed hours and in shadow mode. A first version also started each such aircraft on its way down to FL70 until the controller spoke: in session 33 that brought arrivals down into the WILLO stack's holders before the planner had given them its own level (5 losses of separation, and the stack locked up). The level a real crew was cleared to before handover isn't in the data, so the aircraft now starts level, as before, and descends at its crew's rate once cleared.

The planner alone on the 48 training sessions:

| Planner alone | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival (08R / 26L) |
| --- | --- | --- | --- | --- |
| Drifting pilots | 88 | 39 | 60 | 18.68 (20.93 / 18.01) |
| Crews starting where their real crews were | 81 | 29 | 59 | 18.34 (20.57 / 17.68) |
| ... with `p75` | 81 | 40 | 53 | 18.21 (20.18 / 17.62) |

A change to the simulator, not the controller, measured from real tracks, and the planner did better or the same on every count with it (quicker in 30 sessions, slower in 15). `p75`'s large gain with drifting pilots (59 losses of separation against 88) doesn't carry over into this world (81 against 81, and 40 go-arounds against 29), so much of it was probably chance: the planner alone moves by ten or more losses of separation between runs that differ only in small ways. The look-ahead test of `p75` (`train48_sim5_p75`) is running, and the look-ahead in the new world (`train48_sim5_handover`) follows it; those decide.

### Planning an expedited descent on a quicker crew, with the look-ahead (26 November)

The same 48 training sessions as `train48_sim5_drift` (drifting pilots), with the planner option `expedite_rate="p75"`: an expedited descent not yet seen is planned on a crew quicker than three in four, and half a minute after the expedite the crew's own rate decides as before ([`runs/lookahead/train48_sim5_p75.json`](../runs/lookahead/train48_sim5_p75.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, `p75` | 17.8 (20.2 / 17.1) | 753 | 0 | 0 | 3 |
| Look-ahead, as `train48_sim5_drift` | 18.5 (20.6 / 17.8) | 753 | 2 | 0 | 4 |
| Competitor, `p75` | 18.9 (21.3 / 18.2) | 751 | 59 | 37 | 45 |
| Competitor, as `train48_sim5_drift` | 19.5 (21.6 / 18.8) | 751 | 88 | 39 | 60 |

**Fewer losses of separation and no worse elsewhere, so merged** (`b4fb1e4`), and shadow mode now plans with it. The losses in sessions 13 and 21 are gone. The close landing gaps in sessions 25, 28, 36 and 43 are gone, and sessions 17 (on 08R), 21 and 29 have one each. Session 29's gap was also inside the wake turbulence spacing as scored at the runway, against sessions 36 and 43 before, so there was one such gap against two. Measured at every moment on the final rather than at the runway, three pairs were briefly inside the wake spacing against two (sessions 3, 29 and 43, against 36 and 43). Arrivals were quicker in 34 of the 48 sessions and slower in 9, by 0.54 minutes per arrival on average, which is beyond chance (the 95% range is 0.23). Two fewer losses of separation is within chance (the range is 2.7).

**What it says.** Planning on a quicker crew lets the planner take the shorter path more often. When the crew turns out slower, it is found out half a minute into the descent and its path lengthened, and the look-ahead catches what that leaves. The real controllers on the same 48 hours, scored with the same code, took 17.7 minutes per arrival, with no losses of separation and 3 go-arounds: 18.7 on 08R and 17.3 on 26L. So on these hours the look-ahead is now within 0.1 minutes per arrival of them overall, and on 26L a little quicker. On 08R the gain was smaller (0.4 minutes per arrival, against 0.7 on 26L), and the gap there is still 1.5 minutes. These are practice hours, which the controller's settings were chosen on, so the 120 test sessions are the fair measure. The crews that start where their real crews were (`train48_sim5_handover`, with today's planner as before, compared with `train48_sim5_drift`) are being flown now. After that, the 120 test sessions are flown with whatever has been merged.

### Crews that start where their real crews were, with the look-ahead (26 November)

The same 48 training sessions as `train48_sim5_drift`, with the same planner (before `p75`), and crews that start where their real crews were at handover (`--pilots drifting_handover`, [above](#why-arrivals-from-the-south-west-arent-brought-straight-in-and-crews-that-start-where-their-real-crews-were-25-november); [`runs/lookahead/train48_sim5_handover.json`](../runs/lookahead/train48_sim5_handover.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, crews starting where their real crews were | 18.3 (20.5 / 17.6) | 753 | 7 | 4 | 1 |
| Look-ahead, drifting pilots (`train48_sim5_drift`) | 18.5 (20.6 / 17.8) | 753 | 2 | 0 | 4 |
| Competitor, crews starting where their real crews were | 19.0 (21.2 / 18.3) | 751 | 81 | 29 | 59 |
| Competitor, drifting pilots | 19.5 (21.6 / 18.8) | 751 | 88 | 39 | 60 |

**The planner alone did better in the new world and the look-ahead worse.** Session 35, a busy evening on 26L, had 3 of the look-ahead's losses of separation and 2 of its go-arounds (the planner alone had 14 losses there, against 9 with drifting pilots). Sessions 3, 6, 13 and 17 had one loss each, and sessions 21 and 29 a go-around each. Sessions 13 and 21 had a loss each before. No landing gap was inside the wake turbulence spacing as scored at the runway, against 2. Five more losses of separation is within chance on these sessions (the 95% range is 7.0, wide because so many came in one session), and four more go-arounds only just (4.7). Arrivals were 0.11 minutes quicker, also within chance (0.27).

**Is the new world closer to the real one?** It rests on a crew's rate at handover telling where it lies in the spread of descent rates for the next few minutes. That was measured on 12 training days (3,118 arrivals handed over descending; `place_of` on the handover reading against the place from the height lost over each 60 s window after it, as long as the crew was still descending), as the correlation of the two places as normal scores:

| Window after handover | 0 to 60 s | 60 to 120 s | 120 to 180 s | 180 to 240 s | 300 to 360 s |
| --- | --- | --- | --- | --- | --- |
| Real crews | 0.71 | 0.30 | 0.19 | 0.15 | 0.11 |
| Simulated crews started at the same places | 0.80 | 0.36 | 0.20 | 0.14 | 0.12 |

So the rate at handover tells about as much in the simulator as in the real tracks, a little more in the first minute (one ADS-B reading is noisier than a minute's height loss), and very little after two minutes in either.

**Merged as an option** (`a386084`), and shadow mode now uses it: in shadow mode the arrivals are real ones, and their real rates at handover are what a controller sees. Being the closer world, it is the one the look-ahead has to do well in, so its weaker result there is taken as a weakness to find, not a reason to keep the old world. The 120 test sessions will be flown in it.

**What the look-ahead doesn't know.** In its copies every crew is drawn again from the whole spread at every look, so a crew handed over coming down fast, or seen coming down slowly on radar, is flown as anyone in most copies. The `known-copies` branch (`--known-copies`) starts each crew in the copies from what a controller has seen of it: the rate it was last seen descending at on radar, or its rate at handover, moved on from there as a drifting crew's would be since (half of it gone in about 35 seconds, all but its 7% lasting part within a few minutes). The [earlier version](#copies-that-start-each-crew-at-its-seen-descent-rate-25-november), with steady pilots and a two-minute easing, made no clear difference; this one follows the measured drift. It was flown on the same 48 sessions ([below](#copies-that-start-each-crew-from-what-has-been-seen-of-it-26-november)). The look-ahead's events in the new world were flown again to see what happened in each:

- **Two aircraft on the final approach line together, kept apart by height alone** (session 6, and both of session 35's losses on final, with its two go-arounds). Two arrivals were turned onto the 26L final approach line within a minute of each other, 1,000 ft apart but less than 3 NM in trail. Once the higher one started down (onto the glide path in session 35, an expedited descent the planner gave it in session 6) the height between them went. In session 35 the aircraft behind went around both times, too close to the one ahead. In the second case the safety check saw the clash only 5 seconds ahead: the higher aircraft was cleared for the approach 2 minutes 24 seconds before it reached the glide path, beyond the check's two-minute look.
- **A climb back into traffic after an overshoot** (session 3). An aircraft overshot the final approach line, was brought round and told to climb to 6,000 ft, and climbed back into an arrival coming down behind it: the known weak spot of the path flown after an overshoot, not the crews. A planner option that keeps an aircraft brought round at or below its height (never below 3,000 ft) is on the `brought-round` branch ([flown](#keeping-an-aircraft-brought-round-at-or-below-its-height-26-november), and not merged).
- **Descents across other traffic** (sessions 13 and 17, and session 35's first loss, at 52 minutes). In session 13 two aircraft were released from the TIMBA hold at the same moment, and the one that had been holding, sent at 250 kt, came up behind and below the other, faster, as both came down to 3,000 ft; the look-ahead's last try, sending the other one lower, was below the minimum altitude and blocked. In session 17 an arrival brought straight in came down past the WILLO hold, 863 ft from an aircraft holding there at 7,000 ft. In session 35 a fast A321 heading north-east converged with an A319 heading north-west as both came down.
- **Over the runway without landing** (sessions 21 and 29). One aircraft in each reached the runway without being on the glide path and low enough to land, and went around. The trace kept no more than that for these two.

The descents across other traffic, and session 6's expedited descent, are the events that turn on how quickly crews come down, so they are the ones the `known-copies` run can be expected to help. The others need changes to the planner or the safety check.

### Copies that start each crew from what has been seen of it (26 November)

The same 48 training sessions as `train48_sim5_handover`, with the look-ahead's copies starting each crew from what a controller has seen of it (`--known-copies`, [above](#crews-that-start-where-their-real-crews-were-with-the-look-ahead-26-november); [`runs/lookahead/train48_sim5_known.json`](../runs/lookahead/train48_sim5_known.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, copies start from what has been seen | 18.34 (20.44 / 17.66) | 753 | 2 | 3 | 1 |
| Look-ahead, as `train48_sim5_handover` | 18.33 (20.51 / 17.64) | 753 | 7 | 4 | 1 |
| Competitor (the planner alone, which doesn't use copies) | 19.0 (21.2 / 18.3) | 751 | 81 | 29 | 59 |

**Fewer losses of separation and no worse elsewhere, so merged** (`6b19d35`), and shadow mode now uses it. Session 35, the busy evening, went from 3 losses of separation and 2 go-arounds to none and 1. Session 17's descent past the WILLO hold, one of the events that turned on how quickly crews come down, is gone. So are session 3's loss, though it had a go-around instead, and session 21's go-around and close landing gap. Session 29's go-around is gone too. The losses in sessions 6 (two on the final approach line kept apart by height alone) and 13 (two released from TIMBA together) are still there, and session 6 also had a go-around. Session 9 had a close landing gap. No landing gap was inside the wake turbulence spacing as scored at the runway, in either run. Measured at every moment on the final, one pair in session 29 was briefly inside it, against none. Arrivals were quicker in 19 sessions and slower in 16, and the same on average (0.01 minutes per arrival slower; the 95% range is 0.27). Five fewer losses of separation is within chance on these sessions (the range is 6.4), and one fewer go-around too (4.4). The events that went were mostly ones that turned on a crew coming down faster or slower than the copies expected, as the trace predicted.

**What it says.** With crews whose rates drift, the look-ahead does better when its copies start from what has been seen of each crew. The [earlier version](#copies-that-start-each-crew-at-its-seen-descent-rate-25-november), tried with steady pilots, made no difference, because each crew there already behaved exactly like its seen rate. The remaining events are the ones the trace put down to the planner and the safety check: two arrivals on the final approach line kept apart by height alone, and two released from a hold together. Next on the same 48 sessions, with the copies kept: an aircraft brought round after an overshoot kept at or below its height (`train48_sim5_round`), then the simulator's go-arounds fixed so that one from above 3,000 ft no longer comes down into the aircraft ahead (`train48_sim5_ga`), then the 120 test sessions.

### Keeping an aircraft brought round at or below its height (26 November)

The same 48 training sessions as `train48_sim5_known`, with the planner option `round_level="keep"`: an aircraft brought round after missing the localiser flies its downwind at or below the height it is at, never below 3,000 ft, instead of climbing back to its inbound level through the traffic behind it ([above](#crews-that-start-where-their-real-crews-were-with-the-look-ahead-26-november); [`runs/lookahead/train48_sim5_round.json`](../runs/lookahead/train48_sim5_round.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, `round_level="keep"` | 18.34 (20.44 / 17.67) | 753 | 2 | 4 | 0 |
| Look-ahead, as `train48_sim5_known` | 18.34 (20.44 / 17.66) | 753 | 2 | 3 | 1 |
| Competitor, `round_level="keep"` | 19.0 (21.2 / 18.3) | 751 | 81 | 28 | 58 |
| Competitor, as `train48_sim5_known` | 19.0 (21.2 / 18.3) | 751 | 81 | 29 | 59 |

**The same losses of separation and one more go-around, so not merged** (it stays on the `brought-round` branch). An aircraft is rarely brought round, and 45 of the 48 sessions went exactly as before. Session 9's close landing gap is gone. In session 29, measured at every moment on the final, no pair was briefly inside the wake turbulence spacing, against one before; as scored at the runway, neither run had one. Session 28 has a go-around it didn't have before, and its arrivals were a minute slower on average (17.7 minutes against 16.7). Flown again, session 28 first differed 33 minutes in, and not in anything flown: in the look-ahead's copies, some of which have an aircraft overshoot and be brought round, one choice scored a little differently, and from there the session went another way. EZY41JK was turned onto the 26L final approach line at 3,000 ft 12 NM out, was still at 170 kt 6 NM out, and was unstable at 1,000 ft, most likely too fast (the simulator allows 25 kt above the approach speed there), so it went around. Session 3, where the climb back into traffic after an overshoot was seen in `train48_sim5_handover`, went as it did in `train48_sim5_known` (a go-around, and no loss). With the planner alone, session 16 had one loss of separation fewer and session 43 one more, and there was one go-around and one close landing gap fewer. All of these are well within chance (the 95% range for go-arounds is 2.0).

**What it says.** The climb back into traffic is a real weak spot of the path after an overshoot, but on these sessions it didn't come up in a way this option changed, and what it did change were knock-on effects of the size chance gives. It is kept as an option for when a session shows the climb again. The simulator's go-arounds fixed so that one from above 3,000 ft no longer comes down into the aircraft ahead (`train48_sim5_ga`, a bug fix, so merged as standard whatever it shows) is being flown on the same 48 sessions now ([below](#go-arounds-from-above-3000-ft-no-longer-come-down-into-the-aircraft-ahead-27-november)), then the 120 test sessions.

### Go-arounds from above 3,000 ft no longer come down into the aircraft ahead (27 November)

Session 35 of the trace [above](#crews-that-start-where-their-real-crews-were-with-the-look-ahead-26-november) showed a fault in the simulator. The tower sends a follower round when it closes within 2 NM of the aircraft ahead anywhere on the final approach, and every go-around flew the published missed approach, straight ahead to 3,000 ft, whatever height it started from. So an aircraft sent round at 5,000 ft came down towards the aircraft ahead of it, which a crew sent round would never do. With the simulator option `go_arounds="no_descent"`, a go-around from above 3,000 ft levels off at the whole thousand feet at or above its height instead. Being a fix to the simulator, it is merged and used from now on (`df0dd4b`): in shadow mode, in the 120 test sessions and in every training run after this. Flown on the same 48 training sessions as `train48_sim5_known` ([`runs/lookahead/train48_sim5_ga.json`](../runs/lookahead/train48_sim5_ga.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, go-arounds that don't come down | 18.29 (20.44 / 17.61) | 753 | 2 | 3 | 1 |
| Look-ahead, as `train48_sim5_known` | 18.34 (20.44 / 17.66) | 753 | 2 | 3 | 1 |
| Competitor, either way | 19.0 (21.2 / 18.3) | 751 | 81 | 29 | 59 |

**One session changed, and only in what the look-ahead foresaw.** The planner alone flew all 48 sessions exactly as before, so none of its go-arounds was changed by the fix. The look-ahead flew 47 the same. In session 43, a morning on 26L, neither run had a go-around: the difference was in the look-ahead's copies, where an aircraft sent round from above 3,000 ft no longer came down into the one ahead. 31 minutes in, the copies no longer showed a problem that before had made the look-ahead turn AUR600A 10 degrees left, and from there the session went another way, with arrivals 1.8 minutes quicker on average (17.7 minutes against 19.5). Over the 48 sessions that is 0.05 minutes per arrival quicker, within chance (the 95% range is 0.09).

**What it says.** The fault mattered little on these sessions: it only arises when the tower sends an aircraft round high on the final, which is rare with the look-ahead. With it fixed, the look-ahead's copies no longer foresee trouble that a real crew wouldn't cause. Everything merged so far (crews that start where their real crews were, copies that start each crew from what has been seen of it, expedited descents planned on a quicker crew and this fix) is now being flown on the 120 test sessions (`test120_sim5_handover`), which are only ever reported, never tuned on ([below](#the-test-with-everything-merged-since-23-november-27-november)).

### The test with everything merged since 23 November (27 November)

**The 120 test sessions** (1,785 arrivals), flown only to report, never tuned on, with everything merged since the [last test](#the-test-with-the-planner-changes-of-21-and-22-november). In the planner: turning an aircraft back onto the localiser after an overshoot, and planning an expedited descent on a quicker crew (`expedite_rate` p75). In the look-ahead: copies that start each crew from what has been seen of it. In the simulator: crews that start where their real crews were and drift as real crews do, and go-arounds that no longer come down into the aircraft ahead ([`runs/lookahead/test120_sim5_handover.json`](../runs/lookahead/test120_sim5_handover.json)). The test with drifting pilots started on 25 November (`test120_sim5_drift`) was stopped after 9 sessions in favour of this one.

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation (away from the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Look-ahead, 27 November | **18.0** (19.4 / 17.0) | 1,785 | 5 (3) | **4** | 0 | 2 |
| The planner under it, alone | 19.3 | 1,778 | 164 (113) | 65 | 112 | 8 |
| Real controllers | 17.8 (17.4 / 18.0) | 1,776 | 4 (4) | 14 | 0 | 0 |
| *23 November:* look-ahead | 19.8 (21.2 / 18.7) | 1,785 | 11 (6) | 5 | 2 | 0 |
| *23 November:* the planner under it, alone | 20.1 | 1,779 | 172 (98) | 64 | 84 | 8 |

- **Against the 23 November test** it is 1.74 minutes per arrival quicker (1.35 to 2.12, beyond chance), quicker in 100 of the 116 sessions with arrivals and slower in 14. Its losses of separation fell from 11 to 5 (14 fewer to 2 more), 2 of them at the stacks against 5, and its go-arounds from 5 to 4 (7 fewer to 5 more), both within chance. It had no gaps inside the minimum, against 2. Measured at every moment on the final, two pairs were briefly inside the wake turbulence spacing (sessions 9 and 59), against none; as scored at the runway, neither test had one. The simulator changed as well as the controller, so not all of this is the controller's: the planner alone was 0.8 minutes per arrival quicker than on 23 November too (beyond chance).
- **Against the real controllers** the gap is now 0.3 minutes per arrival (0.6 quicker to 1.2 slower, within chance), against 2.0 on 23 November. It was quicker than them in 31 sessions and slower in 85, but quicker by more where it was quicker: on 26L it took 17.0 minutes per arrival against their 18.0, and on 08R 19.4 against their 17.4. Its 5 losses of separation against their 4 are within chance (6 fewer to 8 more), and its 4 go-arounds against their 14 are within chance too, just (21 fewer to 1 more).
- **The planner alone.** The look-ahead on top takes away 159 of its 164 losses of separation and 61 of its 65 go-arounds (both beyond chance), and is 1.2 minutes per arrival quicker. It changed the plan 1,110 times against 1,509 on 23 November, released aircraft early from a stack 96 times (96), took 10 off a stack above the lowest (16) and brought 50 straight in (74).

**By traffic level** (minutes per arrival, each session weighted by its arrivals):

| Arrivals in the session | Sessions | Look-ahead | 23 November | Planner alone | Real controllers | Gap to the real controllers |
| --- | --- | --- | --- | --- | --- | --- |
| 1 to 6 | 15 | 15.65 | 16.08 | 15.69 | 13.47 | 2.2 |
| 7 to 12 | 20 | 17.06 | 18.52 | 17.30 | 15.88 | 1.2 |
| 13 to 18 | 42 | 17.25 | 18.80 | 18.21 | 16.31 | 0.9 |
| 19 or more | 39 | 19.04 | 21.06 | 20.59 | 19.58 | -0.5 |

In the busiest hours the look-ahead is now half a minute per arrival quicker than the real controllers. The time gained since 23 November is spread across every traffic level, most of it in the busier hours. In the quietest hours it is still 2.2 minutes slower, which is how each aircraft is flown from handover to the runway when nothing is in its way.

**The events.** Losses of separation in sessions 29 (08R), 83 (26L, twice, where there was also a go-around), 99 and 107 (08R, both at a stack); go-arounds in sessions 20, 83, 102 and 113. Session 107 had a loss in the 23 November test as well; the others are new, and 17 of that test's 18 losses, go-arounds and close landing gaps are gone. Each was flown again exactly as in the test and traced, for diagnosis only (nothing is tuned on these hours), and each came out as in the test:

- *Session 29 (08R): two released from WILLO close together.* EZY16ZV, holding at 9,000 ft, was released above AUR606A, holding at 7,000 ft below it, and came down at 600 to 900 ft/min; AUR606A was released 90 seconds later with an expedited descent, and as both turned west out of the stack they met at 2.5 NM and 897 ft. Like session 13 of the training hours (two released from TIMBA together).
- *Session 83 (26L), twice, and its go-around.* EZY451X was turned onto the final approach line 2 NM from EZY63WY, already established on it 1,000 ft higher: two on the final kept apart by height alone, like session 6 of the training hours (2.0 NM and 897 ft). Later, two arrivals from the east, EFW0KH and EZY8580, were both brought in on direct paths that converged; the safety check blocked their turns six times but not their descents, and they met at 2.1 NM and 844 ft. EZY8580 went around, too close to the aircraft ahead.
- *Session 99 (08R): a descent past a holding aircraft.* EZY95BM, brought straight in from the south-east by the look-ahead, came down past WILLO while TOM955P held there at 7,000 ft; the holder's outbound leg swung east into its path (2.9 NM and 398 ft). The safety check's model keeps a holding aircraft where it is, though a hold reaches up to about 8 NM from its fix.
- *Session 107 (08R): a descent the check had just blocked.* RYR99ZZ's descent was blocked for coming within 2.8 NM and 960 ft of EZY48PQ, released from TIMBA below it; it was cleared down 20 seconds later and they met at 2.4 NM and 885 ft. As in the 23 November test, the check took the lower aircraft to come down at the typical rate.
- *The go-arounds in sessions 20, 102 and 113.* In 20 and 113 the aircraft was turned onto the final approach line late and high (at 11.5 and 8.3 NM, the glide path caught from above, in 113 after its descent had been blocked for traffic) and was unstable at 1,000 ft. In 102 the aircraft, cleared for the approach, took nearly five minutes to catch the localiser, only 2.2 NM out, and passed the threshold without landing.

The first of these to try on the training hours is the safety check flying holding aircraft round their racetracks (session 99, and session 17 of the training hours), [below](#the-safety-check-flying-holding-aircraft-round-their-racetracks-27-november).

**What it says.** On hours none of its settings were chosen on, the look-ahead is now level with the real controllers on time overall and on losses of separation, both within chance, with fewer go-arounds than they had. What is left is the easterly runway, 08R, where it is still 2 minutes per arrival slower than them and had 3 of its 5 losses, and the quiet hours. The world it was tested in is closer to the real one than before, but it is still a simulator: the crews, the other traffic and what the controllers would have done are modelled, not real. The fourth live hour, on 27 November from 14:12 UTC on runway 08R, is being flown now ([below](#the-fourth-live-hour-27-november)).

### The fourth live hour (27 November)

The look-ahead flew the real Gatwick arrivals of a fourth hour, 14:12 to 15:12 UTC, with everything merged ([`runs/shadow/2026-11-27T1411`](../runs/shadow/2026-11-27T1411/)): crews that start where their real crews were and drift as real crews do, the look-ahead's copies starting each crew from what has been seen of it, expedited descents planned on a quicker crew, and go-arounds that don't come down. Gatwick was landing on runway 08R, towards the east, as on the third hour. The forecast was the GFS 06Z run for 14:00. Nothing else was running, and the AI was never more than 23 seconds behind the clock. The hour was recorded from [adsb.fi](https://adsb.fi)'s open data feed, as on the third hour, so the files holding its positions are kept locally ([above](#the-third-live-hour-25-november)).

| | AI | Real controllers |
| --- | --- | --- |
| Arrivals handed over in the hour | 19 | 19 |
| Landed | 19 | 19 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival, handover to landing | 17.89 | 14.86 |
| Track miles per arrival | 69 | 59 |
| Landing spacing, mean (closest) | 5.1 NM (3.5) | 5.8 NM (3.3) |
| Aircraft held in a stack | 5, for 15 seconds to 2.6 minutes each | 0 |

The gap is 3.0 minutes per arrival, against 2.5 on the third hour, a quieter one (10 arrivals). The spotter called all 19 arrivals among the 178 aircraft that entered the handover region, with no misses and nothing called that wasn't one. The look-ahead looked 142 times, found a problem in 7 and changed the plan 9 times.

- **Where the 3.0 minutes went.** By where each arrival was handed over:

  | Handed over | Arrivals | Sent to | Held | Extra minutes in all | Real controllers' minutes per arrival |
  | --- | --- | --- | --- | --- | --- |
  | South-west | 7 | WILLO | 4 | 31.2 | 13.7 |
  | North-west | 3 | WILLO | 1 | 14.7 | 14.3 |
  | South-east and east | 9 | TIMBA, or straight in | 0 | 11.8 | 16.0 |

  Arrivals from the west account for 46 of the 58 extra minutes. Landing on 08R, the final approach comes in from the west, on their side of the airport. The planner sends every one of them to WILLO, 10 NM south of the airport, then west on a downwind and round onto the final 12 NM out. The real controllers brought them in from the west much more directly: the south-west arrivals took them 13.7 minutes on average, the quickest of any direction. TOM473, handed over 37 NM south-west at FL149, took the AI 21.4 minutes against 12.8: it was held at WILLO for 2.6 minutes. EZY23HL took 17.9 against 10.6, and two of the north-west arrivals sent south to WILLO, EZY32AB and EZY57EZ, took 23.1 against 16.4 and 17.2 against 11.6.
- **From the south-east and east** the AI flew much the same path as the real controllers, west along the south of the airport and onto a base: 1.3 minutes per arrival slower on average, and ABY258 0.1 minutes quicker.
- **The same as the third hour, and as the test.** The third hour's gap was also mostly arrivals from the south-west going round by WILLO, and in the 120 test sessions 08R is where the AI is 2 minutes per arrival behind the real controllers. A path from the west straight to a base leg or a short downwind, for the crews coming down quickly enough, as real controllers choose ([above](#why-arrivals-from-the-south-west-arent-brought-straight-in-and-crews-that-start-where-their-real-crews-were-25-november)), is the next thing to build, on the training hours that land on 08R.

### Why the AI is slower on 08R (27 November)

**Holding.** The planner alone on the 48 training sessions (crews starting where their real crews were, go-arounds that don't come down), each arrival against its real crew:

| | Arrivals | Planner's minutes per arrival | Real | Held by the planner | Held for real | Planner's holding, minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| 08R | 180 | 21.2 | 18.7 | 101 | 38 | 2.7 |
| 26L | 571 | 18.3 | 17.4 | 103 | 74 | 0.8 |

On 08R, the 70 arrivals the planner held and the real controllers didn't account for 458 extra minutes, about the whole gap; the arrivals the planner didn't hold were 1 to 2 minutes slower each. Most of the holds were long: 51 of the 98 began with the aircraft's slot more than 4 minutes later than the soonest it could land, and those held 7.6 minutes on average. So it is not only that the downwind can't be stretched on 08R (its longest final inside the RMA is the shortest, 11 NM, against 14.5 NM on 26L). It is that the slots themselves come late.

**The route from the west.** On easterlies the RMA drawn in the sector file reaches about 17 NM west of the airport on the approach side, against 28 NM east on westerlies, and covers little to the south-west. So the planner flies every arrival from the west to WILLO, 10 NM south of the airport, and back. Real controllers don't: of 1,735 real arrivals on the training days handed over south-west and landing on 08R, 46% never came within 4 NM of WILLO (12.6 minutes from handover, against 15.8 for all of them), and 33% were below 7,000 ft outside the drawn RMA at some point, against 2% landing on 26L. The area they use there is the approaches to a downwind and base 16 to 19 NM west of the airport, and further out above 7,000 ft.

**What was tried** (the planner alone, the same 48 sessions; minutes per arrival on 08R, against 21.42 now): straight in from further off the final line (21.54); judging a crew brought straight in by the rate it is seen descending at, rather than at most 1,100 ft/min (21.42; with the wider reach, 21.43); releasing from the stacks by whichever aircraft could land soonest, or skipping one that can't go (22.76 and 22.75); a shortest final of 10, 9.5 or 9 NM rather than 11 (21.48 each); expedited descents planned on a quicker crew (21.05, with 39 go-arounds against 29); and the 08R RMA widened by the cells real arrivals use below 7,000 ft (21.42, as its downwind points must still be 1 NM inside it). None closed the gap; none is merged. A crew handed over coming down fast is not much help: in the simulator, as in the real tracks, its rate fades to the usual one within a minute or two, so a path straight in from the south-west is too short to lose the height.

**What it would take.** Bringing arrivals from the west towards the downwind directly, as real controllers do, means vectoring through airspace outside the RMA as the sector file draws it, which the AI's safety check never allows. Whether the drawing is the real limit on easterlies, or real controllers have more room there (by agreement with the neighbouring sectors), is a question for someone who knows Gatwick's procedures. Until then the strict RMA stays, and the gap on 08R with it.

### Where the minutes go on 26L (28 November)

The planner alone on the 37 training sessions landing on 26L, each arrival against its real crew, both measured to the point where it is established on the localiser (within 0.3 NM of the centreline and 10 degrees of the course), for the arrivals neither held:

| Handed over | Arrivals | Minutes (AI / real) | To established | On final | Established, NM out | Track miles |
| --- | --- | --- | --- | --- | --- | --- |
| South-west | 167 | 18.8 / 16.9 | 13.3 / 12.7 | 5.6 / 4.2 | 12.6 / 9.9 | 71 / 67 |
| South-east | 108 | 15.8 / 14.1 | 9.3 / 9.9 | 6.5 / 4.2 | 14.2 / 9.9 | 50 / 48 |
| East | 90 | 14.5 / 14.2 | 8.2 / 9.1 | 6.3 / 5.1 | 14.1 / 12.8 | 45 / 47 |
| North-west | 55 | 20.9 / 21.2 | 14.6 / 17.0 | 6.3 / 4.2 | 11.1 / 9.8 | 80 / 84 |

**The AI reaches the final as soon as the real controllers do, but further out.** Its speeds and track miles up to the final are much the same; the extra time is the extra 3 to 4 NM of final, flown at final approach speed. It is the slot that sets that: on 73% of the aircraft flown by a downwind, the planner stretched the downwind beyond the shortest final (11 NM) to land behind the aircraft ahead, to a median 13.5 NM; their height asked for a longer final than the slot in 2%. A shortest final of 9.5 NM changed nothing (the slot sets the join, not the minimum). The landings themselves are no further apart than the real ones (a median 158 seconds against 160; the AI's are under 90 seconds in 11% of gaps against 2%, as Gatwick's real arrivals leave room for departures).

**The stretch is mostly a buffer.** After what each pair needed (3 NM or the wake spacing, and the half-mile margin, at 140 kt), the aircraft stretched to a 13 to 15 NM final landed with a median 58 seconds to spare, more than a minute in 49%, but 10 seconds or less in a quarter. The planner's time to touchdown is a little long, more so later on (aircraft cleared for the approach land a median 6% sooner than it estimates; downwind 2%). Correcting it by those amounts, so the aircraft behind is planned on the earlier landing, made the planner alone slower and less safe, not quicker: 19.15 to 19.42 minutes per arrival against 19.07, and up to 42 go-arounds against 29. So the spare time is mostly what the planner needs for how differently crews fly the final; real controllers close the gaps with speed on the final as each one develops, which the planner's fixed path can't. Something that closes the gap on the final as it develops (a final director's speed and turn timing against the aircraft ahead) is what would save it.

### A final director for the planner (28 November)

The two sections above left the gap on 08R to more airspace and the gap on 26L to a final director. Tracing the planner aircraft by aircraft on the training sessions found four faults in how it times and orders the landings. Fixing them closed both gaps, with the RMA as strict as before.

**1. A downwind once lengthened was never shortened.** The planner lengthens an aircraft's downwind when it has more delay to lose than speed can take, and kept the longer final after the reason had gone: the aircraft ahead landing sooner than first estimated, or the height lost. On the 26L sessions, aircraft whose downwind had been lengthened turned base with a median 31 seconds more to spare than their slot asked for, a quarter of them over two minutes. Now (`downwind="fresh"`) the length is decided afresh at each look: shorter again once the slot allows, never shorter than turning base at once would give, nor than the look-ahead has asked for. Speed is left 20 seconds of the delay to take before the downwind is lengthened, where it was left 90 (`absorb_s`).

**2. The time to touchdown was estimated at one fixed speed for each leg.** It left out the time an aircraft takes to slow down, the extra true airspeed at height, and the turn onto the first leg. On the 26L sessions an aircraft landed a median 31 seconds sooner than estimated at its base turn, and the aircraft ahead of it 28 seconds sooner than its slot. The new estimate (`eta="speeds"`) follows the speeds the aircraft will fly from the speed it has now: the standard speed of each stage, 160 kt from 7 NM and its approach speed from 5 NM, each reached at a typical pilot's rate, as true airspeeds at the heights of the path. It counts the miles lost in the first turn, about 5 NM for an aircraft in a hold pointing the other way. With it the two medians are 7 and 11 seconds. Scaling the old estimate by its measured error had made the planner worse ([above](#where-the-minutes-go-on-26l-28-november)); the error depends on the speeds flown, so the estimate has to follow them.

**3. An aircraft left its stack by a flat allowance.** It was released once slowing down could take the wait for its slot, taken as 90 seconds whatever its path. On a long path slowing down takes more than that, on a short one less. Now (`release_share=0.8`) it leaves when four-fifths of what slowing down can take on its own path covers the wait.

**4. Every released aircraft landed ahead of every waiting one.** An aircraft released from TIMBA is 30 NM from 08R's turn point. In training session 17 the aircraft holding at WILLO, 14 NM from it, waited behind an aircraft ten minutes from landing while the runway stood empty for four. Now (`fill=True`) a waiting aircraft takes the earliest place in the landing order that delays nobody: where it can land its gap behind the one before, and its gap and 15 seconds ahead of the one after (or no more than half of what a released aircraft still on its downwind can take by slowing down). It never goes ahead of an aircraft on base or cleared for the approach, nor of one ahead of it in its own stack. This was most of the gap on 08R, where the stacks are furthest apart in time from the turn point: of the 08R aircraft the planner turned in behind another, it had held 82 of 156, for 4.9 minutes on average, and now holds 31 of 151, for 1.5.

**The planner alone** on the 48 training sessions (crews starting where their real crews were, go-arounds that don't come down), each change on top of the one before:

| Planner | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival (08R / 26L) |
| --- | --- | --- | --- | --- |
| As before | 81 | 29 | 59 | 19.07 (21.42 / 18.32) |
| Downwind decided afresh, 20 s left to speed | 57 | 25 | 47 | 18.59 (21.42 / 17.69) |
| ... and the estimate from the speeds flown | 48 | 14 | 35 | 18.52 (21.78 / 17.48) |
| ... and leaving the stack by the aircraft's own room (all of it) | 44 | 17 | 23 | 18.38 (21.50 / 17.38) |
| ... and the earliest place that delays nobody (four-fifths of the room) | 37 | 14 | 25 | 17.52 (18.46 / 17.22) |
| Real controllers, the same hours | 0 | 3 | | 17.7 (18.7 / 17.3) |

With the earliest place, all of the room gave 36 losses, 18 go-arounds and 17.54 minutes, and 1.2 times it 50, 23 and 17.66; the earliest place with only the new estimate gave 49, 21 and 17.84. Session 17 alone went from 23.4 minutes per arrival to 19.4, and from 4 losses to 2. With the quicker-crew expedite on top (`expedite_rate="p75"`, as shadow mode and the 120-session tests have it, and not flown with these options before): 29 losses, 14 go-arounds, 31 gaps inside the minimum and 17.25 minutes (18.17 / 16.95), so the two work together.

**With the look-ahead**, the same 48 training sessions as `train48_sim5_ga` ([`runs/lookahead/train48_sim5_director.json`](../runs/lookahead/train48_sim5_director.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, final director | 17.35 (18.75 / 16.90) | 753 | 0 | 1 | 0 |
| Look-ahead, as `train48_sim5_ga` | 18.29 (20.44 / 17.61) | 753 | 2 | 3 | 1 |
| Competitor, final director | 17.5 (18.5 / 17.2) | 753 | 37 (11 at the stacks) | 14 | 25 |
| Competitor, as `train48_sim5_ga` | 19.0 (21.2 / 18.3) | 751 | 81 (15 at the stacks) | 29 | 59 |
| Real controllers, the same hours | 17.7 (18.7 / 17.3) | | 0 | 3 | |

**Merged.** Fewer losses of separation and no worse on any count: none against 2, 1 go-around against 3 (in session 43, where there was none before), no close landing gap against 1, and no wake infringement on the runway against 1, each within chance on its own. It is 0.94 minutes per arrival quicker, beyond chance (the 95% range is 0.38): quicker in 39 sessions and slower in 4, by 0.3 at most. The options are off unless asked for, so earlier results can be repeated; shadow mode uses them from now on.

**What it says.** On these 48 hours the AI now takes less time per arrival than the real controllers did (17.35 minutes against 17.7), level with them on 08R (18.75 against 18.7) and quicker on 26L (16.9 against 17.3), with no losses of separation either side. Two cautions. The real controllers also left room on the runway for departures, which the simulator doesn't have, so some of their time is not the AI's to save. And these are the hours the changes were chosen on: the 120 test sessions, flown next with these settings, are the fair measure. The gap on 08R was mostly the landing order, not the airspace: whether the AI may use more room west of the airport on easterlies is still an open question, but it no longer holds anything up.

### The fifth live hour (28 November)

The look-ahead flew the real Gatwick arrivals of a fifth hour, 16:05 to 17:05 UTC, with the final director ([`runs/shadow/2026-11-28T1605`](../runs/shadow/2026-11-28T1605/)), starting on runway 08R. The forecast was the GFS 12Z run for 16:00. Nothing else was running, and the AI was never more than 16 seconds behind the clock. Recorded from [adsb.fi](https://adsb.fi)'s open data feed, as the third and fourth hours were (the files holding its positions stay local).

**Gatwick changed runway during the hour.** The real arrivals landed on 08R until 16:38 and on 26L from 16:51. Shadow mode chooses its runway at the start and kept to 08R, so only the first six arrivals are like for like:

| | AI | Real controllers |
| --- | --- | --- |
| Arrivals handed over in the hour | 12 | 13 |
| Landed | 12 | 13 |
| Losses of separation | 0 | 0 |
| Go-arounds | 1 | 0 |
| Minutes per arrival, the six both landed on 08R | 15.4 | 11.9 |
| Minutes per arrival, the six the real controllers landed on 26L | 17.1 | 16.2 |
| Minutes per arrival, all twelve | 16.26 | 14.05 |

The spotter called 12 of the 13 real arrivals among the 105 aircraft that entered the handover region, and nothing that wasn't one; it gave the thirteenth, EZY32FE from the south-west, a 24% chance. The look-ahead looked 144 times, found a problem in 14 and changed the plan 6 times. No aircraft was held for more than 20 seconds.

- **The route from the south-west is still the gap on 08R in a quiet hour.** The four arrivals handed over 40 NM south-west (EFW8ZT, EZY27JM, EXS55GC, TOM1WA) took the real controllers 9.3 to 10.0 minutes each: straight towards the final, down from FL130 at about 1,500 ft/min. The AI took 13.5 to 15.7: east to WILLO at 220 kt, descending at about 800 ft/min to 7,000 ft, then back west on a downwind. Those four are 18.5 of the 21.2 extra minutes on the six comparable arrivals; the two from the east and south-east took 0.4 and 2.3 minutes longer than their real crews. EFW8ZT was the first arrival of the hour with nothing ahead of it, so this is the path, not the queue: the final director took the waiting out ([above](#a-final-director-for-the-planner-28-november)), and on the busier practice hours that brought 08R level with the real controllers on average, but with nothing to wait for there is nothing for it to save. A path from the south-west straight to the base leg passes outside the RMA as the sector file draws it and needs a quicker descent ([above](#why-the-ai-is-slower-on-08r-27-november)); whether the AI may use that airspace is still the open question, and it matters again.
- **The go-around was a planner fault.** RYR9DA, handed over 40 NM north-west with one other aircraft in the sky, was taken ahead of it in the landing order and turned off its way to WILLO 13 NM north of the final approach line, towards the end of a downwind that is south of it. It would have had to reverse there. The planner starts a big turn early, so it turned the aircraft onto base and then onto the final as it crossed the line, 13.4 NM out, still at 247 kt and 4,600 ft, with the speed and height of an aircraft still 15 track miles from its base leg. It slowed to 178 kt by 1,000 ft and went round. Re-flown offline with the planner alone, the same. Before the final director an aircraft from there waited behind the one ahead until it was south of the line; taking the earliest place in the order made the fault easy to meet. The planner's estimate of its landing was also about four minutes early: the corner it expected to cut at the downwind's end was worth 19 NM at that speed. A fix is being tested ([below](#not-turning-an-aircraft-in-where-it-would-have-to-reverse-28-november)).
- **A runway change is something shadow mode can't yet follow.** For the last six arrivals the AI and the real controllers were landing in opposite directions, so their times say little: the AI was quicker for the two from the south-west and for TOM8101, which was really held 8 minutes at TIMBA while the runway changed, and slower for the other three.

### Not turning an aircraft in where it would have to reverse (28 November)

The fault behind the [fifth live hour](#the-fifth-live-hour-28-november)'s go-around: the planner turned an aircraft off its way to its stack wherever its place in the landing order came up, even where the end of its downwind lay behind it, so that it would have to reverse there.

**The rule** (`release_turn=120`; merged on 29 November, after the [test flown with it](#the-test-with-the-final-director-29-november), and used in shadow mode from then). An aircraft on its way to its stack is turned towards its downwind's end only from where the turn it would then make there, onto the base leg, is no more than 120 degrees. Until then it keeps on towards its stack, and its time to touchdown is reckoned by way of the first place on that line it can be turned in from, not straight across. An aircraft already holding leaves as before: from each stack the turn is between 20 and 93 degrees. The look-ahead's own early releases keep to the same rule.

**What real controllers do.** On the practice days, by where each real arrival was handed over and which side it joined the final approach from (the side it was on 3 NM of track before it was established):

| Landing on | Handed over | Arrivals | Joined from the south |
| --- | --- | --- | --- |
| 08R | South of the line | 4,235 | 99 to 100% |
| 08R | North-west of the airport | 489 | 83% |
| 26L | South of the line | 9,987 | 100% |
| 26L | North-west of the airport | 1,148 | 99% |

So crossing to the south is what real controllers nearly always do, and the rule keeps the planner to it. One in six of the arrivals from the north-west landing on 08R did join from the north, on a base leg the planner doesn't have, and they were quick: of those not held, a median 12.7 minutes from handover, joining 14 NM out, against 19.8 for those brought round by the south. That would be a path to add, if the airspace allows it.

**The live hour again, and the planner alone.** Re-flown offline with the rule and the planner alone, RYR9DA crossed to the south, was turned onto its downwind 6 NM south of the line and landed with no go-around. On the 48 training sessions the planner alone had the same 37 losses of separation, 10 go-arounds against 14 and 23 close landing gaps against 25, and took 17.65 minutes per arrival against 17.52 (08R 18.92 against 18.46, 26L 17.24 against 17.22). It changes more sessions than the live fault suggests (32 of 48): arrivals from the north-west landing on 26L were being turned in with a turn of about 140 degrees at the downwind's end, cut short the same way.

**With the look-ahead**, the same 48 training sessions as `train48_sim5_director` ([`runs/lookahead/train48_sim5_turn.json`](../runs/lookahead/train48_sim5_turn.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, with the rule | 17.42 (19.10 / 16.89) | 753 | 0 | 0 | 1 |
| Look-ahead, as `train48_sim5_director` | 17.35 (18.75 / 16.90) | 753 | 0 | 1 | 0 |
| Competitor, with the rule | 17.65 (18.92 / 17.24) | 753 | 37 (10 at the stacks) | 10 | 23 |
| Competitor, as `train48_sim5_director` | 17.52 (18.46 / 17.22) | 753 | 37 (11 at the stacks) | 14 | 25 |

No losses of separation either way. The go-around of session 43 is gone, and session 35, the busiest, has a close landing gap it didn't have; each is within chance. The 0.07 minutes per arrival (within chance: the 95% range is 0.17) is all one session, 45 on 08R, which took 2.3 minutes per arrival longer. Traced, that is not the rule at work but a knock-on: an aircraft from the north-west landed later, the landings behind it moved by a few seconds, and an arrival from the south-west reached WILLO with 61 seconds to wait where it had had 54. That was just too much to take by slowing down, so it went into the hold, lost its place to two aircraft from TIMBA and held ten minutes, with the WILLO arrivals behind it. On 08R the downwind can't be lengthened inside the RMA as drawn, so a wait a little too long for speed alone becomes a hold: something the longer finals real controllers use on 08R would cure ([decision](#decisions)). Not yet merged: by the merge rule it is no better on losses of separation and one close gap worse, so it waits for a decision. The 120 test sessions are being flown with it meanwhile (from its branch), as the alternative is to test a planner with a fault already seen on live traffic.

### How real crews come down and slow down when brought in direct (28 November)

With the decision that the AI may fly the direct routes real controllers do ([Decisions](#decisions)), the question became why it doesn't choose them. It isn't the airspace alone: the planner judges those aircraft too high to come straight in, and in the simulator it is right. Sent direct regardless, 7 of the fifth live hour's 12 arrivals went round. Real crews manage it, in three ways the simulator's pilots don't.

**One real straight-in.** EFW8ZT in the [fifth live hour](#the-fifth-live-hour-28-november), handed over 40 NM south-west at FL129 and 390 kt over the ground: down to 7,000 ft in 192 seconds (1,840 ft/min) still at over 310 kt, nearly level for a minute and a half while it slowed to 256 kt, onto the final 13.4 NM out at 234 kt and 5,100 ft, 700 ft above the glide path, which it caught from above by 10.4 NM; 210 kt at 7 NM, 171 at 4.8, 147 at 2.8. Ten minutes from handover to landing, stable at 1,000 ft.

**Real crews slow down on final as hard as they need to.** Of 15,994 real arrivals on the training days, by ground speed at 7 NM:

| Ground speed at 7 NM | Arrivals | Slowing from 7 to 3 NM, kt/s (slowest tenth / median / fastest tenth) | Over 165 kt at 3 NM | Went round |
| --- | --- | --- | --- | --- |
| under 160 kt | 56% | 0.0 / 0.16 / 0.29 | 0% | 0.9% |
| 160 to 175 | 28% | 0.20 / 0.33 / 0.45 | 0% | 0.7% |
| 175 to 190 | 14% | 0.31 / 0.45 / 0.58 | 1% | 0.6% |
| 190 to 210 | 2% | 0.45 / 0.57 / 0.70 | 3% | 1.2% |

Those established at 210 to 250 kt and more (4% of those established 8 NM out or further, most of them well out) are down to a median 165 to 171 kt by 7 NM, and went round no more often. A simulated pilot keeps one rate drawn for the whole flight (a slowest tenth of 0.32 kt/s while descending), however fast it arrives, so in the simulator a fast join ends in a go-around (RYR9DA in the live hour) and the planner is built around the slowest pilot.

**Real descent rates follow the airspeed.** In 41,759 one-minute windows of steady descent on the training days, the height lost per minute rises with speed (a median 822 ft/min at under 220 kt over the ground, 1,360 at over 340 kt) while the height lost per mile stays the same (a median 220 to 250 ft per NM at every speed and every height). Flight by flight, in each height band, the rate goes with the indicated airspeed ([`data/real/egkk/response.json`](../data/real/egkk/response.json), `descent.by_speed`, on the branch):

| Height | Flights | Median airspeed | The rate goes as the airspeed to the power | Correlation |
| --- | --- | --- | --- | --- |
| 3,500 to 7,000 ft | 15,976 | 206 kt | 1.0 | 0.36 |
| 7,000 to 11,000 ft | 15,929 | 227 kt | 1.6 | 0.41 |
| 11,000 to 16,000 ft | 15,480 | 259 kt | 2.0 | 0.54 |

The simulator's pilots descend at a rate drawn for their height, whatever their speed. So the AI's habit of slowing every arrival to 220 kt at handover costs it nothing there, where a real crew at 13,000 ft and 220 kt comes down at about three-quarters of that rate, and keeping the speed up gains nothing, where a real crew at 290 kt comes down a quarter faster. A controller can't have an aircraft go down and slow down at once; the simulator let the AI have both. For flying real traffic that matters more than the minutes: the real aircraft would be higher than the AI expects.

**A simulator option, measured from those flights** (`descents="by_speed"`, branch `descent-speed`): a pilot's rate for its height times how the rate goes with its airspeed. The planner as it is, alone on the 48 training sessions in that world: 41 losses of separation, 16 go-arounds, 25 close landing gaps and 17.78 minutes per arrival, against 37, 14, 25 and 17.52 in today's. So today's planner leans on the easy descents a little, not much. Still to do before it can be the standard world: the planner's own height estimates, the safety check's look-ahead and the look-ahead's copies must follow the airspeed too; then keeping the speed up on the way in, pilots that slow down on final as real ones do, and the direct routes themselves, with the longer finals real controllers use on 08R.

### The planner where crews come down and slow down as real ones do, and its direct routes (29 November)

The two simulator options [measured from real flights](#how-real-crews-come-down-and-slow-down-when-brought-in-direct-28-november) are now complete on a working branch (`next`: the branches `descent-speed` and `release-turn` and the direct routes together), and the planner has flown its first hours where both are on. Both are off unless asked for, and with them off nothing changes: the planner alone on the 48 training sessions gives the same 20 losses of separation, 7 go-arounds, 18 close landing gaps and 17.34 minutes per arrival on the branch as before it.

- **Descent rates that follow the airspeed** (`descents="by_speed"`) now reach everything that reckons a descent: the planner's height estimates, the safety check's model and the look-ahead's copies. The planner plans each descent at the speed the aircraft will be flying (never more than 250 kt below FL100, and no more than 190 kt below 4,500 ft, where it is on its base leg or about to be).
- **Crews that slow down on the glide path as hard as they need to** (`slowing="needed"`): a simulated pilot still slows at its own drawn rate, but harder if it would otherwise be more than 10 kt over its approach speed at 3.3 NM, up to a limit drawn for each crew from what real crews did when they were 40 kt or more over it at 5 NM (0.35 kt/s for the tenth that slowed least, 0.65 for the median, 0.86 for the tenth that slowed most; 231 flights).

**The planner alone in that world** (48 training sessions, 753 arrivals, the same crews):

| World, and the planner's rules | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival (08R / 26L) |
| --- | --- | --- | --- | --- | --- |
| Today's world | 753 | 20 | 7 | 18 | 17.34 (18.17 / 17.07) |
| Slowing as needed only | 753 | 21 | 5 | 26 | 17.45 (18.71 / 17.05) |
| Both, with a planner rule that was wrong (below) | 753 | 56 | 23 | 45 | 17.47 (18.65 / 17.09) |
| **Both, the rule put right** | 753 | **24** | 10 | 19 | **17.30** (18.56 / 16.90) |
| Both, with its own speed above FL100 | 753 | 31 | 10 | 28 | 16.99 (18.39 / 16.54) |
| Both, with its own speed above FL100 and the direct routes | 753 | 33 | 10 | 36 | 17.02 (18.13 / 16.66) |

So the planner is about as good where crews behave as real ones do as it is in today's world: 4 more losses of separation and 3 more go-arounds in 753 arrivals, at the same minutes. That was not so at first.

**The rule that was wrong.** With descent rates following airspeed, an aircraft slowed down comes down more slowly, so the planner was made to leave an aircraft that is expediting its descent above 7,000 ft at its speed until it is down ("height first"). Meant for aircraft brought straight in, it applied to every aircraft on a downwind, and the losses of separation nearly trebled (20 to 56). Traced in sessions 3, 9 and 20, they were all of one kind: two aircraft on the final 2.4 to 2.9 NM apart, the one behind having landed before its place. Kept fast for its height, it could not be slowed for its place; in the first ten sessions one aircraft in ten landed 97 seconds or more before the planner's estimate of two minutes into its downwind, against 70 in today's world. Kept to aircraft brought straight in, which have no downwind to lengthen, the first 24 sessions went from 36 losses and 18 go-arounds to 11 and 5 (today's world: 6 and 3), and the 48 as in the table.

**The direct routes** (`straight_reach="wide"`, with `inbound_speed="own"`: no speed given above FL100 while there is nothing to wait for). As [decided](#decisions), the planner may now bring an arrival in direct from outside the radar manoeuvring area, as real controllers do from the south-west on 08R. What it does:

- an arrival up to 25 NM either side of the final approach line is turned straight towards a base leg, on a track up to 75 degrees off the final (from outside the RMA only on a track that closes on it, as the safety check requires);
- it takes the earliest place among the aircraft already released that delays nobody, and only one it can make: its join is moved further out to land later, it is given a place only if it can lose the time by slowing (an aircraft that must keep its speed to get down can lose very little), and it goes ahead of a released aircraft only with 30 seconds to spare;
- watched on its way down, it is sent on to its stack after all if its crew turns out too slow to get down, or it turns out too early for its place.

Each of those came from flying the [fifth live hour](#the-fifth-live-hour-28-november) again with the planner alone and tracing what went wrong. An arrival given a place 87 seconds later than it could land kept 300 kt to get down, reached its base leg first, and the aircraft it was to follow went around behind it. One brought back to a nearer join when its place came free was still 7,000 ft up when cleared for the approach, 14 NM out, and went around. One turned in on a track square to the final at 300 kt flew on past its turn. And in training session 6, an arrival given up at 4,000 ft went to hold under its stack, where it counted as the lowest aircraft of a queue it was not at the front of: nothing left TIMBA for 40 minutes, and 10 of 28 arrivals were still holding at the end. It is now kept out of the stack, as a go-around returning below it is.

**The fifth live hour flown again** in that world, planner alone, three draws of the crews (minutes per arrival; no losses of separation in any):

| | Crews 1 | Crews 2 | Crews 3 | RYR9DA, from the north-west | AEA38MB | The four from the south-west |
| --- | --- | --- | --- | --- | --- | --- |
| With the direct routes | 15.07 | 14.81 | 15.89 (one go-around) | 10.7 to 11.0 | 14.4 to 14.9 | 12.7 to 15.2 |
| Without | 15.96 | 15.92 | 15.94 | 18.2 to 18.3 | 17.2 to 17.8 | 13.3 to 15.5 |

About a minute per arrival quicker with two of the three sets of crews. RYR9DA, the aircraft that went around on the live hour, comes in on a base leg from the north in under 11 minutes instead of 18. The go-around with the third crews was an aircraft 7 seconds short of its gap at the runway behind one that had been brought in direct ahead of it. The four from the south-west are the disappointment: the real controllers landed them in 9.3 to 10.0 minutes and the planner still takes 13 to 15. It does turn the first of them straight in at once, with nothing ahead of it, and gives it up 45 seconds later: from FL129, 32 NM out, the drawn crew is not coming down fast enough to make the join, where the real crew came down at 1,840 ft/min. Giving it a minute to settle into its descent before judging was tried and was worse (it was given up later and landed in 17.7 minutes). So what is left there is the descent: how fast the simulator's crews come down at 300 kt when asked, and how soon the planner can tell.

**On the 48 training sessions** it is leaving an arrival at its own speed above FL100 that saves the time: 0.31 minutes per arrival, for 7 more losses of separation and 9 more close landing gaps with the planner alone. The direct routes on top of it save another quarter of a minute on 08R (18.13 against 18.39), where they were wanted, and lose an eighth on 26L, with 2 more losses and 8 more close gaps: no gain over all 48. So the live hour, quiet and on 08R, flatters them; on busier hours an arrival brought in direct takes a place others then have to make room for. Both are the look-ahead's kind of trouble to remove (it tries each direct route in copies of the simulator before making it), and it has not flown in this world yet, because the 120 test sessions have had the machine. That run is the next one, and it decides whether these become the standard world and the standard planner.

**With the look-ahead in that world** (30 November; the 48 training sessions, the planner as in the [29 November test](#the-test-with-the-final-director-29-november) with the look-ahead on top, both options on; [`runs/lookahead/train48_real_base.json`](../runs/lookahead/train48_real_base.json)):

| World | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Wake infringements | Minutes per arrival (08R / 26L) |
| --- | --- | --- | --- | --- | --- | --- |
| Today's world (`train48_sim5_turn`) | 753 | 0 | 0 | 1 | 0 | 17.42 (19.10 / 16.89) |
| Crews coming down and slowing down as real ones do | 753 | 0 | 1 | 1 | 2 | **17.11** (18.65 / 16.62) |
| The same, with the planner's direct routes and arrivals at their own speed above FL100 (`train48_real_direct`) | 753 | 2 | 3 | 3 | 1 | **16.67** (17.74 / 16.33) |

Where crews behave as real ones do the AI is a third of a minute per arrival quicker (0.32, give or take 0.16: beyond chance), quicker in 35 of the 48 sessions and slower in 8, with no losses of separation in either world and one go-around and two wake infringements more (within chance). The look-ahead cleared the planner's 24 losses of separation and 10 go-arounds in that world as it clears them in today's. So the two options are no worse for the AI and a little kinder to it: aircraft kept fast come down faster, and a crew that is fast on the final slows as hard as it needs to instead of going around. **With the direct routes on top** ([`runs/lookahead/train48_real_direct.json`](../runs/lookahead/train48_real_direct.json)), the AI is another 0.43 minutes per arrival quicker (give or take 0.20: beyond chance), quicker in 39 of the 48 sessions and slower in 4, and nearly a minute quicker on 08R, where the direct routes are. It also has 2 losses of separation where it had none (sessions 9 and 24), 3 go-arounds against 1 and 3 close landing gaps against 1, each within chance. The rule for a change to the controller is fewer losses of separation and no worse elsewhere, so the direct routes stay on the `next` branch until those two losses have been traced.

**Both losses traced, and both are the direct routes' (30 November).** In session 9 an arrival from the north-east on its way to TIMBA was brought straight in as it crossed the final approach line nearly at right angles, a mile from it at 250 kt and 7,800 ft. It could not make the turn, went two and a half miles through to the south, was turned back and met the line again 9 miles out and 1,800 ft above the glide path, and went around; the aircraft behind it had closed to 2.4 NM. In session 24 an arrival from the south-west handed over at 312 kt was brought direct to the base leg of 08R and met an aircraft coming off the downwind there: 2.5 NM and 877 ft, and a go-around behind it. The look-ahead made eleven changes to the pair in six and a half minutes and could not part them. So a straight-in has to be judged on whether the aircraft can still make the turn at its speed, and a direct arrival's place in the order on the speed it is really doing. The direct routes stay on the `next` branch until they are.

**Two rules from those traces** (30 November, on `next`). *Room to turn*: an aircraft heading for the final approach line is brought straight in only if it can turn onto the runway's course before it reaches the line, with half a mile to spare, at the speed it is doing (the radius of a turn goes with the square of the speed: about two miles at 250 kt). *Given up once, not tried again*: followed step by step, the fast arrival of session 24 had first been given up as too high for a straight-in and sent towards its stack, and two minutes later was brought straight in after all, just where the other aircraft was joining. An aircraft whose straight-in has been given up now goes round the usual way. The two sessions flown again with both rules: no losses of separation and no go-arounds in either (15.7 and 16.9 minutes per arrival). The 48 sessions flown again with them ([`runs/lookahead/train48_real_direct2.json`](../runs/lookahead/train48_real_direct2.json)):

| The AI on 48 training sessions, crews as real ones | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Wake infringements | Minutes per arrival (08R / 26L) |
| --- | --- | --- | --- | --- | --- | --- |
| Without the direct routes (`train48_real_base`) | 753 | 0 | 1 | 1 | 2 | 17.11 (18.65 / 16.62) |
| With them, as first built (`train48_real_direct`) | 753 | 2 | 3 | 3 | 1 | 16.67 (17.74 / 16.33) |
| With them and the two rules (`train48_real_direct2`) | 753 | 0 | 3 | 1 | 1 | **16.68** (17.90 / 16.29) |

The two rules cost no time and the losses of separation are gone: 0.43 minutes per arrival quicker than without the direct routes (give or take 0.21: beyond chance), quicker in 39 of the 48 sessions and slower in 6, with no losses of separation either way. Go-arounds are 3 against 1 (2 more, give or take 4: within chance), in sessions 2, 33 and 35.

**All three followed, and all three are the direct routes'.** Each is an arrival handed over close in and high (an A380 40 NM east at FL140 for 26L; an A321 30 NM west at FL150 for 08R; an A320 40 NM south-east at FL150, turned in for 26L before it reached its stack), on an expedited descent, and still 2,000 to 3,700 ft above the glide path when it met the final approach. One went around unstable at 1,000 ft, one flew past the threshold, and one was sent around for closing on the aircraft ahead while it was still coming down to the glide path. Followed step by step with the planner's own sums beside them, they have three causes.

- *Miles that were not there* (session 33). A plan brought straight in kept the place the aircraft could have been turned in from on its way to its stack, and the detour by way of that place was counted in the miles it had to come down in: 25 NM out at FL150, the A321 was taken to have 480 seconds to its join point when it had 200. The straight-in plan no longer carries it. The planner on main has the same slip in its narrower straight-ins, and will be measured with it put right.
- *No way out near the line* (session 2). A straight-in too high for its join was given up only while 3 NM or more from the final approach line, which an arrival in line with the runway never is. The A380 came down at a third of the rate its expedited descent was planned on, and could not be given more miles. A straight-in can now be given up while 6 NM or more short of its join point too.
- *A slow crew after a late release* (session 35). The A320 was kept high on its way to its stack by the look-ahead, turned in from 13,000 ft on an expedited descent planned on a quicker crew than the middle one, slowed to 160 kt, and came down at 800 ft a minute. Not put right yet.

With the first two (the `next` branch at 7ad3b96), sessions 2 and 33 flown again with the look-ahead have no go-arounds, session 2 in 16.0 minutes per arrival against 16.7. The 48 sessions are being flown again (`train48_real_direct3`). The direct routes went onto main on 1 December as options, switched off ([below](#the-main-line-brought-together-and-a-network-for-the-realistic-world-1-december)); switching them on waited for that flight.

**With the two fixes, and switched on (1 December, late).** The 48 sessions with the look-ahead ([`runs/lookahead/train48_real_direct3.json`](../runs/lookahead/train48_real_direct3.json)):

| The AI on 48 training sessions, crews as real ones | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Wake infringements | Minutes per arrival (08R / 26L) |
| --- | --- | --- | --- | --- | --- | --- |
| Without the direct routes (`train48_real_base`) | 753 | 0 | 1 | 1 | 2 | 17.11 (18.65 / 16.62) |
| With them and the two rules of 30 November (`train48_real_direct2`) | 753 | 0 | 3 | 1 | 1 | 16.68 (17.90 / 16.29) |
| With the two fixes of 1 December as well (`train48_real_direct3`) | 753 | 0 | 1 | 1 | 1 | **16.75** (18.32 / 16.25) |

No losses of separation, one go-around and one landing gap inside the minimum, with or without the direct routes, one wake infringement against two, and 0.36 minutes per arrival quicker with them (give or take 0.16: beyond chance), quicker in 39 of the 48 sessions and slower in 6. The go-arounds of sessions 2 and 33 are gone; the one left is session 35's, the cause not put right. The fixes cost a little of the gain on 08R (18.32 minutes per arrival against 17.90), where a straight-in is now judged on the miles it really has. No more losses of separation and no worse elsewhere is the rule for a change to the controller, so the direct routes are now in the standard planner for the planner with its look-ahead (`approach.live.shadow.PLANNER`), in the standard world they were built for. A trained network flies with its own teacher under it: the first network's is the planner without them (`FIRST_TEACHER`).

### The test with the final director (29 November)

**The 120 test sessions** (1,785 arrivals), flown only to report, never tuned on, with what has changed since the [last test](#the-test-with-everything-merged-since-23-november-27-november): the [final director](#a-final-director-for-the-planner-28-november) in the planner, and the rule that an aircraft is [not turned in where it would have to reverse](#not-turning-an-aircraft-in-where-it-would-have-to-reverse-28-november) (`release_turn` 120; the test was flown from that branch, which was merged after it). The look-ahead, the simulator and the crews are as in the last test ([`runs/lookahead/test120_sim5_director.json`](../runs/lookahead/test120_sim5_director.json)). The machine restarted after 66 sessions; the test went on from there with the sessions already flown kept.

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation (away from the stacks) | Go-arounds | Gaps inside the minimum | Wake infringements |
| --- | --- | --- | --- | --- | --- | --- |
| Look-ahead, 29 November | **17.32** (18.28 / 16.58) | 1,785 | **1** (1) | **0** | 0 | 2 |
| The planner under it, alone | 17.50 (18.23 / 16.93) | 1,785 | 62 (46) | 15 | 47 | 2 |
| Real controllers | 17.74 (17.42 / 17.99) | 1,776 | 4 (4) | 14 | 0 | 0 |
| *27 November:* look-ahead | 18.04 (19.41 / 16.97) | 1,785 | 5 (3) | 4 | 0 | 2 |
| *27 November:* the planner under it, alone | 19.28 (20.95 / 17.97) | 1,778 | 164 (113) | 65 | 112 | 8 |

- **Against the 27 November test** it is 0.71 minutes per arrival quicker (0.49 to 0.98, beyond chance), quicker in 89 sessions and slower in 18. It had 1 loss of separation against 5 (10 fewer to 1 more, within chance) and no go-arounds against 4 (8 to 1 fewer, beyond chance), and no gaps inside the minimum in either. Measured at every moment on the final, two pairs were briefly inside the wake turbulence spacing (sessions 46 and 67), as two were in the last test. Most of the time gained is on 08R: 18.28 minutes per arrival against 19.41, where 26L went from 16.97 to 16.58.
- **Against the real controllers** it is now 0.42 minutes per arrival quicker (1.41 quicker to 0.43 slower, within chance), where it was 0.3 slower on 27 November and 2.0 slower on 23 November. It was quicker than them in 36 sessions and slower in 79, but quicker by more where it was quicker: on 26L it took 16.58 minutes per arrival against their 17.99, and on 08R 18.28 against their 17.42. Its 1 loss of separation against their 4 is within chance (9 fewer to 2 more); its no go-arounds against their 14 is beyond it (25 to 5 fewer).
- **The planner alone is where the change is.** With the final director it took 17.50 minutes per arrival against 19.28, landed all 1,785, and had 62 losses of separation against 164, 15 go-arounds against 65 and 47 gaps inside the minimum against 112. The look-ahead on top of it now gains 0.17 minutes per arrival (0.38 to none, within chance) and takes away 61 of its 62 losses of separation and all 15 go-arounds (both beyond chance). It changed the plan 585 times against 1,110, released aircraft early from a stack 23 times (96), took 5 off a stack above the lowest (10) and brought 39 straight in (50): a better plan needs less putting right.

**By traffic level** (minutes per arrival, each session weighted by its arrivals):

| Arrivals in the session | Sessions | Look-ahead | 27 November | Planner alone | Real controllers | Gap to the real controllers |
| --- | --- | --- | --- | --- | --- | --- |
| 1 to 6 | 15 | 15.44 | 15.65 | 15.46 | 13.47 | 2.0 |
| 7 to 12 | 20 | 16.73 | 17.06 | 16.77 | 15.88 | 0.8 |
| 13 to 18 | 41 | 16.88 | 17.28 | 17.02 | 16.34 | 0.5 |
| 19 or more | 40 | 17.91 | 18.97 | 18.14 | 19.46 | -1.6 |

In the busiest hours the look-ahead is now a minute and a half per arrival quicker than the real controllers, against half a minute on 27 November. In the quietest it is still 2 minutes slower, which is how each aircraft is flown from handover to the runway when nothing is in its way: the [direct routes](#the-planner-where-crews-come-down-and-slow-down-as-real-ones-do-and-its-direct-routes-29-november) are for that, and are not in this test.

**The one event.** None of the last test's seven sessions with a loss of separation or a go-around had either this time. This test has one such session, a new one. Session 75 (26L) was flown again exactly as in the test and traced, for diagnosis only (nothing is tuned on these hours), and came out as in the test. RYR1ZG was turned from its downwind onto the final approach line about 3 NM ahead of NSZ3510, which was coming down onto the line from the east 1,000 ft above it. NSZ3510's descent to 3,000 ft had been blocked twice by the safety check for exactly this pair, then allowed 20 seconds later; it came down the faster of the two, and they met at 2.9 NM and 761 ft. The planner alone had a loss of separation in that session too. It is the kind session 83 of the last test had: two aircraft joining the final together, kept apart by height alone.

**What it says.** On hours none of its settings were chosen on, the look-ahead is for the first time quicker than the real controllers overall (within chance), with fewer losses of separation (within chance) and fewer go-arounds (beyond chance). What is left: the easterly runway, 08R, where it is still 0.9 minutes per arrival slower than them; the quiet hours; and two aircraft joining the final at the same place. As before it is a simulator: the crews, the other traffic and what the controllers would have done are modelled, not real.

### The training stage: a network that gives the instructions (plan, 29 November)

The aim of the project is an agent that has been trained to control aircraft. What flies today is not that yet: it is a planner written by hand, a look-ahead that tries small changes in copies of the simulator before making them, and a fixed safety check. They are the teacher. This is the plan for the pupil.

**What has been tried.** Practice from a head start (runs stage2-01 to stage2-03): the network kept "as planned" everywhere and never learnt a change worth making. Copying the look-ahead's changes on top of the planner (`approach.ai.imitate`, 15 November): 105 losses of separation on the 120 test sessions against the look-ahead's 8 and the planner's 259. It learnt to undo changes but not to see trouble coming; given the look-ahead's own view of trouble as an input it did better, but that view is the expensive part.

**Why it should go better now.** The teacher is far better. On the 48 practice sessions the planner alone had 81 losses of separation until the final director of 28 November and has 20 to 37 now, at about the real controllers' minutes per arrival, so what is left for a network to learn on top of it is smaller, and what it copies is closer to good controlling. And both earlier attempts kept the hand-written planner underneath: the network only adjusted it. A trained agent has to give the instructions itself.

**Step 1: a network in place of the look-ahead.** The look-ahead's choices are recorded again with today's planner (every look-ahead run already makes them), the network copies them, then flies itself and is corrected where it goes wrong (the look-ahead says what it would have done from where the network got to). Judged on the same 48 practice sessions against the look-ahead and the planner alone. What it buys: a decision in milliseconds where the look-ahead takes about a second of copies a look, and the first trained part of the controller. The planner is still underneath.

**Step 2: a network that gives every instruction.**

- **What it sees**, with no plan from the planner: each aircraft's place relative to the runway and its stack, its height, speed and vertical speed, and what it was last told; the aircraft around it and those ahead of it for the runway; the wind.
- **What it chooses**, every 10 seconds for each aircraft: nothing, which is the answer most of the time, or one instruction: a heading in 5 degree steps, a level in 1,000 ft steps, a speed in 10 kt steps, expedite, hold, leave the hold, or cleared for the approach. The teacher gives about 24 instructions an arrival.
- **How it learns.** First by copying the teacher's instructions on thousands of practice hours: the planner alone flies an hour in about 15 seconds, so a million decisions with their answers cost a few hours of one processor; the look-ahead's corrections are dearer and are added where they matter. Then by flying itself and being corrected, as in step 1, because a copy that drifts a little reaches places the teacher never showed it. Then by practice, from that start, on the benchmark's own score. The safety check stays on throughout, as it does for every controller in the benchmark.
- **How it is judged**: the same practice and test sessions, the same counts and the same merge rule as everything else. First target, no worse than the planner alone; second, the look-ahead; third, the real controllers.
- **Where it is likely to be hard.** The planner's instructions follow from a landing order and landing times it keeps in its head; the network has to work those out for itself. It will be given the planner's landing order as an input at first, and that will then be taken away. Turns onto base and onto the final are a matter of seconds, and a copy is least exact where exactness matters most; being corrected while flying is the answer to that. Everything runs on four processors, so the network stays small (a row for each aircraft, with attention between the rows).

**First things to build**: a recorder of the picture and the teacher's instruction at each step; the network; and a scorer that flies a network through the benchmark's sessions exactly as the look-ahead is flown. The simulator's crews are being made more like real ones first ([above](#how-real-crews-come-down-and-slow-down-when-brought-in-direct-28-november)), because a pupil copies whatever habits the teacher has in the world it was taught in, and slowing every arrival at once is one that real crews would not thank it for.

### The first trained network (29 November)

The [plan for the training stage](#the-training-stage-a-network-that-gives-the-instructions-plan-29-november) asked first for a recorder, a network and a scorer. They are built ([`approach/ai/pupil.py`](../approach/ai/pupil.py)), and a network that gives every instruction itself, with no planner under it, has flown the practice sessions. It lands nearly everything and in quiet hours is level with its teacher; in busy hours it is still a long way off. This is where it stands, and what was learnt getting there.

**What it learns.** Not the moments an instruction is given, but each aircraft's standing instructions: what the teacher has it doing after each 10 second step (on a heading, direct to a stack, holding, cleared for the approach; its level; its speed). Flying, the pupil speaks whenever what it wants an aircraft to be doing differs from what that aircraft has been told. A turn it gives one step late is then still the right answer one step later.

**What it sees.** A row of 47 numbers for each aircraft: its place along and beside the final approach line and relative to the two stacks, height, vertical speed, speeds, heading and track, what it has been told, the wind, its type's approach speed. And seventeen cues worked out from the rows, as a controller reads them off the screen: its miles to go by the usual way round, how many aircraft have less to go, the gaps ahead and behind, a landing time and wait reckoned as an arrival manager would (each aircraft landing no sooner than it can fly there and no sooner than 84 seconds behind the one before), the levels in use in its stack, its room to spare behind the aircraft ahead and how fast it is closing, and the levels of its stack as they have been given out. Attention between the rows. Nothing of the teacher's plan, and not its landing order, which the plan had expected to lend it at first.

**How it speaks.** To one aircraft at a time, as a controller does. At each 10 second step it goes through the aircraft twice, each time in the order of their miles to go: first for what each is to be doing (and an aircraft whose answer to that changes, one leaving a stack or being cleared for the approach, is told everything there and then), then through the others for their headings, levels and speeds. The picture is brought up to date after each instruction, so each is given knowing those just given. And it leaves a standing level alone, and a heading within 15 degrees of the standing one, until the new one is twice as likely to be right, and gives a faster speed only then; a change of what an aircraft is doing, a real turn and a slower speed never wait. All of this came from tracing what went wrong (below).

**The teacher** is the planner alone (the look-ahead is too slow to record thousands of hours from): 100 training hours, 1,594 arrivals, 21.7 instructions an arrival (12,906 headings, 12,189 speeds, 4,311 levels, 1,840 approach clearances, 1,775 expedites, 1,209 directs to a stack, 293 holds). It changes what an aircraft is doing in 7 of every 100 aircraft-steps for headings and for speeds, and 2 for levels and for modes. Recording takes 20 seconds an hour; the first copy trains in 8 minutes on one processor.

**Flying the 48 practice sessions alone** (753 arrivals, scored as the planner alone is; the first minutes of each session, until an aircraft is in the landing sequence, are the planner's for every controller):

| | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Sessions with no loss and no go-around |
| --- | --- | --- | --- | --- | --- | --- |
| The teacher (the planner alone) | 753 | 29 | 14 | 31 | 17.25 | 30 of 48 |
| First copy: 100 teacher hours | 747 | 248 | 242 | 85 | 20.22 | 9 |
| With the order cues | 741 | 256 | 119 | 66 | 19.51 | 15 |
| With 100 disturbed teacher hours as well (below) | 751 | 168 | 103 | 72 | 18.96 | 16 |
| With 60 more, the pupil aboard, and the stack cues | 752 | 102 | 76 | 73 | 18.26 | 17 |
| With 60 more again, and the spacing cues | 753 | 113 | 59 | 78 | 17.94 | 21 |
| The same recordings, speaking to one aircraft at a time, with the stack levels as given out | 747 | 82 | 73 | 69 | 17.99 | 17 |
| And leaving a standing instruction alone until surer of the new one | 751 | **59** | **48** | **60** | 17.86 | 20 |
| With 60 busy hours more, and go-arounds called for practice | 752 | 61 | 50 | 72 | 17.76 | **23** |
| And a slower speed given at once | **753** | 62 | 43 | **51** | 17.62 | 23 |
| After one round of practice against the scores | 752 | **43** | **34** | 53 | 17.44 | **25** |
| After a second round | 752 | 62 | 38 | 54 | **17.39** | 22 |

By traffic: the last pupil taught the old way, the last before practice and the one after a round of it, against the teacher (losses of separation / go-arounds / minutes per arrival):

| Arrivals in the session | Arrivals | With the spacing cues (all at once) | A slower speed given at once | After one round of practice | The teacher |
| --- | --- | --- | --- | --- | --- |
| 12 or fewer | 90 | 2 / 0 / 15.75 | 2 / 0 / 15.65 | 1 / 0 / 15.65 | 0 / 0 / 15.78 |
| 13 to 18 | 243 | 29 / 24 / 17.21 | 14 / 12 / 16.83 | 10 / 9 / 16.67 | 7 / 3 / 16.35 |
| 19 or more | 420 | 82 / 35 / 18.83 | 46 / 31 / 18.49 | 32 / 25 / 18.27 | 22 / 11 / 18.08 |

**On the 120 test sessions** (1,785 arrivals), flown once by the latest pupil alone, to report; nothing about the pupil was chosen on these hours and nothing is learnt from them ([`runs/pupil`](../runs/pupil/README.md)): 1,780 landed, 172 losses of separation, 99 go-arounds and 115 gaps inside the minimum, at 17.68 minutes per arrival. The planner alone, in the [test with the final director](#the-test-with-the-final-director-29-november), landed all 1,785 with 62 losses of separation and 15 go-arounds at 17.50 minutes per arrival: with 12 arrivals or fewer in the session the pupil had 5 losses of separation against the planner's 4, with 13 to 18 it had 24 against 12, and with 19 or more 143 against 46. So it is rather further from its teacher on hours it has never seen than on the practice hours (nearly three times the losses of separation against twice), which is what choosing its flying settings on the practice hours would lead one to expect.

**On live arrivals** (29 November). Shadow mode can now be flown by the pupil in place of the planner and the look-ahead (`python -m approach.live.shadow run --pupil <model>`): it gives every instruction itself, in one process that keeps pace with the clock easily, where the look-ahead needs four. And an hour already shadowed can be flown again offline, in seconds, from the arrivals it handed over, each appearing when it did live, so that nothing is known of an aircraft before then (`refly`). The five live hours so far, [18](#shadow-mode-on-the-live-feed-18-november), [19](#the-second-live-hour-19-november), [25](#the-third-live-hour-25-november), [27](#the-fourth-live-hour-27-november) and [28 November](#the-fifth-live-hour-28-november), were flown again that way by the pupil after its first round of practice, alone, three times each with different crews, and by the planner alone beside it ([`runs/pupil/live_hours_flown_again.csv`](../runs/pupil/live_hours_flown_again.csv)). Losses of separation and go-arounds are totals of the three flights; minutes are from handover to touchdown.

| Live hour (UTC) | Runway | Handed over | The pupil: losses / go-arounds | Minutes per arrival | The planner alone: losses / go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| 18 November, 18:22 | 26L | 14 | 6 / 3 | 17.03 | 3 / 0 | 16.54 |
| 19 November, 10:28 | 26L | 12 | 0 / 0 | 15.12 | 0 / 0 | 15.12 |
| 25 November, 17:09 | 08R | 10 | 0 / 3 | 17.87 | 0 / 0 | 18.01 |
| 27 November, 14:12 | 08R | 19 | 3 / 3 | 17.07 | 2 / 1 | 17.49 |
| 28 November, 16:05 | 08R | 12 | 6 / 5 | 17.06 | 0 / 1 | 16.28 |
| All five, three flights each | | 201 | **15 / 14** | **16.83** | **5 / 2** | **16.73** |

The pupil landed every aircraft in all fifteen flights, 201 of 201, in the same time as the planner to a tenth of a minute. It had three times the planner's losses of separation (15 against 5) and seven times its go-arounds (14 against 2): the same gap as on the practice hours, on traffic neither has seen. The real controllers took 13.5 to 15.3 minutes with these aircraft (the sections linked above), so on live arrivals the pupil stands where its teacher does on time, and the teacher is still two minutes behind.

**Its first hour truly live** (29 November, 16:03 to 17:03 UTC, runway 26L, [`runs/shadow/2026-11-29T1602`](../runs/shadow/2026-11-29T1602); the sixth live hour, and the first with no planner or look-ahead in it). The same pupil flew shadow mode in real time from adsb.fi's feed. Of 191 aircraft that came into the handover region the spotter handed over 17, and they were the hour's 17 real arrivals: none missed, none extra. The pupil landed all 17 with no go-arounds, in 16.8 minutes per arrival from handover to touchdown, giving 466 instructions (17 more were blocked by the safety check), and was never more than 18 seconds behind the clock on a machine busy with other runs. The real controllers took 16.0 minutes with the same aircraft: the smallest gap of any live hour so far, though one hour says little.

| | Aircraft | The pupil | Real controllers |
| --- | --- | --- | --- |
| All arrivals | 17 | 16.8 | 16.0 |
| Held by the real controllers (5 to 7 minutes each) | 3 | 19.1 | 22.4 |
| Not held by them | 14 | 16.3 | 14.7 |

It was a busier hour than the earlier ones: the real controllers held three aircraft, and the pupil held four. With no departures in the simulator the pupil has more of the runway than they had, which is part of why it was quicker with the three they held; with the other fourteen they were a minute and a half quicker.

It had one loss of separation, 2.7 NM and 513 ft, where the real controllers' tracks show none: an arrival from the south-east was cleared straight down to 3,000 ft through the level of another, inbound to the same stack from the east at flight level 70, and the two came together four and a half minutes later. Neither instruction was unsafe when it was given, so the safety check let both through; a controller, or the planner's ladder of stack levels, would have stopped the higher one above the other. The practice hours show losses of this kind as well, in and on the way to the stacks.

**A second live hour, trying before it speaks** (29 November, 18:39 to 19:39 UTC, runway 26L, [`runs/shadow/2026-11-29T1839`](../runs/shadow/2026-11-29T1839); the seventh live hour). The same pupil, this time flying its flight on in copies of the simulator every 30 seconds and trying small changes where a copy showed trouble ([below](#trying-before-speaking-29-november)). The spotter handed over 20 of 154 aircraft, and they were the hour's 20 real arrivals. The pupil landed all 20 with no losses of separation and no go-arounds, in 16.7 minutes per arrival; the real controllers took 16.4 with the same aircraft, with none either, and held nobody (nor did the pupil). Ten aircraft were quicker with the pupil and ten with the real controllers. It made 16 changes after trying, in 19 of its 140 looks that showed trouble ahead, and was at most 41 seconds behind the clock while the copies flew, on a machine busy with four other runs.

One thing went wrong: ten of the sixteen changes were to one aircraft, an Embraer 190 turned and slowed again and again as each change's minute ran out, which took 24.3 minutes where the real one took 20.2 and was outside the radar manoeuvring area for 2.3 of them. The copies did not count leaving the area against a change. They do now (each aircraft taken out of it costs a change as much as a go-around).

**A third live hour with the pupil, in the morning rush** (30 November, 06:32 to 07:32 UTC, runway 26L, [`runs/shadow/2026-11-30T0629`](../runs/shadow/2026-11-30T0629); the eighth live hour). The same pupil, trying before it speaks as the evening before. The spotter handed over 20 of 144 aircraft, and they were the hour's 20 real arrivals. The pupil landed all 20 with no losses of separation and no go-arounds, in 17.0 minutes per arrival; the real controllers took 16.1 with the same aircraft, with none either. Seven aircraft were quicker with the pupil and thirteen with the real controllers, who held nobody; the pupil sent four to a stack. It made 12 changes after trying, in the 12 of its 138 looks that showed trouble ahead, and was at most 66 seconds behind the clock, on a machine busy with other runs.

One landing was closer than the wake rules allow: an A320 was 3.6 NM behind an A350 as the A350 landed, where the minimum is 5 NM (the real controllers' tracks show no such gap). The copies do not count a close landing gap as trouble to try changes for; counting them was tried on the practice hours and cost go-arounds ([below](#trying-before-speaking-29-november)). The same A320 was the pupil's slowest aircraft against the real one, 20.5 minutes against 14.2, and four of the twelve changes were to it.

**A fourth live hour with the pupil, with the 30 November defaults on** (1 December, 06:28 to 07:28 UTC, runway 26L, [`runs/shadow/2026-12-01T0628`](../runs/shadow/2026-12-01T0628); the ninth live hour). The same pupil trying before it speaks, now with the [idle-runway look, the turn-in headings and close gaps as trouble](#wind-on-the-turn-in-and-a-queue-with-nothing-in-front-of-it-30-november). A quieter hour: the spotter handed over 14 of 113 aircraft, and they were the hour's 14 real arrivals. The pupil landed all 14 with no losses of separation, no go-arounds and no landing inside the wake minimum (the closest gap at the runway was 3.2 NM), in 17.5 minutes per arrival. The real controllers took 15.6 with the same aircraft, with none either, and were quicker with 13 of the 14. In a quiet hour they bring aircraft straight in, where the pupil flies the way round it learnt from the planner and sent three to a stack: a 787 took 20.4 minutes with the pupil against 15.0, an A321 17.5 against 12.9. The pupil made 3 changes after trying, in the 3 of its 139 looks that showed trouble ahead; one was a slower speed on the final approach for a close gap, kept until landing. It was at most 23 seconds behind the clock, with the other runs paused while it flew.

One quiet hour says nothing about the rare things the new defaults are for. It does show them doing no harm on live arrivals, and where the time now goes: the [direct routes](#the-planner-where-crews-come-down-and-slow-down-as-real-ones-do-and-its-direct-routes-29-november) real controllers use when there is room.

- **Where it fails is spacing in busy hours.** Its losses of separation are between aircraft low down on the downwind and base legs and on the final, turned in too close behind one another, and in a full stack; its go-arounds are aircraft too close to the one ahead, or never properly on the final. With few aircraft about it now flies nearly as its teacher does: in 90 arrivals the last three pupils have 0, 0 and 2 losses of separation and no go-arounds, where the teacher has none of either, and they are a little quicker.
- **Why a full stack went wrong: it answered for every aircraft at once.** The worst practice session had 33 of the 113 losses of separation, nearly all in one stack, and was traced instruction by instruction. The pupil gave the same level to two or three holding aircraft in the same 10 seconds, then moved them up and down together. Two causes. It could see where the aircraft of a stack were, not which levels had been given out: an aircraft cleared down to 8,000 ft still shows at 9,000. And it answered for all the aircraft from one picture, where the teacher's answers follow from one another: it releases an aircraft from a stack and brings the next one down in the same look, which a picture of the moment before does not show. On hours held back from learning, the level free for an aircraft, worked out from the screen as the planner works it out, tells 1 of the teacher's 43 steps down in a stack when all the aircraft are asked at once, and 34 when they are asked one at a time with the releases first, never wrongly (the other 9 are descents out of the bottom of a stack by aircraft that will not hold). So the pupil now speaks to one aircraft at a time and learns each answer from the picture as it stood when that aircraft's turn came. Taught from scratch on the same 320 hours, it had 82 losses of separation against 113, and 13 in that session against 33.
- **Not fidgeting.** That pupil had more go-arounds (73 against 59), and 6 aircraft never landed. It was giving 31 instructions an arrival where its teacher gives 22: taking a level back the step after giving it, nudging speeds up and down on the final. Leaving a standing level, speed or small heading alone until the new one is twice as likely took the same pupil, with nothing learnt afresh, from 82 losses of separation to 59, from 73 go-arounds to 48 and from 6 not landed to 2, at 24 instructions an arrival. Three times as likely gives the same (60 and 44); five times is far worse (184 losses of separation, 15 not landed): held back that hard, it is late with changes that matter. (The second look tried earlier delayed the steps that can't be taken back; this delays only the small ones that can.)
- **Go-arounds it had seldom been shown.** One quiet practice session has a single arrival. It went around, unstable at 1,000 ft, and the pupil then flew it three times round a circuit a mile wide over the runway and never landed it. The teacher has 14 go-arounds in 48 sessions, so the recordings hold few. From the fourth round, about one arrival in six is made to go around from the final approach in the disturbed teacher flights (214 of 1,310 in that round), for the teacher to be seen bringing it back round.
- **More hours of the same no longer help.** That fourth round left the pupil where it was: 61 losses of separation and 50 go-arounds against 59 and 48, though the aircraft that circled the runway now lands, in 12 minutes. Every loss and go-around of that pupil was then counted by kind. Of the pairs of aircraft at a loss of separation, 24 were both on the final approach, 21 both low down on their way to it, 17 one low and one higher or already on the final, 7 both at middle heights, and 9 in or beside a stack. Of the 50 go-arounds, 23 were too close to the aircraft ahead, 11 passed the threshold without landing, 10 found the runway still occupied and 6 were unstable at 1,000 ft. In one busy session traced pair by pair there were three pairs on the final 3.0 NM apart to the nearest tenth, the one behind closing as the one ahead slowed to land; three pairs turned towards the same place on the final, 2.5 to 2.9 NM apart; and three in or just out of a stack.
- **Showing it less room than there is helps the landing gaps, not the losses.** The teacher plans its landings half a mile outside the minimum and flies them exactly; a copy that aims for the same place less exactly might simply be falling inside it. So the pupil was shown each gap behind the aircraft ahead as half a mile, then a mile, smaller than it was (while flying only; it learns from the true ones). Gaps inside the minimum at the runway fell from 72 to 62 and 52, and go-arounds from 50 to 45 and 46; losses of separation stayed where they were (61, 62, 61), and at a mile it took 0.3 minutes per arrival longer. The losses are not just an aim half a mile too close. It is kept as an option, off.
- **A slower speed given at once.** The steadiness was holding back speed reductions with the fidgets, and a speed reduction is what keeps the one behind off the one ahead. With slower speeds let through at once the same pupil landed all 753, with 43 go-arounds against 50, 51 gaps inside the minimum against 72 and 17.62 minutes per arrival against 17.76; losses of separation the same again (62).
- **What has not moved is the losses of separation: about 60 through all of this.** Half of them are aircraft not yet on the final, turned towards the same gap or across one another. That is the landing order again. The teacher has a plan and keeps to it from one look to the next; the pupil decides afresh every 10 seconds from the picture alone, and nothing holds it to the order it was working to a moment ago. No setting changes that.
- **Practice against the scores: one round helped, a second did not.** The pupil flew 48 busy training hours four times each, drawing now and then one of its answers from those it thought likely instead of taking the likeliest (about one answer in thirty), so that the four flights of an hour differ. The four passes had 100, 89, 91 and 116 losses of separation; the best flight of each hour, taken together, had 37. The pupil then learnt from what it had itself done in those best flights, alongside the teacher's recordings as before. None of that comes from the teacher: it is the pupil's own flying, kept where it scored well. On the practice sessions afterwards it had 43 losses of separation against 62, which over 48 sessions is within chance, so the pupils before and after were also flown, alone and with no drawing, on two more sets of 48 busy training hours that neither had learnt from (losses of separation / go-arounds / minutes per arrival; [`runs/pupil`](../runs/pupil/README.md)):

  | Hours | Arrivals | Before practice | After one round | After two |
  | --- | --- | --- | --- | --- |
  | The 48 practice sessions | 753 | 62 / 43 / 17.62 | 43 / 34 / 17.44 | 62 / 38 / 17.39 |
  | 48 fresh busy hours | 941 | 142 / 82 / 17.93 | 129 / 63 / 17.74 | (practised on in the second round) |
  | 48 busy hours kept aside | 906 | 105 / 62 / 17.63 | 67 / 44 / 17.39 | 86 / 50 / 17.51 |

  Over the three sets together (2,600 arrivals) the first round took the losses of separation from 309 to 239 and the go-arounds from 187 to 141, both beyond chance (95% ranges: 5 to 136 fewer, and 10 to 83 fewer), a fifth of a minute per arrival quicker. A second round, practised in the same way from the new pupil, gave nothing: on the two sets it can be measured on it had 148 losses of separation against the first round's 110 and 88 go-arounds against 78 (within chance, but the wrong way), and more landing gaps inside the minimum than before any practice (157 against 129, beyond chance). Rounds three and four were stopped, and the pupil after one round is the one kept. This kind of practice can only say which whole flight came out best, and the four flights of an hour differ in thousands of instructions, so it says little about which instruction mattered; and a pupil that learns from its own flying learns its own close spacing with it.
- **A memory of the landing times it had in mind did not help either.** A first try at an order it keeps to: for each aircraft the pupil was given the time to landing it had at its last look (while learning, the teacher's own, made 45 seconds or so wrong, now and then minutes wrong, now and then forgotten; flying, its own answer of 10 seconds before). Taught from scratch on the 340 hours whose recordings hold the teacher's landing times, it copies the teacher's instructions on hours held back no better than the pupil without a memory (a release or clearance at the very step in 91% of cases, both), and flying alone it had 68 losses of separation and 47 go-arounds against 62 and 43. A number remembered is not a plan kept to. It is not in the module.
- **Two pupils answering together did worse.** The pupils of the third and fourth rounds, each answer the average of theirs: 86 losses of separation and 16 aircraft not landed. Averaging flattens the answers, and with the steadiness that made the pair late, as asking for five times as likely had.
- **The stack cues took out a kind of loss.** Taught on 200 hours, most of what the pupil still lost was two aircraft holding at one level in the same stack: the levels are what keeps a stack apart, stacks only fill in the busiest hours, and it had seen too few. Given the levels in use in its stack as cues, the busiest practice session went from 37 losses of separation to 11.
- **The spacing cues cut go-arounds and time, not losses.** With the stack losses gone, what was left was on the final approach: two aircraft too close in trail, or one turned on too close behind another. Given its room to spare behind the aircraft ahead and its closing speed, the pupil had 59 go-arounds against 76 and was a third of a minute per arrival quicker, with 21 sessions clean against 17; but it had 113 losses of separation against 102, because the stack losses came back in two busy sessions. That skill is not yet firmly learnt: stacks fill only in the busiest hours, and the recordings have few of them. From the fourth round the disturbed teacher flights are drawn from busy hours only (20 or more real arrivals).
- **The order cues halved the go-arounds** (242 to 119) at the same losses of separation: the order and the gaps are what a controller reads first, and the network was not working them out for itself from the places alone.
- **More hours help the copy directly.** On teacher hours held back, the copy taught on 200 hours gives the teacher's change of level at the very step in 80% of cases against 72% on 100, of speed 72% against 64%, of heading (to 5 degrees) 54% against 47%.
- **Making it wait for a second look made it worse.** Since every look is another chance to take a step too soon, the pupil was made to want a release, a big turn or an approach clearance at two looks running before giving it: 337 losses of separation against 256. Late is worse than early for it, because the teacher is never late, so the pupil has never been shown what to do when it is.

**Correction while flying, and why the plan's version of it made things worse.** A copy drifts: one slip takes it somewhere the teacher never went. The plan was to let the pupil fly, have the teacher mark each step with what it would have done, and learn from the marks. After one round of that the pupil had 2,691 losses of separation in 50 sessions against 163 the round before, and landed 477 of 804. Two things were wrong, and the second is not a bug:

- *The marks were stale.* The teacher only speaks where an aircraft's clearance differs from what it wants. Where the pupil had already given the right instruction the teacher said nothing, the mark stayed at what the teacher had last said, and the pupil was taught to take a right instruction back. Put right: the mark is now the teacher's answer to how things actually stand.
- *The teacher can only answer from inside its own plan.* Once the pupil's order of aircraft differs from the teacher's, the teacher's answers are for a different situation: in three sessions it wanted another level than the aircraft had in 31% of aircraft-steps and another speed in 40%, mostly aircraft the pupil had already brought in, which the teacher still had waiting in a stack at 7,000 ft and wanted back there. A planner whose plan is a history cannot be asked what it would do from somewhere it would never have been.

**Disturbed teacher flights instead.** The teacher flies, so the plan is always its own, and it is knocked off it a little: now and then its next heading, level or speed for an aircraft is kept back for up to 40 seconds, half the time with a wrong one given first, and the steps that can't be taken back (leaving a stack, a turn of 45 degrees or more) are sometimes given 10 to 30 seconds late. The teacher asks again at every look until the aircraft has what it wants, so the recording shows it putting things right, which is exactly what the pupil had never seen. The teacher copes: 81 losses of separation in 1,683 arrivals disturbed, against 78 in 1,594 undisturbed. Taught on 100 such hours with the first 100, the pupil's losses of separation fell from 256 to 168. From the second round on the disturbances are the pupil's own: it rides along, and where it wants an aircraft doing something else than it has been told, that is given for 10 to 40 seconds before the teacher takes the aircraft back, so what the teacher is seen putting right is the pupil's kind of slip (the teacher copes with that too: 56 losses of separation in 836 arrivals). With 60 such hours and the stack cues, 102; with 60 more and the spacing cues, 113 with fewer go-arounds. More rounds are running, from busy hours and with go-arounds called for practice; each ends with the pupil flying the 48 practice sessions alone.

**What it says so far.** A network can give every instruction and land the traffic; copying alone does not make it safe in a queue. The gap to the teacher is the landing order and the spacing that follows from it, and each thing that has closed some of it has been about that: the order cues, more hours, being shown recoveries, and giving its instructions one after another as its teacher does. It now has about twice its teacher's losses of separation (59 to 62 against 29) where the first copy had eight times, and almost none in quiet hours. It is not yet a controller to set beside the planner, let alone the look-ahead (0 to 2 losses of separation on these sessions), and it has only been flown on practice hours. Since the teacher cannot mark the pupil's own flights, the next step is practice on the benchmark's own score from this start, where the pupil meets what its own slips cost, which copying cannot show it, and where it can become better than its teacher rather than a copy of it. A first round of that has taken its losses of separation from 62 to 43 (within chance so far), and more rounds are running. A landing order it keeps to from one look to the next is still wanted; the first try at one, a remembered landing time, changed nothing.

### Trying before speaking (29 November)

Practice by whole flights says which flight came out best, not which instruction mattered ([above](#the-first-trained-network-29-november)). So the pupil was given what the planner has had since 15 November: a look ahead. Every 30 seconds its flight is flown on for five minutes in a copy of the simulator (a fork, as the planner's look-ahead makes them, with crews drawn afresh from what has been seen of each), with the pupil itself flying the copy. Where the copy shows a loss of separation or a go-around, small changes to what the pupil tells the aircraft involved are tried in copies, each with two sets of crews: a slower or faster speed, a level higher, a heading ten degrees to either side, or leaving what the aircraft is doing as it is for now. The change that comes out best is made, if it beats doing nothing by a fifth of a loss of separation, and is held for a minute; then the pupil answers freely again. Nothing of the planner is in it: the copies are flown by the pupil, and the changes are to the pupil's own answers (`python -m approach.ai.pupil fly --trying 2`; `Trying` in [`approach/ai/pupil.py`](../approach/ai/pupil.py)).

**On the 48 practice sessions** (753 arrivals), the pupil after one round of practice, alone and trying before it speaks ([`runs/pupil`](../runs/pupil/README.md)):

| | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Sessions with no loss and no go-around |
| --- | --- | --- | --- | --- | --- | --- |
| The pupil alone | 752 | 43 | 34 | 53 | 17.44 | 25 of 48 |
| The pupil, trying before it speaks | 752 | **2** | **8** | 49 | **17.24** | **40** |
| The planner alone (its teacher) | 753 | 29 | 14 | 31 | 17.25 | 30 |
| The AI of the [29 November test](#the-test-with-the-final-director-29-november): the planner with its look-ahead | 753 | 0 | 1 | 0 | 17.35 | |

Against the pupil alone that is 41 fewer losses of separation (95% range: 23 to 62 fewer) and 26 fewer go-arounds (14 to 41 fewer), both far beyond chance, and a fifth of a minute per arrival quicker (within chance). By traffic: no losses and no go-arounds with 12 arrivals or fewer in the session, none and 3 with 13 to 18, 2 and 5 with 19 or more. It looked 6,003 times, saw trouble ahead in 279 of them and made 196 changes, flying 12,014 copies, two a look on average: a quiet hour of traffic takes a few minutes of one processor and the busiest a quarter of an hour.

It is the first trained controller here that is safer than the planner it learnt from: 2 losses of separation against 29 and 8 go-arounds against 14, in the same time. It is not yet the planner with its look-ahead. It leaves 49 landing gaps inside the minimum where that leaves none (a close gap is not yet trouble it looks for, though it can be asked to), it tries fewer kinds of change, and one aircraft of the 753 was still flying when its session ended. And like the look-ahead it is search at the moment of flying: the network itself is no better than it was.

**On the 120 test sessions** (1,785 arrivals), flown once on 29 and 30 November with the pupil trying before it speaks as settled on the practice sessions, to report; nothing was chosen on these hours and nothing is learnt from them ([`runs/pupil`](../runs/pupil/README.md)):

| | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Sessions with no loss and no go-around |
| --- | --- | --- | --- | --- | --- | --- |
| The pupil, trying before it speaks | 1,763 | 21 | 32 | 99 | 17.54 | 88 of 120 |
| The pupil alone (before its round of practice) | 1,780 | 172 | 99 | 115 | 17.68 | 61 |
| The planner alone | 1,785 | 62 | 15 | 47 | 17.50 | 80 |
| The AI of the [29 November test](#the-test-with-the-final-director-29-november): the planner with its look-ahead | 1,785 | 1 | 0 | 0 | 17.32 | 119 |
| Real controllers | 1,776 | 4 | 14 | | 17.76 | 111 |

Trying takes the pupil's losses of separation from 172 to 21 and its go-arounds from 99 to 32. Against the planner alone that is a third of the losses of separation (41 fewer; 95% range 22 to 62 fewer), but twice the go-arounds (17 more; 3 to 33) and twice the landing gaps inside the minimum, in the same time. Against the planner with its look-ahead it is behind on every count, beyond chance (20 more losses of separation, 32 more go-arounds, 99 more close gaps). The practice sessions flattered it: there it had 2 losses of separation and 8 go-arounds, but its flying settings and its round of practice were chosen and measured on those sessions, and the test has more than twice the arrivals in busy hours.

It broke down in the busiest hour. Twenty of the 22 aircraft that did not land were in one session, the busiest of the 120 (36 arrivals, from 21:34 UTC on 26 October 2026; the busiest practice session has 30): the pupil landed 16, with 5 losses of separation, 643 of its instructions were blocked by the safety check, and the rest of its aircraft were still holding or flying when the session ended. The planner alone landed all 36 with 2 losses of separation in 26.7 minutes per arrival, the planner with its look-ahead with none in 23.8, the real controllers in 18.2; the pupil alone, without trying, landed 31 with 67 losses of separation. Without that one session the pupil trying landed 1,747 of 1,749, with 16 losses of separation and 32 go-arounds.

That hour was then traced, alone and trying (to see what happened; nothing is tuned on it). Either way the pupil keeps up for about an hour and then stops taking aircraft off the stacks altogether. Trying, 17 have landed after 55 minutes, with no losses of separation and no go-arounds; five minutes later all 19 aircraft still flying are holding, ten in one stack and nine in the other up to 15,000 ft, and nothing more lands before the session ends 40 minutes on. Alone, 20 have landed after 65 minutes; then an aircraft goes around a second time, is sent back to its stack and held there at 3,000 ft, and from 75 minutes nothing more lands, with losses of separation in the stacks still mounting (19 by the end). In both, the last aircraft on the approach lands with every other aircraft holding, and the pupil never starts the flow again: with its stacks that full the planner always has aircraft on their way in, so its recordings do not show a full stack with nothing between it and the runway, and nor do they show an aircraft holding below the stack's levels. Trying does not help: a copy flown five minutes on shows aircraft holding safely, and it looks for trouble, not for a runway standing empty. The planner's look-ahead does look for that (it tries taking the lowest aircraft off each stack), and the pupil's will need to. On sixteen sessions drawn from the busiest training hours (up to 33 arrivals in a session, against this one's 36) the pupil alone landed all 378 aircraft, and trying, on the five busiest of them (28 to 33 arrivals), it landed all 149 with 4 losses of separation and 2 go-arounds, where alone it had 25 and 14, in 18.1 minutes per arrival against 19.0. So it is a rare failure, at a load beyond nearly everything it has been taught on, and not what happens whenever an hour is busy.

By traffic (losses of separation / go-arounds / minutes per arrival):

| Arrivals in the session | Sessions | Arrivals | The pupil, trying | The planner alone | The planner with its look-ahead | Real controllers (minutes) |
| --- | --- | --- | --- | --- | --- | --- |
| 1 to 6 | 15 | 60 | 0 / 0 / 15.20 | 2 / 0 / 15.46 | 0 / 0 / 15.44 | 13.47 |
| 7 to 12 | 20 | 205 | 1 / 3 / 16.59 | 2 / 1 / 16.77 | 0 / 0 / 16.73 | 15.88 |
| 13 to 18 | 41 | 633 | 5 / 13 / 16.73 | 12 / 3 / 17.02 | 0 / 0 / 16.88 | 16.34 |
| 19 or more | 40 | 887 | 15 / 16 / 18.50 | 46 / 11 / 18.14 | 1 / 0 / 17.91 | 19.51 |

With 18 arrivals or fewer in the hour it is the quickest of the three simulated controllers, by a seventh to a quarter of a minute per arrival, with 6 losses of separation and 16 go-arounds in 898 arrivals; in the busy hours it loses time as well as safety. By runway it is half a minute quicker than the planner with its look-ahead on 08R (17.72 against 18.28; the real controllers 17.42), with 6 losses of separation and 8 go-arounds there, and slower on 26L (17.40 against 16.58), where the busiest hour is.

So the trained network, trying before it speaks, is safer than the planner it learnt from on losses of separation and no quicker; it goes around too often, leaves close gaps, and cannot yet be trusted with the busiest hours. The controller to beat is still the planner with its look-ahead.

**Close landing gaps as trouble too.** Asked to try changes for a landing gap inside the minimum as well (`--gaps`), with aircraft taken out of the radar manoeuvring area counted against a change (a fault found in the live hour below), the same pupil on the same sessions left 12 such gaps where it had left 49 (37 fewer; 95% range 18 to 58), but had 15 go-arounds where it had 8 (7 more; 1 to 14), with 1 loss of separation against 2 and the same time (17.28 minutes per arrival), looking for trouble in twice as many of its looks (553 against 279) and flying half as many copies again. A go-around is the safe answer to a gap that has gone wrong, so this may be the better trade; but by the rule kept to here (fewer losses of separation and no worse elsewhere) it is not an improvement, and it stays an option. The 120 test sessions are flown without it.

**Live.** The same evening it flew a live hour this way, 20 real arrivals: all landed, no losses of separation and no go-arounds, in 16.7 minutes per arrival against the real controllers' 16.4 ([above](#the-first-trained-network-29-november), "A second live hour"). One of the five recorded live hours flown again this way went from 3 losses of separation and 2 go-arounds to 1 and none.

**Learning from flights flown this way did nothing, as first tried.** The pupil flew 48 busy training hours trying before it spoke (988 arrivals: 13 losses of separation and 25 go-arounds, where alone, on 48 other busy hours, it had 129 and 63 in 941), making 400 changes after trying. What it told each aircraft in those flights was kept as the marks, a change made after trying being the mark at the step where it mattered, and the pupil learnt on from them alongside the teacher's recordings, as in the round of practice. Flown alone afterwards it was no better: 56 losses of separation and 34 go-arounds on the practice sessions against 43 and 34, and 77 and 41 on the hours kept aside against 67 and 44 (together 23 more losses, within chance: anywhere from 13 fewer to 62 more), in the same time. The lesson is a few hundred instructions among two and a half million ordinary ones, each of which counts the same. So for now the gain is in the trying itself, at the moment of flying, and the pupil kept is still the one after a round of practice.

**Nor did making the changed answers count more** (30 November). The pupil flew 48 more busy training hours trying before it spoke (974 arrivals, 972 landed, 7 losses of separation, 26 go-arounds), and this time each answer held after trying was marked as such: 1,965 aircraft-steps in all, 1,140 of them a speed, 405 a heading, 366 a level and 54 what the aircraft was to be doing. It then learnt on as before with those answers counting 100 times as much as any other (`fit --held-weight`). Flown alone it had 46 losses of separation and 27 go-arounds on the practice sessions against 43 and 34, and 66 and 39 on the hours kept aside against 67 and 44: together 2 more losses of separation (anywhere from 31 fewer to 36 more), 12 fewer go-arounds (34 fewer to 10 more) and 0.14 minutes per arrival quicker (0.33 quicker to 0.05 slower), none of it beyond chance ([`runs/pupil`](../runs/pupil/README.md)). A fit with them counting 300 times was not run. One reading, not checked: a held answer fits the minute it was made for, in a flight already going wrong in the pupil's own way, and the same trouble seldom comes round twice.

**What comes next.** The breakdown of the busiest test hour, made to happen on a training hour and worked on there ([below](#wind-on-the-turn-in-and-a-queue-with-nothing-in-front-of-it-30-november)); the go-arounds; and a second thing the copies give for nothing, at every look and for every aircraft, whether trouble was coming, which a network could learn to see for itself.

### Wind on the turn-in, and a queue with nothing in front of it (30 November)

Two ways the pupil breaks down. Both are rare, and both were found or made to happen on training hours, where they can be worked on (the test hours only ever report).

**A storm evening.** Of the 26 go-arounds in the 48 busy training hours flown for the lesson above, 12 were in one hour: 19:00 on 7 December 2024, runway 26L, 13 arrivals, with 58 kt of wind at 3,000 ft from the north, straight across the approach. No other hour in the practice sessions, the hours kept aside or those training hours has more than 34 kt across, from either side. The pupil turns every aircraft onto the same heading to meet the final approach line, 30 degrees off the runway's course, as its teacher did. In that wind an aircraft turned in from the south made a track over the ground only 9 degrees off the course: it met the line 5 miles out, far above the glide path, went around, and did the same on its next approach. The pupil alone landed 12 of the 13 with 12 go-arounds, in 29.2 minutes per arrival. Trying did not help (11 landed, 12 go-arounds): the changes it could try for an aircraft already cleared for the approach were speeds and levels.

The three test hours with as much wind across (47 to 50 kt, on 24 November 2024) have it from the south, which blows aircraft towards the line; there the pupil trying had one go-around in 56 arrivals. So this is one direction of one kind of weather, not wind in general.

**The planner has the same fault, less badly.** Alone on that hour it had 5 go-arounds and a loss of separation, in 21.8 minutes per arrival. Its other headings are aimed again at their target every few seconds, so drift puts itself right; the turn-in heading is said once, and never allowed for wind. A controller allows for drift on a closing heading. With `intercept="track"` the planner gives the heading that makes a track 30 degrees off the course in the wind at the aircraft: no go-arounds, no losses of separation and 16.4 minutes on the storm hour. On ordinary hours the difference is within chance, the planner alone, like for like ([`runs/planner`](../runs/planner/README.md)):

| The planner alone | Arrivals | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| 48 practice sessions, the fixed heading | 753 | 20 | 7 | 18 | 17.34 |
| 48 practice sessions, allowing for wind | 753 | 10 | 3 | 21 | 17.17 |
| 48 busy training hours (the storm hour among them), the fixed heading | 974 | 45 | 23 | 48 | 17.82 |
| 48 busy training hours, allowing for wind | 974 | 44 | 17 | 50 | 17.76 |

Together that is 11 fewer losses of separation (anywhere from 33 fewer to 8 more), 10 fewer go-arounds (24 fewer to 1 more), 5 more close landing gaps (4 fewer to 15 more) and 0.11 minutes per arrival quicker (0.27 quicker to 0.02 slower). Without the storm hour the busy hours come out the same either way. The planner with its look-ahead does not need the option to get through the storm: it landed all 13 with no go-arounds and no losses of separation in 16.5 minutes per arrival with the fixed heading, making 11 changes after looking ahead, and in 16.4 with the option, making none. So the option is off. The look-ahead flown with it on the 48 practice sessions ([`train48_sim5_track`](../runs/lookahead/train48_sim5_track.json)) came out at 16.98 minutes per arrival with 2 losses of separation and 3 close landing gaps, against 17.42, none and 1 for the only flight there was to set it beside (`train48_sim5_turn`). But the two differ in a second setting: the new flight was given the planner as shadow mode has it, which plans expedited descents on a quicker crew (`expedite_rate` p75), and the older one was flown before that was merged. So it does not say what the turn-in heading does. The same planner with the fixed heading is queued (`train48_sim5_heading`), and the option stays off until the two can be set side by side.

**For the pupil, three things were tried.**

- *Trying other turn-in headings: kept.* An aircraft cleared for the approach and not yet on the final approach line is now tried on headings ten and twenty degrees to either side, kept for as long as the copies fly (kept for a minute, as other changes are, the pupil turned it back and nothing was gained). The storm hour flown trying: all 13 landed, no go-arounds, no losses of separation. Tried at first for any trouble such an aircraft was in (a loss of separation or a close gap as well as a go-around), the 48 practice sessions came out a fifth of a minute per arrival quicker (17.02 against 17.24: 0.04 to 0.43 quicker) with 6 go-arounds against 8, but with 5 losses of separation against 2 (anywhere from none to 7 more). So it is kept to the go-around it was made for, as an option (`fly --trying N --turn-ins`; [`runs/pupil`](../runs/pupil/README.md)).
- *Teaching it the headings its teacher gives now: worse.* The recordings were not flown again. At each approach clearance in them the turn-in heading was put as the planner gives it now, worked out from the aircraft's own row (its wind, ground speed and track); against the planner flying with the option, 77 of 78 clearances came out the same. About six in ten turn-in headings changed: an ordinary headwind on the runway is partly a crosswind on a leg 30 degrees off it. The pupil learnt on from those for five epochs. Alone, it flew the storm hour without a go-around, in 16.4 minutes per arrival. But the 48 practice sessions came out worse: 56 go-arounds against 34 (anywhere from none to 47 more), 53 losses of separation against 43, 17.89 minutes per arrival against 17.44. In one session traced, an aircraft abeam the airport was put on a heading away from the line and flew past the runway. One reading, not checked further: every aircraft cleared for the approach in its recordings is flying the fixed heading, so one on a corrected heading is a picture it has never been shown. Not kept.
- *Allowing for the wind as the heading is said: worse too.* The pupil's answer stays what it learnt, and where the aircraft is cleared for the approach the heading said is the one that makes that track in the wind (`fly --turn-in track`); what the aircraft "has been told" stays the pupil's own answer, so its picture is as it learnt it. Alone on the storm hour: all 13 landed, no go-arounds, 16.4 minutes, with half the instructions (340 against 638). On ordinary hours it is no help and probably harm: on the 48 practice sessions 51 losses of separation against 45 and 33 go-arounds against 35, and on the 48 hours kept aside 85 against 66 and 58 against 42 (16 more go-arounds: 1 to 33 more). One reading: the pupil learnt when to turn in from flights whose turn-ins drifted, and has the drift in its timing. The option stays, off.

So the pupil flies as it learnt, and a storm is caught by the trying.

**A queue with nothing in front of it.** In the busiest test hour the pupil stopped taking aircraft off its stacks ([above](#trying-before-speaking-29-november)). That state was made on purpose on a training hour (26 arrivals, runway 26L): for a while every aircraft on its way to a stack or holding was kept holding, so the approach emptied as the stacks filled, and the pupil was then left to itself.

| The pupil on that hour | Holding when left to itself | Landed | Losses of separation | Go-arounds |
| --- | --- | --- | --- | --- |
| Alone, held up from 20 to 40 minutes | 7 | 26 of 26 | 6 | 3 |
| Alone, held up from 12 to 42 minutes | 11 | 26 | 13 | 1 |
| Alone, held up from 12 to 48 minutes | 13 | 5 | 23 | 0 |
| Alone, held up from 12 to 55 minutes | 17 | 5 | 32 | 0 |
| Trying, held up from 12 to 48 minutes | 13 | 5 | 8 | 0 |
| Trying, with the look for an idle runway: nothing on its way in | 13 | 11 | 4 | 0 |
| The look at fewer than three on their way in | 13 | 20 | 1 | 0 |
| The look at fewer than four on their way in | 13 | 24 | 2 | 3 |

With 11 holding the pupil starts the flow again by itself. With 13 it never does: the aircraft go on holding, more arrive, and the losses of separation are in the stacks. Its teacher is hardly ever there: in 100 hours of the planner's own flights, with two or more aircraft holding it has four or more on their way in (on a heading, or cleared for the approach) in 96% of steps and three or more in all but 0.2%; six, typically. So the recordings do not show a queue with nothing in front of it. Trying as it stood does not help either: a copy flown five minutes on shows aircraft holding safely, and it looked for trouble.

**The look for an idle runway** (`fly --trying N --idle`). Where two or more of the pupil's aircraft are holding and fewer than four are on their way in, the lowest aircraft of each stack is tried off it, in copies flown ten minutes: on the heading the pupil thinks likeliest, kept off its stack for five minutes and otherwise the pupil's to fly (it can clear it for the approach). The one that comes out best is taken off, if that is no worse than leaving them all, and no other for a minute and a half. With the look only where nothing at all was on its way in, the flow started again but one aircraft at a time (11 landed). Keeping three on their way in landed 20, and four 24, with the pupil doing most of the releasing itself once it had traffic in front of it again: the look took 5 aircraft off their stacks in the first and 3 in the second. On 48 busy training hours flown trying, the pupil was in that state for three minutes in all, so the look should leave ordinary hours alone; on the 48 practice sessions it took three aircraft off their stacks in all, two of them in the busiest session.

**The practice sessions with both.** The 48 practice sessions flown trying, with the look for an idle runway and the turn-in headings tried for a go-around, in the same two halves as on 29 November so that the crews in the copies are the same until a flight first differs:

| The pupil trying, 48 practice sessions | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| As on 29 November | 752 of 753 | 2 | 8 | 49 | 17.24 |
| With the look for an idle runway and the turn-in headings | 753 | 3 | 5 | 49 | 17.16 |

One more loss of separation (anywhere from none to 3 more), 3 fewer go-arounds (10 fewer to 4 more) and 0.08 minutes per arrival quicker (0.19 quicker to 0.03 slower): no difference beyond chance either way. That is not the fewer losses of separation a change needs to be switched on, so both stay off.

The session with the extra loss of separation (27 arrivals) was flown again both ways, following the aircraft the turn-in headings were tried for. The pupil turned it in late, twice: a turn through 165 degrees from a downwind leg only three miles from the final approach line, which left it six miles south of the line with nine to eleven miles to run, where a heading 30 degrees off the runway's course needs ten. The first time, a level higher was among the changes tried and made, and it was climbed away over the airport. The second time, a heading ten degrees shallower was made: it kept the aircraft short of the line for the whole five minutes of the copies, so they showed no go-around, and it went around half a minute after they ended, at the same moment as in the flight without the change. The loss of separation came ten minutes after that, between two other aircraft on the downwind leg, in a flight that had by then gone differently in small ways. So the turn-in heading did not lead to the loss, as far as a trace can show; but it did nothing useful either, and the copies said it had.

Two faults in the turn-in headings were put right from that. A copy that ends with the aircraft still cleared and not yet on the line now counts as a go-around for that change: the heading has put the go-around off, not put it right. And the headings were being tried for any aircraft whose clearance still stood in the simulator, in place of the usual ten degrees for a minute, even one the pupil had since put on a heading (a heading does not cancel a clearance there); they are now tried only for an aircraft the pupil has cleared, beside the changes of speed and level. The storm hour flown again that way came out as before: all 13 landed, no go-arounds, no losses of separation, with a steeper turn-in heading made for ten of the 13 aircraft (and one approach broken off, as counted below).

**What a copy cannot see past its end.** Following that aircraft, and one in a session where trying for close gaps had turned no go-arounds into two, showed the same fault in other clothes: a change that moves the trouble past the end of the five-minute copy comes out as having cleared it. A level higher for an aircraft turned in too late: it flies on level and goes around half a minute after the copy ends. A slower speed for the aircraft ahead of a close gap: it lands after the copy has stopped looking, so no gap is counted. And two things the copies' other crews did not show. The aircraft ahead, sped up at ten miles to open the gap behind it, went around unstable at 1,000 ft. And a slower speed held for a minute on the final approach was followed by the pupil giving the aircraft its old speed back at six miles, with the same end.

So, within the options: an approach that has not come right when a copy ends (the aircraft still cleared within 6 NM of the runway and off the final approach line, or 1,000 ft above the glide path) counts as a go-around; a pair on the final approach already inside the minimum when a copy ends counts as a close gap; and with close gaps as trouble no faster speed is tried on the final approach, and a slower one stands for as long as the copies fly. The two sessions flown again:

| One session, flown by the pupil trying | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- |
| Session 7 (27 arrivals), as on 29 November | 0 | 1 | 4 | 17.6 |
| With the idle-runway look and turn-in headings as first built | 1 | 1 | 5 | 18.0 |
| With them as they are now | 0 | 0 | 3 | 16.7 |
| Session 19 (19 arrivals), as on 29 November | 0 | 0 | 0 | 16.0 |
| With close gaps as trouble, as first built | 0 | 2 | 0 | 17.2 |
| With close gaps as trouble, as it is now | 0 | 0 | 0 | 16.2 |

In session 7 the aircraft turned in late is now given a heading 50 and then 60 degrees off the runway's course, and lands off its first approach. Two sessions picked because they had gone wrong say nothing about the other 46, so the 48 practice sessions were flown with all of it on: the idle-runway look, the turn-in headings and close gaps as trouble ([`runs/pupil`](../runs/pupil/README.md), `practice_18`).

| The pupil trying, 48 practice sessions | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As on 29 November | 752 of 753 | 2 | 8 | not counted | 49 | 17.24 |
| Close gaps as trouble, as first built (29 November) | 752 | 1 | 15 | not counted | 12 | 17.28 |
| With all of it on, as it is now | 752 | 4 | 4 | 4 | 7 | 17.43 |

Against 29 November that is 42 fewer close landing gaps (26 to 60 fewer: far beyond chance), 4 fewer go-arounds (11 fewer to 2 more), 2 more losses of separation (2 fewer to 6 more) and 0.20 minutes per arrival slower (0.13 quicker to 0.68 slower). The time is all one session, the busiest (28 arrivals, the stacks in use throughout): 30.7 minutes per arrival against 25.1. Without it the two flights take the same time (16.92 and 16.93). The pupil made twice as many changes after trying (399 against 196) and flew half as many copies again.

So the close gaps, which were this controller's commonest fault (one landing in fifteen, and the 3.6 NM behind an A350 in the live hour of 30 November), are nearly gone, and without the go-arounds that trying for them cost at first. But it is not the fewer losses of separation a change needs: 4 against 2. Three of the four were followed. Two (one in session 10, one in session 35) are pairs brought onto the base leg together, 15 to 19 miles out and less than 1,000 ft apart: the pupil saw each coming, made changes for it, and did not clear it. The third (session 10 again) is an aircraft on a heading passing one in a stack. They are the pupil's old faults, in flights that had gone differently from early on because of the changes made for gaps. Nothing in the traces says the new rules made them, and nothing says they did not. All of it stays off, and the choice goes to the user: on these 48 sessions, 42 fewer close gaps and 4 fewer go-arounds, for 2 more losses of separation (within chance) and a slower busiest hour.

**Where the busiest session's minutes go: gaps wider than they need be.** That session flown again both ways, counting landings and measuring each landing gap against its minimum. With the options off it landed four or five aircraft every ten minutes through the busy part, with gaps on average 1.2 NM outside the minimum (4 of the 27 inside it). With them on it landed three every ten minutes, with gaps on average 2.4 NM outside the minimum (none inside, and 13 of the 27 more than 2 NM outside). So with the options on the aircraft land about a mile further apart than they need to. In an hour with room to spare that costs nothing (the other 47 sessions take the same time either way); in one already past what the runway can land, three landings every ten minutes instead of four is a queue that grows. What opens the extra mile is not yet found. It is not the slower speed that stands on the final approach, which was given once in that hour: of the 57 changes made (23 with the options off), 35 were a slower speed or a ten-degree turn for a minute, given to aircraft still on their way to the final approach. The next thing to put right, as any change to these rules is: on the practice sessions first.

**What opens it: a delay a copy cannot see (1 December).** A copy flown for five minutes counts the minutes flown in it. A change hardly alters those unless an aircraft lands inside the five minutes, so a change that makes an aircraft land later, and everyone queued behind it, costs nothing the copy can see: [what a copy cannot see past its end](#wind-on-the-turn-in-and-a-queue-with-nothing-in-front-of-it-30-november), once more. In that session, with close gaps as trouble, trying made 17 changes of heading where it had made 1. Ten degrees for a minute, given to an aircraft on its downwind, also keeps it from being turned in for that minute; one aircraft was 27 NM out before it joined the final approach, with the queue behind it. With the option `fly --to-go` (off) the minutes the aircraft still have to fly when a copy ends count as the minutes flown do. They are reckoned from where each aircraft is, as the network's own cues reckon a landing time: each landing no sooner than it can fly there by the usual way round, and no sooner than its place behind the one before, so a delay to one aircraft in a full queue counts for everyone behind it. The same session flown that way: all 28 landed, with no losses of separation, no go-arounds and no close gaps, in 23.1 minutes per arrival, against 30.7 with the options as they are and 24.7 without them; its landings in each ten minutes of the busy part were 5, 5, 3, 3, 5, 5, against 5, 3, 3, 3, 3, 3. One session shows the cause and not the worth; the 48 practice sessions follow.

**The 48 practice sessions with it, and switched on (1 December).** In the same two halves as before, with the same crews in the copies until a flight first differs ([`runs/pupil`](../runs/pupil/README.md), `practice_21`):

| The pupil trying, 48 practice sessions | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The three options off (`practice_19`) | 752 of 753 | 2 | 9 | 4 | 51 | 17.18 |
| The three options on (`practice_18`) | 752 | 4 | 4 | 4 | 7 | 17.43 |
| With the minutes still to fly counted as well (`practice_21`) | 752 | 4 | 3 | 4 | 5 | **17.02** |

Against the options as they were: the same 4 losses of separation (4 fewer to 4 more), 1 go-around fewer (5 fewer to 3 more), 2 close gaps fewer (7 fewer to 3 more), and 0.41 minutes per arrival quicker (1.02 to 0.05 quicker: beyond chance), quicker in 17 sessions, slower in 10 and the same in 21. There was less to put right, too: 438 looks with trouble against 547, and 344 changes made against 399. It is also quicker than trying with the three options off, by 0.16 minutes per arrival (0.34 to 0.01: beyond chance), which the options alone were not. The losses of separation are in sessions 7 (two), 10 and 29, where they had been in 7, 10 (two) and 35. No more losses of separation and no worse elsewhere is the rule for a change here, so it is on wherever the pupil tries before it speaks (`--no-to-go` for trying as the test of 1 December flew it). The 120 test sessions have not been flown with it. They are flown to report, and will be flown again when there is a network to report on.

**Approaches broken off.** The same trace showed something the scores do not count. An aircraft cleared for the approach and then taken off it (its clearance cancelled, or climbed away before it is on the glide path) flies past the runway and comes round again as one that went around does, and no go-around is counted: only the tower's and the crews' own are. A controller who sees that an approach will not work does break it off, and early is better than a go-around from short final. But it is an approach that failed, and a pupil that tries its instructions first can turn the go-arounds it sees coming into these: a level higher is one of the changes it tries. So the pupil's go-arounds, above all when it is trying, leave out some of its failed approaches. Each flight now counts them (`approaches_broken_off`: an aircraft cleared within the last five minutes flies past the threshold, within 2.5 NM of the final approach line, without landing and without a go-around of its own). On the 48 practice sessions the planner alone breaks off none (it has 7 go-arounds) and the pupil alone 4 (with 35 go-arounds). The pupil trying breaks off 4 as well, with the three options on (and 4 go-arounds) or off (and 9). So trying has not been hiding go-arounds as approaches broken off: it has about as many of those as the pupil alone, and far fewer go-arounds. On the 120 test sessions, with the options on: 3, beside 16 go-arounds.

**Switched on (30 November, evening).** On the user's decision, taken on the recommendation that went with those numbers: the idle-runway look, the turn-in headings and close gaps as trouble are now on whenever the pupil tries before it speaks (`fly --trying N`, and shadow mode's `--trying N`). `--no-idle --no-turn-ins --no-gaps` flies it as the 120 test sessions and the live hours of 29 and 30 November did. It is an exception to the rule for a change here, made knowingly: not fewer losses of separation on the practice sessions (4 against 2, within chance), but 42 fewer close gaps, half the go-arounds, and the two breakdowns cleared.

The morning live hour of 30 November was flown again from its arrivals both ways, with the same crews, to see it work where the live hours are flown. With it on: all 20 landed, no losses of separation, no wake infringements and no close gaps, one go-around, 16.7 minutes per arrival. With it off: two wake infringements and three close gaps, no go-arounds, 17.5 minutes. One hour, so an illustration and no more. Next: the 120 test sessions once, to report (below), and a live hour.

One thing found while checking. The practice flight of 29 November that all of this is set beside (`practice_10`) was flown a few hours before an aircraft taken out of the radar manoeuvring area was made to count against a change; everything flown since has that rule. So the practice sessions were flown once more as the code is today with the three options off (`practice_19`), in the same two halves:

| The pupil trying, 48 practice sessions, today's code | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The three options off | 752 of 753 | 2 | 9 | 4 | 51 | 17.18 |
| The three options on (`practice_18`) | 752 | 4 | 4 | 4 | 7 | 17.43 |

It comes out as the flight of 29 November did (2, 8, 49 and 17.24), so nothing above changes: with the options on, 44 fewer close gaps (28 to 62 fewer) and 5 fewer go-arounds (11 fewer to none), 2 more losses of separation (2 fewer to 6 more) and a quarter of a minute per arrival slower (0.09 quicker to 0.75 slower), all of that time in the busiest session.

**The 120 test sessions with it on (1 December).** Flown once, to report, never tuned on ([`runs/pupil`](../runs/pupil/README.md), `test120_18`). The machine restarted after 77 of the 120 sessions; their rows were kept and the flight carried on from there.

| The pupil trying, 120 test sessions (1,785 arrivals) | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As on 29 November | 1,763 | 21 | 32 | not counted | 99 | 17.54 |
| With the idle-runway look, turn-in headings and close gaps as trouble | 1,784 | 14 | 16 | 3 | 6 | 17.25 |

16 fewer go-arounds (4 to 29 fewer) and 93 fewer close landing gaps (73 to 115 fewer), both beyond chance; 7 fewer losses of separation (18 fewer to 2 more) and 0.29 minutes per arrival quicker (0.85 quicker to 0.07 slower), within it. There are losses of separation in 12 sessions against 15. The busiest hour (36 arrivals), where the pupil had stalled and landed 16, landed all 36 with one loss of separation, in 29.3 minutes per arrival against 41.7: the look for an idle runway took four aircraft off their stacks there, and twelve in the whole test. Without that hour the two flights take the same time (17.00 and 17.04). It costs a quarter more copies (40,110 against 32,035).

So on hours it was never tuned on, the trained network trying is now well ahead of the planner it learnt from on losses of separation (14 against 62), level with it on go-arounds (16 against 15), and leaves almost no close landing gaps. The planner with its look-ahead (1 loss of separation, no go-arounds) is still the controller to beat.

**What else is on main, off.** The planner's `intercept="track"` and the pupil's `fly --turn-in track`; and, from 1 December, everything in the next section.

### The main line brought together, and a network for the realistic world (1 December)

**The direct routes and the realistic world are on main, switched off.** The planner's direct routes (`straight_reach="wide"`, `inbound_speed="own"`) and the simulator's crews that come down and slow down as real ones do (`descents="by_speed"`, `slowing="needed"`) had been on working branches since late November, while the trained network was built on main. They are now on main as options, and the network's `teach` and `fly` take the teacher's settings and the world's (`--planner`, `--descents`, `--slowing`). Nothing is on unless asked for, and that was checked: on the 48 practice sessions the standard planner alone gives the same instructions after the merge as before it, every one, and so do the look-ahead on two sessions and the network alone on four. The first check found one session in 48 that differed. Two rules made for the direct routes were also acting on the standard planner's narrower straight-ins: a plan brought straight in no longer counting the place the aircraft could have been turned in from, and an aircraft brought straight in taking the earliest place among those released that delays nobody. Both are kept to the direct routes. The first is a slip the standard planner has too ([miles that were not there](#the-planner-where-crews-come-down-and-slow-down-as-real-ones-do-and-its-direct-routes-29-november)); it stays as it is there until it has been measured in the world the standard planner flies in, because every result so far was flown with it. Neither question that matters is settled by the merge: whether the direct routes are switched on waits for the look-ahead's flight with the two fixes, which is still being flown, and which world the tests are flown in was the user's to choose ([decided the same evening](#the-realistic-world-is-the-standard-1-december-evening)).

**The teacher and today's network in that world.** Each alone, on the 48 practice sessions (753 arrivals; [`runs/pupil`](../runs/pupil/README.md)):

| | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- |
| The planner alone, today's world | 20 | 7 | 18 | 17.34 |
| The planner alone, crews as real ones | 24 | 10 | 19 | 17.30 |
| The planner alone with the direct routes, crews as real ones | 33 | 9 | 31 | 17.04 |
| Today's network alone, today's world (`practice_15`) | 45 | 35 | 55 | 17.49 |
| Today's network alone, crews as real ones (`practice_20`) | 61 | 48 | 56 | 17.95 |

(The planner here is the planner as it stands. The 29 losses of separation and 14 go-arounds quoted for the network's teacher were flown before the rule of 29 November against turning an aircraft in where it would have to reverse.) With its direct routes the planner alone is a quarter of a minute per arrival quicker (quicker in 37 sessions, slower in 9) and rougher: 9 more losses of separation, 7 of them at the stacks, and 12 more close landing gaps. With its look-ahead those were cleared ([above](#the-planner-where-crews-come-down-and-slow-down-as-real-ones-do-and-its-direct-routes-29-november)). The network was taught where descent rates go by height alone and each crew slows on the final approach at a rate drawn for it. Flown where crews behave as real ones do, with nothing else changed, it has a third more losses of separation and go-arounds and takes nearly half a minute per arrival longer. Real arrivals are that world, by measurement, so this is the distance between what the network was taught on and what it would meet.

**A network taught there, from the teacher with the direct routes.** Built the way [the first](#the-first-trained-network-29-november) was: 100 hours of the teacher alone and 100 disturbed, 60 and 60 with today's network aboard, and a first network fitted on those; then 60 busy hours with go-arounds called for practice and 60 more with that network aboard, and fitted on; then a round of practice against the scores. Training hours only; the practice and test sessions are kept apart as before. It changes no result above and no default. It is a second network, set beside the first on the same 48 practice sessions in that world ([`runs/pupil`](../runs/pupil/README.md), `practice_20` to `practice_26`).

| Alone, 48 practice sessions, crews as real ones | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Today's network | 752 of 753 | 61 | 48 | 56 | 17.95 |
| The new network, first fit | 753 | 76 | 61 | 54 | 17.94 |
| Fitted on, with itself aboard | 753 | 51 | 26 | 49 | **17.25** |
| After a round of practice against the scores | 753 | 50 | 34 | 49 | 17.42 |
| Its teacher (the planner with the direct routes, alone) | 753 | 33 | 9 | 31 | 17.04 |

After its second fit the new network has 22 fewer go-arounds than today's network in that world (41 to 5 fewer) and is 0.69 minutes per arrival quicker (1.15 to 0.28), both beyond chance, with 10 fewer losses of separation (41 fewer to 21 more: within chance). It is quicker in 38 of the 48 sessions: the direct routes have come through. The round of practice did nothing for it (8 more go-arounds and 0.16 minutes slower, both within chance), as the second round did nothing for the first network, so the network of the second fit is the one kept (`pupil_24_realistic_world_direct_routes.pt`).

**Both networks trying before they speak, in that world.** As trying is from 1 December, on the same 48 practice sessions:

| Trying, 48 practice sessions, crews as real ones | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| Today's network (`practice_22`) | 751 of 753 | 4 | 4 | 8 | 6 | 17.20 |
| The new network (`practice_26`) | 753 | 6 | 7 | 0 | 0 | **16.73** |
| For comparison: today's network in today's world (`practice_21`) | 752 | 4 | 3 | 4 | 5 | 17.02 |
| For comparison: the planner with its look-ahead in that world, without and with the direct routes | 753 | 0 and 0 | 1 and 3 | | 1 and 1 | 17.11 and 16.68 |

Two things come out of it. Today's network, taught in the old world, holds up in the realistic one once it tries before it speaks: the same 4 losses of separation, a fifth of a minute per arrival slower (0.19, give or take 0.18), where alone it had a third more losses of separation there. And the new network is quicker than it by 0.47 minutes per arrival (0.67 to 0.26: beyond chance), quicker in 34 sessions and slower in 9, leaves no landing gap inside the minimum (6 fewer: 12 to 1 fewer, beyond chance), lands every arrival and breaks off no approach. It also has 2 more losses of separation (4 fewer to 9 more) and 3 more go-arounds (3 fewer to 9 more), both within chance. On time it is level with the planner with its look-ahead and direct routes, which has no losses of separation. So it is not yet a replacement by the rule used here (no more losses of separation): it is the quicker and tidier of the two, with its losses of separation still to be followed one by one, as the first network's were.

**On real arrivals.** Seven recorded live hours flown again from the arrivals they handed over, each network trying before it speaks, with the same simulated crews (today's network in the old world, as those hours were flown live, and in the realistic one; the new network in the realistic one):

| Recorded live hour | Runway | Arrivals | The real controllers | Today's network, old world | Today's network, crews as real ones | The new network |
| --- | --- | --- | --- | --- | --- | --- |
| 25 November, 17:08 | 08R | 10 | 15.3 | 16.9 | 17.4 | 17.6 |
| 27 November, 14:11 | 08R | 19 | 14.9 | 17.5 | 17.4 | 17.5 (1 go-around) |
| 28 November, 16:05 | 08R | 12 | 14.1 | 18.0 (1 loss of separation) | 16.2 | 18.9 |
| 29 November, 16:02 | 26L | 17 | 16.0 | 17.0 | 18.1 (1 loss of separation) | 17.0 (1 go-around) |
| 29 November, 18:39 | 26L | 20 | 16.3 | 16.0 | 16.0 | 16.0 |
| 30 November, 06:29 | 26L | 20 | 16.1 | 16.5 | 16.6 | 16.6 |
| 1 December, 06:28 | 26L | 14 | 15.6 | 17.6 | 18.1 | 16.4 |
| All seven | | 112 | 15.6 | 17.0 | 17.1 | 17.0 |

Minutes per arrival; every arrival landed in every flight. Over the 112 arrivals the three come out level on time (17.0, 17.1 and 17.0 minutes per arrival; the real controllers 15.6), with one loss of separation each for today's network in either world and none for the new one, which had two go-arounds. Hour by hour it is not level. On 26L the new network is at least as quick every time and clearly quicker on the quiet morning of 1 December (16.4 against 17.6 and 18.1), where the real controllers had been quicker with 13 of the 14. On 08R it is no quicker on two hours and slower on the third (28 November: 18.9 against 16.2 and 18.0), where the arrivals from the south-west that the real controllers brought straight in in 9 to 10 minutes took it 17 to 24. So the direct routes have come through on 26L and not on 08R, where its teacher gains little from them either (the planner alone on 27 November: 17.1 with them, 17.5 without) and where there are fewer hours to learn from (11 of the 48 practice sessions are 08R). The live hour of the evening of 1 December ([below](#the-realistic-world-is-the-standard-1-december-evening)), flown again by the new network: all 19 landed, no losses of separation and no go-arounds, 16.3 minutes per arrival, against today's network's 17.7 live and the real controllers' 15.2. One set of crews an hour: a picture, not a measurement.

**The new network's six losses of separation, followed** (1 December; the five practice sessions that had them, flown again with every look printed). Three are on the base leg (two in session 35, one in session 7): an arrival brought direct to the base leg meets one turning in off its downwind, at the same height, 2.9 NM apart in one case. It is the planner's own loss of [session 24](#the-planner-where-crews-come-down-and-slow-down-as-real-ones-do-and-its-direct-routes-29-november), learnt with the direct routes. Two are near the stacks (sessions 17 and 37): an arrival passing a holder 600 ft below it, and two handed over close together with one cleared down through the other's level. One follows a go-around (session 9): an approach that had not come right, and the aircraft going around came within 3 NM of the one landing behind it. None was a surprise to the network. Its copies showed each from one and a half to five minutes ahead, and it made changes each time, as many as five for one pair. The changes it has to try are small (a speed ten or twenty knots slower, ten degrees for a minute, a level higher), and each either was not enough or cleared the loss in the copies by a small margin that the real crews then did not keep: the last change before the first loss of session 35 came 40 seconds before it and showed no loss in either copy. So what is missing is room, not sight: a copy that passes by a tenth of a mile counts as clear. The first network's losses were found the same way and put right one rule at a time ([above](#wind-on-the-turn-in-and-a-queue-with-nothing-in-front-of-it-30-november)); a margin in the copies is the first thing to measure here, on the practice sessions, by the same rule.

**A margin in the copies: measured, and not adopted** (1 and 2 December). With `fly --margin 0.5`, a pair that comes within half a mile of a loss of separation in a copy, and closer than when the copy began, counts as a loss there (not pairs both on the final approach, whose spacing has its own minimum). Today's network on the 48 practice sessions in the standard world ([`runs/pupil`](../runs/pupil/README.md), `practice_27` beside `practice_22`):

| Today's network trying, 48 practice sessions | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As trying is | 751 of 753 | 4 | 4 | 8 | 6 | 17.20 |
| With the margin | 752 | 3 | 12 | 4 | 1 | 17.45 |

One loss of separation fewer (6 fewer to 4 more: within chance) and 5 fewer close gaps (11 fewer to none), for 8 more go-arounds (1 to 16 more: beyond chance) and a quarter of a minute per arrival (within chance). With the margin there was trouble in 620 looks against 481 and 462 changes were made against 341: more aircraft taken off what they were doing, later, and more approaches that did not come right. The rule is no more losses of separation and no worse elsewhere, and three times the go-arounds is worse, so the margin stays off, and the new network was not flown with it. What the traces show still stands: the changes trying has to offer are too small for a pair converging on the base leg or passing a stack. Counting more misses as trouble only asks more of the same small changes. A change of another kind is what is wanted there (a level held until the other aircraft has passed, as the planner's look-ahead does), which is the next thing to build.

**Level holds among the things tried: measured, and left for the user to choose** (2 December). The change of another kind, built as `fly --trying 2 --level-holds` (off unless asked for). For an aircraft that a copy shows in a loss of separation, and that is descending and not yet on the final approach, trying may also stop its descent for two minutes at the thousand feet just below where it is, or just above, so that it passes over or under the other aircraft; it is weighed in the copies like any other change, and taken only if they come out better. Both networks on the 48 practice sessions in the standard world, each with its own teacher's planner ([`runs/pupil`](../runs/pupil/README.md), `practice_28` beside `practice_26`, `practice_29` beside `practice_22`):

| Trying, 48 practice sessions | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The new network, as trying is | 753 of 753 | 6 | 7 | 0 | 0 | 16.73 |
| The new network, with level holds | 753 | 2 | 3 | 0 | 1 | 16.73 |
| Today's network, as trying is | 751 | 4 | 4 | 8 | 6 | 17.20 |
| Today's network, with level holds | 752 | 2 | 6 | 5 | 7 | 17.13 |

For the new network it is what the traces asked for. The three losses of separation on the base leg are gone (sessions 7 and 35), and one of the two beside a stack (session 37); the two left are the one after a go-around (session 9) and the other beside a stack (session 17). Four losses of separation fewer (9 fewer to none: at the edge of chance), 4 go-arounds fewer (8 to 1 fewer: beyond chance), one close gap more, the same minutes per arrival, and 44 of the 48 sessions with neither a loss nor a go-around against 39.

For today's network, the one kept, it is less clear. Two losses of separation fewer (6 fewer to 2 more), one more arrival landed and three fewer approaches broken off, but 2 more go-arounds (none to 5 more) and one more close gap (4 fewer to 7 more); 0.07 minutes per arrival quicker. Every difference is within chance on 48 sessions. Session by session: the losses of sessions 3, 7 and 21 are gone and session 15's is the same; session 17 (runway 08R, 30 arrivals, the busiest 08R hour) had none and has one with a go-around, and session 10 has a go-around it did not have. Neither has been traced yet, so it is not known whether a level hold caused them or the flight simply went another way after the first change.

By the rule (no more losses of separation and no worse elsewhere) this is not a clear case for today's network: fewer losses, but go-arounds and close gaps no better. So `--level-holds` stays off, the tests in the air fly without it, and the choice goes to the user with a recommendation to switch it on: over the two networks together it is 4 losses of separation against 10 and 9 go-arounds against 11, a loss of separation is the worse event, and the kind of loss it removes (two aircraft converging while one descends through the other's level) is the kind the earlier changes could not reach. The two sessions were then traced:

**Sessions 17 and 10 traced** (2 December; today's network with level holds, flown again as the practice flight flew them, same result). Neither came from an aircraft that had been given a level hold. In session 17 (runway 08R, 30 arrivals) 11 of the 51 changes were level holds. Its loss of separation was an aircraft descending through 7,000 ft past another level at 7,000 ft beside a stack. The copies first showed it 80 seconds ahead, in one copy of the two, and again 20 seconds ahead in both; at that look two pairs were in trouble at once, trying makes one change at a look, and the change it made was a level hold for the other pair (worth more in the copies), so this pair had none. Its go-around was an arrival still at 5,100 ft seven miles from the runway on a short 08R approach, which three changes of height, heading and speed did not bring down in time: the 08R weakness already known, with no level hold in it. In session 10 one change in 19 was a level hold, on an aircraft at 14,500 ft twenty-six minutes before the go-around, which was an arrival brought straight in too high; the flight had simply gone another way.

So the two sessions do not count against level holds, and the recommendation stands. They do show the next limit: one change at a look, when two separate pairs can be in trouble at the same look. Next: a second change at such a look, for a pair the first change does not touch, built as an option and measured the same way.

**A second change at a look, and the trouble in any copy** (2 December; `fly --second-change`, off unless asked for). Built first as the second change alone: where the copies flown with the change made still show other aircraft in trouble, the changes tried for them that were worth making on their own are flown again together with the first, and the best is made too if the two together come out better than the first alone. Session 17 flown again with it, up to its loss of separation, showed the second change being made at the look 20 seconds before the loss, for another aircraft: by then nothing tried for the pair cleared it. What that flight showed was the look a minute earlier. Trying flies one copy to see whether there is trouble at all, and only that copy says which aircraft are in trouble; the other copy, flown to weigh the changes, had shown the pair 80 seconds ahead, and nothing was tried for it because the first copy showed a different pair. So the option now does both: at a look where the first copy shows trouble, the aircraft in trouble in any copy have changes tried for them, and a second change is made where it helps.

Today's network on the 48 practice sessions in the standard world, with level holds and the second change ([`runs/pupil`](../runs/pupil/README.md), `practice_30`):

| Today's network trying, 48 practice sessions | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As trying is | 751 of 753 | 4 | 4 | 8 | 6 | 17.20 |
| With level holds | 752 | 2 | 6 | 5 | 7 | 17.13 |
| With level holds and the second change | 752 | 2 | 5 | 5 | 3 | 17.33 |

Beside level holds alone: the same 2 losses of separation, one go-around fewer, 4 close gaps fewer (8 to 1 fewer: beyond chance), and 0.19 minutes per arrival slower (0.06 quicker to 0.61 slower: within chance). 40 of the 48 sessions flew exactly as before; a second change was made 9 times in all, in 6 sessions. The time is two busy sessions: session 6, the busiest practice hour, at 26.0 minutes per arrival against 21.1 (an hour that has come out anywhere from 21 to 31 from one flight to the next), and session 35 at 19.9 against 18.8, with 44 changes made against 15. Session 17 kept its loss of separation, with its go-around and its close gap gone.

Beside trying as it is: 2 losses of separation against 4, 3 close gaps against 6, one more arrival landed and 3 fewer approaches broken off, for one more go-around and 0.12 minutes per arrival; every difference within chance. By the rule that is still a trade-off for today's network (a go-around more, a little slower), so both options stay off and the choice stays with the user. The new network is flying the same next.

**The new network with both** (2 December; `practice_31`):

| The new network trying, 48 practice sessions | Landed | Losses of separation | Go-arounds | Approaches broken off | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As trying is | 753 of 753 | 6 | 7 | 0 | 0 | 16.73 |
| With level holds | 753 | 2 | 3 | 0 | 1 | 16.73 |
| With level holds and the second change | 753 | 1 | 5 | 0 | 0 | 16.82 |

Beside level holds alone: one loss of separation fewer (the one after a go-around in session 9) and the one close gap gone, for 2 more go-arounds (none to 5 more) and 0.08 minutes per arrival (0.01 quicker to 0.20 slower); 39 of the 48 sessions flew exactly as before, and a second change was made 13 times. Session 17's loss of separation beside a stack is still there, as it is for today's network.

So over the two networks the second change is about even: with it, one loss of separation fewer and 5 close gaps fewer, one go-around more, and a tenth to a fifth of a minute per arrival slower in the busy sessions, where it makes many more changes (session 6: 53 changes against 29 for the new network, 26.0 minutes per arrival against 21.1 for today's). It does not earn its place on these 48 sessions, and it did not clear the loss of separation it was built for. It stays off, with no recommendation to switch it on; level holds are where the gain is (10 losses of separation to 4 over the two networks), and the recommendation to switch those on stands. What session 17 still asks for is seeing the trouble sooner: a look every 30 seconds that flies one copy unless that copy shows trouble will miss a pair that one copy in two shows.

**Level holds switched on** (2 December, the user's decision, put with the tables above and the recommendation). `fly --trying` and the live hours flown by a trained network now try level holds unless told `--no-level-holds`. The 120 test sessions of today's network in the standard world were started before this and fly without them; they are reported as such.

### The realistic world is the standard (1 December, evening)

Put to the user with the numbers above and a recommendation, and decided: **from 1 December tests and live hours are flown where the simulated crews come down and slow down as real ones do** (descent rates that follow the airspeed; slowing on the final approach as hard as it takes, up to a measured limit; both measured from real flights). The reasons given: it is the measured behaviour; the trained network, taught in the old world, holds up in it once it tries before it speaks (the same 4 losses of separation on the 48 practice sessions); the planner with its look-ahead does no worse in it (no losses of separation in either, a third of a minute per arrival quicker); and the direct routes exist only there.

What changes. The commands that fly tests, practice and live hours now fly that world unless told otherwise (`approach.ai.lookahead`, `approach.ai.pupil`, `approach.live.shadow`; `--descents by_height --slowing drawn` flies the old one). The simulator's own defaults are left as the old world, so that earlier scripts fly as they did. Every result above this section was flown in the old world unless it says "crews as real ones", and stays on record as such; nothing is re-labelled. The 120 test sessions are flown again once in the new world, to report, for the planner alone, the planner with its look-ahead, and the trained network trying before it speaks: about two days of the machine.

**The first live hour in it** (1 December, 18:14 to 19:14 UTC, runway 26L, from adsb.fi; [`runs/shadow/2026-12-01T1814`](../runs/shadow/2026-12-01T1814)). Flown by today's network trying before it speaks, as trying is from 1 December. All 19 real arrivals were spotted and handed over, and all 19 landed, with no losses of separation, no wake infringements and no landing gap inside the minimum; one went around, a business jet sent round for closing on the aircraft ahead. 17.7 minutes per arrival against the real controllers' 15.2 on the same 19 aircraft, which they landed with no holding; the network was quicker with 2 of them. It made 11 changes after trying in 157 looks and was never more than 24 seconds behind the clock. So the first hour in the new world is as safe as the hours before it and no quicker: the two and a half minutes to the real controllers are still there on a quiet evening, and they are the direct routes.

What it does not settle. Which trained network is the one kept (the new one is quicker and tidier, with 6 losses of separation to 4 on the practice sessions: not yet). The planner's direct routes were a separate question, settled later the same evening by the look-ahead's flight with the two fixes ([above](#the-planner-where-crews-come-down-and-slow-down-as-real-ones-do-and-its-direct-routes-29-november)): they are in the standard planner for the planner with its look-ahead, whose 120 test sessions in the new world are flown with them.

**The planner with its look-ahead on the 120 test sessions in it** (flown once, 1 and 2 December, to report; [`runs/lookahead/test120_real_direct`](../runs/lookahead/test120_real_direct.json), with the direct routes):

| Planner with its look-ahead, 120 test sessions | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Wake infringements | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| The old world (`test120_sim5_director`, 28 November) | 1,785 of 1,785 | 1 | 0 | 0 | 2 | 17.32 |
| The standard world, with the direct routes | 1,768 | 6 | 1 | 0 | 1 | 16.93 (those that landed) |

It is quicker, as the practice sessions said it would be: 0.37 minutes per arrival for the arrivals that landed (0.22 to 0.52), quicker in 98 of the 120 sessions, and below the real controllers' 17.74 on the same sessions. With the time flown by the seventeen that did not land counted in, it is 17.3, the same as the old world. It is not as safe as the practice sessions said. Seventeen arrivals did not land before their session ended, in seven sessions (five each in sessions 78 and 89, two each in 71 and 113, one each in 38, 80 and 118); the planner alone landed every arrival in those seven. And there were 6 losses of separation against 1 (5 more, where chance alone gives up to about 5): not yet followed. On the 48 practice sessions the same controller had landed all 753 with no loss of separation.

**The arrivals that did not land: an aircraft the planner and the look-ahead each left to the other** (sessions 78 and 89 flown again as the test flew them and followed; diagnosis only, nothing is tuned on the test). An arrival is brought straight in by the direct routes and cleared down to 4,000 ft; a minute later it is too high or too early for its place, and is sent on to its stack after all. Its cleared level is now below the stack, so the planner counts it as below the stack and gives it no stack level (the rule that stopped a stack waiting 40 minutes behind such an aircraft on training session 6). The look-ahead then sees trouble ahead for it and stops its descent at the next level, 12,000 or 13,000 ft, and two minutes later takes that back, leaving the level to the planner. But the planner gives levels only to the aircraft in a stack. Nothing brings it down again: it holds at 12,000 ft for the rest of the hour, the aircraft that arrive after it take the levels above and cannot come down past it, and the session ends with five still holding. The planner alone never stops that descent, and the look-ahead never met a "below the stack" aircraft high up before the direct routes made them; each piece is right by itself.

The mend, built as an option and off until measured (`python -m approach.ai.lookahead --resume-below`): when the look-ahead takes back a level it gave to an aircraft cleared below its stack, the aircraft is given the clearance it had before. It is being flown on the 48 practice sessions beside `train48_real_direct3`; if it is no worse there it is switched on, and the 120 test sessions are flown once more with it, to report beside these. Flown (4 December, `runs/lookahead/train48_real_resume`): the same as without it on every count (753 landed, no loss of separation, 1 go-around, 1 gap inside the minimum, 16.75 minutes per arrival; one session 0.2 minutes quicker, the other 47 the same to the second), as it should be where no aircraft is left stranded. No worse, so it is to be switched on; that waits for the same flights with the speed check as well (`train48_real_resume_speed`, under way), so that the two are switched on together and the test is flown again once.

Sessions 71 and 113 were followed the same way afterwards and are the same: in all four sessions followed, one arrival cleared below its stack, kept at a level by the look-ahead for two minutes, and never brought down again (in session 113 at TIMBA on runway 26L; the other three at WILLO on 08R).

**The six losses of separation, followed** (each test session flown again up to the loss; diagnosis only). They are not one thing.

| Session | Runway | The pair | What happened |
| --- | --- | --- | --- |
| 105 | 26L | two leaving TIMBA together, at 9,000 and 9,800 ft, 2.5 NM apart | Both taken off the stack in the same half-minute and cleared to 3,000 ft at 250 kt. Half a minute later the lower one was told 180 kt; slower, it came down more slowly, and the one above came down onto it. |
| 103 | 26L | the same, at 9,300 and 10,200 ft, 1.2 NM apart | The same: the lower one told 250 kt and then 180 kt 40 seconds later, the higher one still at 250 kt and expediting. |
| 107 | 08R | two on the downwind side, at 4,200 and 5,100 ft, 2.4 NM apart | The higher, faster one's descent to 3,000 ft was blocked three times by the safety check and then let through; it came down faster than the check's one median crew. |
| 101 | 26L | two on base, one from each stack, at 4,400 and 5,100 ft | Converging on the base leg; the turns that would have parted them were blocked as bringing them closer. |
| 12 | 26L | two on base at 3,000 and 3,800 ft | An arrival from the south-east brought direct to base by the direct routes met one turning base from the other side. |
| 46 | 26L | (not seen again) | Momentary: counted as the session flew, and not by the scoring at its end. |

Two of them (105, 103) are a thing the standard world brought and nothing was checking. Where descent rates follow the airspeed, a speed instruction changes how fast an aircraft comes down, and the safety check tests headings, levels and expedited descents for separation but not speeds: in the old world a speed could not close a vertical gap. The planner gave 250 kt and then 180 kt within the minute, to the lower aircraft of two leaving a stack together. The check for it is built as an option, off until measured (`--speed-check`: the safety check's model tests a speed as it tests a level). One (12) has the direct routes in it. The others are of kinds met before (a pair on base from the two sides; a descent the check let through on its median crew).

So the test says three things the practice sessions did not: the stranded aircraft (a fault, mended, being measured), speeds unchecked where they now matter (a gap, a check built, to be measured), and that 48 practice sessions with no loss of separation were a kinder sample than 120 test sessions with six. Nothing above was tuned on the test; both changes are measured on the practice sessions, and the test is flown again once when they are in.

### More data, harder hours, and a network that learns from its own flying (2 December)

The user's direction on 2 December: speed the training up, with more data and more training; test new ways to improve the model, hours harder than real life among them; and bring recursive self-improvement into the method. Three strands follow from it. Each is measured on the 48 practice sessions, which stay real hours and are never learnt from, and anything that changes which network is kept goes by the standing rule.

How the network is taught today, for the record, since the stages before it used reinforcement learning (PPO) and this one mostly does not. The network copies a teacher, the planner, from recordings of the teacher flying training hours. It then flies itself with the teacher watching, and learns the teacher's answer to the situations its own slips got it into. One round of practice against the scores (several tries at each hour, the best kept and learnt from) is in today's network and helped; a second did not. Learning from what trying changed has been tried twice on real hours and gave nothing beyond chance ([above](#trying-before-speaking-29-november)).

**More days.** 30 more days are being fetched from adsb.lol (ODbL), chosen from Gatwick's weather reports for what the data is short of: 16 easterly days (runway 08R), 10 westerly, 4 with a runway change. They are added under a new split name, `train2`, so that the hours the practice sessions are drawn from do not change, and the test days stay as they are. Recordings are made from both (`--splits train,train2`).

The 30 days are in (3 December): 694 more hours and 10,828 more arrivals, so 106 days and 37,086 arrivals are held, and the hours to draw training sessions from go from 963 to 1,610 (from 700 to 1,181 of those with 13 or more arrivals). The real controllers are scored on the new days as on every other (their rows added to `real_controller_hours.csv`; no row already there changed). The practice sessions, the hours kept aside and the test sessions are drawn exactly as before (checked session by session). With them, what every arrival's crew had selected is kept for all 106 days (`data/real/egkk/selected/`), and the reading of the instructions holds over all of them: 186,359 level instructions of which 99.7% were reached or being flown to when the next came, 174,501 heading instructions of which 90% were flown and 84% sit on the 5-degree grid, 98,755 speed instructions of which 91% settled on a round ten knots; 37,033 of the 37,086 arrivals have instructions read.

**Hours harder than any real one.** Of the 700 real training hours with 13 or more arrivals, the busiest has 34, the middle one 20, and only 12 have 30 or more. The trained network's worst hours on the test were the busiest. `teach` and `fly` now take `--hard LOW HIGH` (`approach.data.real_sessions.overlay`): a second real hour on the same runway is laid over each session, every added arrival handed over where and when it really was within its own hour, so that the session carries between LOW and HIGH arrivals. An added arrival handed over within 6 NM, 1,500 ft and 120 seconds of one already there is left out, since two real aircraft from different days in the same place at the same moment are a loss of separation no controller made. No real controllers flew this traffic, so a hard hour has nothing real to be compared with: hard hours are for learning from only. Practice sessions, the hours kept aside and the test stay real hours.

A first trial, the planner alone on three hard hours: 37 arrivals on 26L (all landed, 5 losses of separation, 2 go-arounds, 20.6 minutes per arrival), 34 on 26L (all landed, 6 losses, 4 go-arounds, 19.7) and 35 on 08R (21 landed within the session, 9 losses, 35.2). That is far past what the planner handles cleanly, which is the point of the hours and also a caution: on them the teacher's own flying is not clean, so what the network copies there is how the teacher works under load, and its mistakes with it.

**A network that learns from its own flying, round after round.** The loop: the network, trying before it speaks, flies hours; every answer that trying held back or changed is kept; the network learns on from its own flying with those answers counting more; the new network flies the next round. On real hours this gave nothing twice, and one reading was that a real hour gives too few corrections, each fitted to one moment. Hard hours give many more. Each round is measured on the 48 practice sessions, alone and with trying, and is kept only if it is no worse by the standing rule; the rounds stop when two in a row gain nothing. The seeds for these hours are their own (never the practice sessions' or the kept-aside hours').

The first chain, running from 2 December: the realistic-world network's teacher (the planner with the direct routes) recorded alone on 150 hard hours of 30 to 44 arrivals, and on 100 more with that network aboard making its own slips; the network taught on from those together with what it had before; and the result flown alone on the 48 practice sessions beside the network it started from (`practice_24`: 51 losses of separation, 26 go-arounds, 17.25 minutes per arrival). The work builds on the realistic-world network because, with level holds on, it is level or better than today's on every practice measure (2 losses of separation each, 3 go-arounds to 6, 1 gap inside the minimum to 7, 16.73 minutes per arrival to 17.13).

**The network kept** (2 December, the user's decision, put with those four numbers and a recommendation). From 2 December the network kept is the one taught in the standard world from the planner with the direct routes ([`pupil_24_realistic_world_direct_routes.pt`](../runs/pupil/README.md)), in place of the first network (`pupil_08_practice_round_1.pt`), which stays in the repository with every result it flew. `fly --model kept` and a live hour's `--pupil kept` fly it. A network's teacher now goes with it: the planner's settings are kept in a file beside the network (`<network>.teacher.json`) and used unless others are given, and a network with no such file flies with the first network's teacher, as before. The 120 test sessions under way for the first network in the standard world are finished and reported as that network's; the kept network's own test is flown once, to report, after the changes being measured on the practice sessions are settled.

**The first chain's result** (3 December; [`runs/pupil`](../runs/pupil/README.md), `practice_32` and `practice_33`). The teacher alone on the 150 hard hours: 5,091 arrivals, 4,924 landed within their sessions, 900 losses of separation, 116 go-arounds, about 23 minutes per arrival; with the network aboard, 3,370 arrivals and 1,166 losses of separation. The network taught on from those, beside what it had, on the 48 practice sessions:

| 48 practice sessions, 753 arrivals, all landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- |
| The network kept, alone (`practice_24`) | 51 | 26 | 49 | 17.25 |
| Taught on with the hard hours, alone | 44 | 19 | 45 | 16.97 |
| The network kept, trying before it speaks (`practice_28`) | 2 | 3 | 1 | 16.73 |
| Taught on with the hard hours, trying before it speaks | 0 | 7 | 3 | 16.71 |

Alone it is better on every measure and none of the differences is beyond chance: 7 fewer losses of separation (20 more to 36 fewer), 7 fewer go-arounds (5 more to 19 fewer), 0.28 minutes per arrival quicker (0.03 slower to 0.62 quicker), quicker in 25 sessions and slower in 15. So learning from hours on which its teacher flew badly did not make it worse on real ones. Trying before it speaks, it flew the 48 practice sessions with no loss of separation, the first trained network to do so, where the network kept had 2 (none to 5 fewer); it had 7 go-arounds against 3 (10 more to 1 fewer) and 3 gaps inside the minimum against 1, both within chance, and the same minutes per arrival. By the standing rule that is a trade-off (fewer losses of separation, go-arounds and gaps no better), and which network is kept is the user's decision, so it is put to the user with a recommendation and is not switched. The network is in the repository as `pupil_32_hard_hours.pt`.

**Two more passes, and a wider measure** (3 December). The first pass was repeated twice: 100 more hard hours recorded with the new network aboard, the network taught on, flown alone. On the 48 practice sessions the losses of separation alone went 51, 44, 39, 42 and the go-arounds 26, 19, 17, 16, each step within chance, and 48 sessions could not say which pass was best: two networks flying alone have to differ by twenty-odd losses of separation there before it is beyond chance. So the four networks were flown alone on 192 more sessions drawn as the practice sessions are (the same seed, sessions 48 to 239; nothing is ever learnt from it), 240 sessions and 3,883 arrivals each ([`runs/pupil`](../runs/pupil/README.md)):

| Alone, 240 sessions | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The network kept | 3,881 | 300 | 167 | 311 | 17.24 |
| First hard-hours pass | 3,882 | 209 | 120 | 278 | 16.97 |
| Second pass | 3,881 | 230 | 136 | 308 | 17.01 |
| Third pass (hard hours from the new days too) | 3,883 | 223 | 114 | 299 | 16.92 |

On 240 sessions the first pass is beyond chance on three counts: 91 fewer losses of separation than the network kept (36 to 150 fewer: about 30%), 47 fewer go-arounds (12 to 81: about 28%) and 0.28 minutes per arrival quicker (0.11 to 0.45); the gaps inside the minimum are 33 fewer, within chance. The second and third passes are within chance of the first on every count. So learning from hours harder than any real one made the network itself, with no trying, safer and quicker, and the whole of that came with the first pass: more passes of the same kind do not add to it. The second pass, the best of the three on 48 sessions, was the best by chance, which is what the wider measure was made to tell. From here networks flying alone are compared on the 240.

Trying before it speaks, on the 48 practice sessions, the second pass had 3 losses of separation, 5 go-arounds and 4 gaps inside the minimum (`practice_37`), the first 0, 7 and 3, the network kept 2, 3 and 1: all within chance of one another. With trying the three cannot be told apart on 48 sessions, since trying clears nearly everything whichever network is under it; the first pass needed fewer changes from it (219 against the network kept's 256). A wide measure with trying would take about fifteen hours of the machine and has not been flown.

**A judge of trouble ahead, taught from how each recording went on** (3 December). Every recording already held says how each picture in it turned out: for every aircraft at every step, whether it was in a loss of separation, or going around, at some moment in the next five minutes of the same flight (`approach.ai.pupil.trouble_ahead`: the later steps' rows give the places and heights, and an aircraft is followed from step to step by where it is; nothing is flown again). On a hard-hours recording 7% of aircraft-steps have a loss of separation ahead, on an ordinary one 3%. The network has a head that learns it beside its answers (`fit --risk-weight`).

Two things were measured. First, whether learning to judge trouble makes the network fly better alone: the first hard-hours pass was taught on with exactly the second pass's lessons and the judge as well, and flown alone on the 240 sessions. 211 losses of separation, 111 go-arounds, 16.89 minutes per arrival: level with the first pass (209, 120, 16.97), and beside the second pass, the same lessons without the judge, 19 fewer losses of separation (25 more to 63 fewer), 25 fewer go-arounds (2 more to 54 fewer) and 0.13 minutes quicker (0.00 to 0.25). Not a gain that can be claimed. Second, how well it judges, on flights it has not learnt from, set against what trying's own copies then showed: of a look that found trouble and one that did not, the judge scored the first higher 88% of the time on the 48 practice sessions (5,981 looks, 336 with trouble) and 82% on 12 hard hours (1,885 looks, 651 with trouble). On the practice sessions, looking only where the judge says 0.022 or more would have kept 99% of the looks that found trouble and skipped half of all looks; keeping 95% would skip 59%. On hard hours there is less to skip (14% and 28%): trouble is everywhere.

So the judge does not yet make a better network, and it does tell where looking is worth it. That is what it is for next: looks spent where it points, sooner than every 30 seconds for an aircraft it marks and not at all where nothing is marked, measured with trying on hard hours and on the practice sessions. The network with the judge is in the repository as `pupil_39_judge_of_trouble_ahead.pt`.

### What real crews had selected, and learning from all that trying finds (2 December, evening)

The user asked for a deep look at how networks are trained elsewhere, for methods that would be new for an air traffic controller that is trained and would move this one on. Three surveys were made of the literature (machine-learned air traffic control itself; methods for a network that has a simulator to search with; learning from recorded traffic without the instructions), each reading the papers' abstracts and, for most, their methods. What follows is what they found, what was checked here, and the order of work that comes of it. The papers are cited as the surveys read them; not every one was opened again here.

**Where the project stands.** The surveys found no published trained agent that gives the full set of approach clearances (headings, levels, speeds, holds, the approach) to landing on replayed real arrivals, and no benchmark that scores an agent against the controllers who worked the same aircraft, other than this repository. The nearest large effort, Project Bluebird (NATS, the Alan Turing Institute and Exeter), is en route; its published agents are rules, optimisation, and rules with a search in a stochastic twin ([digital twin](https://arxiv.org/abs/2601.03113), [Mallard](https://arxiv.org/abs/2601.04285), [the controller exams](https://arxiv.org/abs/2601.04288)). Language-model agents have been tried on small sets of conflicts; the best of eleven models in a 2026 benchmark flown closed-loop in BlueSky reached 63.5% task success, weakest where several aircraft had to be handled together ([ATC-Bench](https://aclanthology.org/2026.findings-emnlp.1552/)). A language model as the live controller is not pursued here.

**The instructions the real controllers gave can be read from data already fetched.** Until now the real controllers' tracks were treated as results only. Aircraft broadcast, with their position, the altitude and the heading their crew has selected on the autopilot panel, and adsb.lol's traces carry them; the filter here had kept only the positions. A crew selects the level it is cleared to and, on a radar heading, the heading it is given, so for an arrival the changes in them are close to a record of the controller's level and heading instructions with their times. Checked on 15 July 2026 (one of the new training days): all 412 Gatwick arrivals sent a selected altitude and 398 a selected heading, a reading about every 14 seconds, with about 6 changes of each between handover and landing; the levels selected are the ones Gatwick's controllers give (3,000, 4,000 and 7,000 ft the commonest), and 78% of the selected headings sit on the 5-degree grid. One arrival for 08R read: 14,000, 13,000, 12,000, 11,000, 9,000, 7,000, 6,000, 4,000, 3,000 ft; headings 245, 285, 270, then 355, 045 and 075 onto the final approach; indicated airspeed 250, 220, 180 kt, so the speed instructions show in what was flown though they are not broadcast as selected. `approach.data.selected` reads them for a day's arrivals (only the arrivals' own traces are opened: about a minute a day), and they are being read for every day held.

What it is not: a crew may select ahead of a clearance; a selected heading means nothing while the aircraft follows its route, holds or follows the localiser; speeds, holds and approach clearances have to be inferred from what was flown. So the next step is to turn the readings into instruction events and check them against the tracks (a selected level is followed by a descent to it; a selected heading by a turn onto it) before any network learns from them. The surveys found the nearest published work reconstructs clearances en route from a dataset in which they were recorded ([SCAT](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10293992/)); nothing was found that learns a controller from terminal tracks. The method it would follow is the one used for learning from unlabelled video, with the labels here part real and part inferred ([VPT](https://arxiv.org/abs/2206.11795)).

**Why learning from trying gave nothing, and what is done elsewhere.** Twice the network was taught the answers its trying had changed, weighted up, and twice nothing came of it. The systems that have made a network learn from its own search do three things differently. They teach how every option tried came out, not only the one chosen: in the study that set the two side by side, the network copied the chosen move equally well either way and played clearly stronger taught from all of them ([Expert Iteration](https://arxiv.org/abs/1705.08439)). They do it on the states the network reaches flying alone, not on flights the search has already rescued. And they teach the network to predict how the flight will turn out, which is what carries "trouble ahead" back to the earlier decisions that caused it. One of them is built for the case here, very few look-aheads at each decision ([Gumbel AlphaZero](https://openreview.net/forum?id=bERaNdoegnO); [why counting only what was tried fails](https://arxiv.org/abs/2007.12509)). All of that evidence is from games and control problems with fast simulators and many more decisions than can be flown here, so it is a direction, not a promise.

Until now a look worked out what each change tried would gain and then kept only the one made. From 2 December a flight flown with trying keeps every look whole, beside its steps (`<flight>.looks.jsonl`): what each copy showed ahead (the losses of separation, go-arounds and close gaps and who was in them, the minutes), and at a look with trouble every change tried with its gain. Flying is unchanged (the first practice session flown with it came out as before, row for row). Each copy flown is also a free example for a judge of trouble ahead: the picture at a look, and what happened in the next five minutes ([a safety critic](https://arxiv.org/abs/2010.14603), [Recovery RL](https://arxiv.org/abs/2010.15920)); a hard hour flies about 1,400 copies.

**The order of work.** (1) The real controllers' instructions: read for all days, turned into events, checked; then a network taught from them, measured as every network is. (2) A judge of trouble ahead taught from the looks, used first to say when a look is worth making sooner than every 30 seconds (the loss of separation in practice session 17 was one nobody looked for in time). (3) The network taught from all that was tried, on its own flights, with the judge's reading as part of what it learns. (4) Hours where the network alone fails and the network with trying does not, found on purpose and flown more often, mixed with ordinary hours: a study of driving found training on the hardest cases alone made the easy ones worse ([Bronstein et al.](https://arxiv.org/abs/2212.01375)), and searching the simulator's own randomness for the likeliest failure is how a collision-avoidance system was stress-tested ([adaptive stress testing](https://arxiv.org/abs/1811.02188)). (5) Reinforcement learning on top of the copied network, held near it, which is the one step that goes after the minutes directly ([imitation and reinforcement learning together](https://arxiv.org/abs/2212.11419)); it wants a simulator many times faster than this one, so it waits.

Left aside, with the reason: a learned model of the simulator (there is a simulator; making it faster is the better use of the effort); policies built for demonstrations that disagree with each other, such as diffusion policies and action chunking (the teacher here is one planner); models conditioned on the result wanted (they are known to go wrong where chance decides much of the result, as it does with crews).

One caution from the surveys applies to everything measured here: two losses of separation in 48 sessions are too few to rank two versions of trying by, so versions of the network are to be compared flying alone, where there are fifty, on the same sessions with the same crews.

### Learning from the real controllers: two first tries, neither a gain (3 December)

The instructions read from what crews selected ([above](#what-real-crews-had-selected-and-learning-from-all-that-trying-finds-2-december-evening)) hold up over every day read so far: over the first 34 days (12,128 arrivals), 62,172 level instructions of which 99.8% were reached or being flown to when the next came, 58,345 heading instructions of which 89% were flown and 83% sit on the 5-degree grid, and 32,923 speed instructions of which 91% settled on a round ten knots (`python -m approach.data.real_instructions`). `approach.ai.real_recording` turns a real session into a recording in the teacher's form: each aircraft's row from its real track, and what its controller had it doing (on its way to a stack, holding, on a heading it then flew, cleared for the approach from its last heading before the localiser; its level and speed). Set beside the teacher's recordings, what the network would see matches feature by feature, and the differences are the controllers' own: they step levels down (49 level instructions per 1,000 aircraft-steps against the teacher's 19), give fewer headings (32 against 74) and speeds (22 against 62), and hold more in busy hours.

600 real sessions were drawn from the training days and 507 recorded (93 left out, for a go-around or an arrival on the other runway): 887,040 aircraft-steps, with 45,384 level, 30,095 heading and 21,120 speed instructions. Two networks were taught from them and flown alone on the 48 practice sessions ([`runs/pupil`](../runs/pupil/README.md), `practice_34` and `practice_35`):

| 48 practice sessions, 753 arrivals, alone | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Taught on with the hard hours (`practice_32`) | 753 | 44 | 19 | 45 | 16.97 |
| Taught from the real hours alone, from nothing | 255 | 703 | 767 | 7 | 53.0 |
| `practice_32`'s network taught on with 252 real sessions beside part of what it had | 751 | 49 | 31 | 57 | 17.21 |

**From the real hours alone a network cannot fly.** It knows what a controller does in the situations controllers get into: on real steps it has the controller's own answer as its likeliest for 88% of approach clearances, 70% of the moments an aircraft was taken off a hold and 66% of speeds (44% of levels, 13% of heading changes; these are steps it learnt from, so they flatter it). Flying alone, its own small errors put aircraft where no real controller's aircraft had been, and there it had nothing to go on: its cleared aircraft were on the localiser 6% of the time (82% for the network of `practice_32`) and averaged 50 NM from the runway, because in the real hours every cleared aircraft went on to land and none was ever seen going astray; 44% of its aircraft-steps were spent holding. That is the known weakness of learning from watching alone, and the reason the teacher's recordings include hours where it corrects a network's own slips. There is no real controller to ask what they would have done about a slip.

**Mixed in with the teacher's recordings, the real hours gave nothing.** The second network was no better on any measure (5 more losses of separation, 12 more go-arounds, 12 more close gaps, each within chance; 17 go-arounds against 4 on runway 08R), and what it tells aircraft, and how often, did not change: it did not take up the controllers' way of stepping levels down. Two teachers that answer the same picture differently are not something this network can use by being shown both.

What stands: the reading of the instructions itself, which is new data about how Gatwick's controllers work and a measure of how like them a network is (the network of `practice_32`, shown real pictures, has the controller's answer as its likeliest for 86% of the moments an aircraft was taken off a hold, 45% of approach clearances, 28% of levels, 26% of speeds and 5% of heading changes). What does not: using it as a second teacher in either of the two plain ways. Ways still open, none tried: the controllers' answers as a guide to which change to try first when trying, where the picture is one controllers get into; and their timing of particular instructions (when a hold ends, when the speed comes back) taught to the planner. The line is put down for now and the machine goes back to what has gained: hours harder than real ones, and learning from all that trying finds.

### A round of its own flying, and every change tried in it (3 December, evening)

The third item in the order of work: the network taught from all that trying finds out. A round is flown by the network with trying on hard hours, with every look kept (`fly --trying` writes `<flight>.looks.jsonl`). Round 1 was the network kept, trying before it speaks, on hard hours of 26 to 36 arrivals drawn from the training days; 18 of its 24 hours had been flown when the fits below were made. In the first 17, trying looked 2,623 times, tried changes at 788 looks, about 18 changes a look, and made 668. Of the 13,900 changes tried, 37% came out better than doing nothing by the gain a change needs, and 20% worse by as much. One change a look is made and the rest of what the copies showed had been thrown away.

Two things can be learnt from such a round, and `python -m approach.ai.pupil tried` makes both ready in one file. The flights themselves: the network's own flying with the changes trying made in it. And the tries: for an aircraft and a kind of answer (heading, level or speed) at a look, the answer that stood and each answer tried, with what each gained in the copies. `fit --tried` teaches the network to prefer among them as they came out, a tried answer counting less the gain any change needs, so that where nothing was worth making the answer that stood is the one preferred. Every sixth session of a round is kept out, steps and tries, to measure on. Before any of it, the networks of the day preferred a change worth making to the answer that stood in 6 to 7% of the cases where there was one.

**The first networks taught this way broke, and why.** The round's steps were first taught from the teacher's marks, as a recording's are. Flying alone on the 240 practice sessions the network came out with 647 losses of separation, 490 go-arounds and 20.58 minutes per arrival, 3,777 of 3,883 landed, against 211, 111 and 16.89 with all landed for the same lessons without the round. A second, with the tries counting four times as much, was a little worse again on the 84 sessions it flew. In a quiet hour of 15 arrivals the broken network landed 8: it told aircraft to hold 15 times where the other did once, and gave levels of 8,000 ft and above 79 times against twice. The cause was the marks. In a flight the network flies itself, the teacher's answer for an aircraft is its own plan's, for an hour it would have run another way: it would be holding aircraft the network has already brought in, and its answer stays at odds with what stands for as long as the network does not follow. In round 1's flights the teacher's mark differed from what stood at 42% of aircraft-steps for what the aircraft is doing, 48% for its level and 53% for its speed, against 3 to 8% in a recording the teacher flies. Taught those, the network sent aircraft back to the stacks. The tries had little to do with it. `tried` now keeps what each aircraft had actually been told (a29ef65), and a round's flights with more than one loss of separation are left out by hand: two of round 1's, with 8 and 6.

**Taught as flown, the round changes nothing that can be measured.** Two networks, each the first hard-hours pass taught on with the judge network's lessons and the round's 16 flights (6,522 steps, 3% of the lessons): one with the flights alone, one with the 3,584 tries as well. Alone on the 240 practice sessions:

| Alone, 240 sessions | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The judge network (the same lessons without the round) | 3,883 | 211 | 111 | 304 | 16.89 |
| With round 1 as flown | 3,881 | 218 | 118 | 282 | 16.88 |
| With round 1 as flown and every change tried | 3,881 | 205 | 123 | 299 | 16.94 |

Against the judge network the last has 6 fewer losses of separation (57 fewer to 44 more), 12 more go-arounds (21 fewer to 45 more) and is 0.06 minutes slower (0.08 quicker to 0.21 slower): nothing beyond chance, and the same is true of the one with the flights alone and of the two against each other. On the tries of the three sessions kept out (354 cases, 160 with a change worth making) the network taught the tries preferred such a change 8% of the time, against 4% before, and what it preferred came out no better in the copies than before (0.19 worse than the answer that stood, against 0.17; the best to be had was 1.53 better). A quick fit on the round alone had reached 36% on two sessions kept out; beside a quarter of a million other steps the tries hardly move the network.

So at this size the round teaches nothing, either way. Two reasons are likely, and they point the same way. Sixteen hours are little beside the lessons already held, and a round is dear: an hour of hard traffic with trying takes the machine half an hour to an hour. And what makes a change worth making is what the copies showed, which the picture the network reads does not hold: the judge, reading the same picture, tells a look that finds trouble from one that does not 82 to 88% of the time. A larger round is not being flown for now. The code is on main, used only where asked for; none of the four networks is kept; their flights are in `runs/pupil/` (`wide_240_practice_sessions_round_1_*.csv`). What is kept from it is a rule: a flight the network flew itself is learnt from as it was flown, never from the teacher's marks.

### Trying paced by the judge of trouble ahead (3 December, night)

The second item in the order of work. Trying looks every 30 seconds whatever the traffic. The judge reads, from the picture the network already has, how likely each aircraft is to be in a loss of separation or going around in the next five minutes, and `fly --trying --judge LOW HIGH` paces the looks by it (for a network taught the judge): no look while its highest mark for an aircraft is under LOW, though one every 90 seconds all the same; and where a mark is HIGH or more, a look as soon as 10 seconds after the last, with every set of crews flown to see whether there is trouble and not the first alone. The loss of separation followed on practice session 17 was one that a single copy showed 80 seconds ahead and nobody looked at again until it was too late. Off unless asked for.

Measured on the 48 practice sessions with the judge network, level holds on, the same sessions and crews flown both ways, LOW 0.022 and HIGH 0.15 (the marks that would have kept 99% of the looks that found trouble, and that mark a tenth of looks holding half the trouble):

| 48 practice sessions, 753 arrivals, all landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Looks | Looks that found trouble | Changes made | Copies flown |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A look every 30 s | 1 | 6 | 4 | 16.82 | 6,007 | 347 | 253 | 14,451 |
| Paced by the judge | 0 | 5 | 1 | 16.76 | 5,401 | 604 | 416 | 21,239 |

Paced by the judge the flights are no worse on anything and better by a little on everything: one loss of separation fewer (3 fewer to none), one go-around fewer (5 fewer to 2 more), three close gaps fewer (7 fewer to 1 more), 0.05 minutes per arrival quicker (0.24 quicker to 0.09 slower). None of it is beyond chance: there is too little trouble on the practice sessions with trying to tell two ways of trying apart, which the surveys warned of. What is beyond doubt is the cost. The judge waited out 1,240 looks and made 2,075 sooner than 30 seconds, found trouble at 604 looks where plain looking found it at 347, and flew 47% more copies: a quarter more in the 27 sessions of 17 arrivals or fewer, half as many again in the 17 of 18 to 24, and 72% more in the 4 of 25 or more, where it was also 0.4 minutes per arrival quicker with no close gap against 2. In the busiest of them (30 arrivals) it flew 2,819 copies against 1,001, and with two copies at a time on a shared machine the hour took 58 minutes to fly: at the edge of what could be flown live here.

So on real hours the pacing buys a little safety that cannot yet be told from chance, for half as much work again; it does not save looks, as the judge's first measure suggested it might, because it spends more on the marked aircraft than it saves on the quiet ones. Where it should matter is where trying still loses separation: hard hours.

**On hard hours it is worse where it counts, and stays off** (4 December). The same pair on twelve hard hours of 26 to 36 arrivals asked for (23 to 40 flown; the first twelve of round 1's draw, which the judge network has learnt from none of), 402 arrivals:

| 12 hard hours, 402 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Looks | Changes made | Copies flown |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A look every 30 s | 395 | 0 | 1 | 11 | 20.70 | 1,857 | 415 | 17,678 |
| Paced by the judge | 402 | 6 | 1 | 2 | 21.01 | 3,636 | 1,007 | 43,652 |

Paced by the judge there are 9 fewer close gaps (4 to 14 fewer: beyond chance, and fewer or the same in every one of the twelve hours), and 6 more losses of separation (none to 17 more), for two and a half times the copies. Eleven of the twelve hours had no loss of separation either way. The six are in two hours: one in the hour of 35 arrivals, and five in the hour of 37, the one hour where plain looking let the flow stall (30 of 37 landed, none lost, 30.5 minutes per arrival; with trying it took 16 aircraft off their stacks over the twelve hours, paced by the judge 4). Paced by the judge all 37 of that hour landed, in 28.7 minutes per arrival, with five losses of separation, 419 looks and 8,371 copies: nearly three hours of the machine for one hour of traffic. Where everything is marked the pacing looks every ten seconds and changes something at more than a quarter of its looks, 1,007 changes in twelve hours against 415: a flight steered that often is no steadier for it. By the standing rule (no more losses of separation, and no worse elsewhere) the pacing stays off. What it does show is that close gaps are there to be removed by looking more often, and that is worth having some other way: sooner looks for the aircraft about to land, say, and not for every marked aircraft.

**The networks taught on hard hours, beside the network kept.** The same twelve hours were flown in round 1 by the network kept, with trying as it stands. Like for like, a look every 30 seconds:

| 12 hard hours, 402 arrivals, trying as it stands | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The network kept until 4 December (`pupil_24`) | 402 | 16 | 4 | 12 | 21.43 |
| The first hard-hours pass (`pupil_32`), the network kept from 4 December | 402 | 1 | 3 | 10 | 20.25 |
| The judge network (`pupil_39`: the first hard-hours pass taught on) | 395 | 0 | 1 | 11 | 20.70 |

Sixteen losses of separation fewer (1 to 35 fewer: beyond chance), three go-arounds fewer (7 fewer to 1 more), 0.7 minutes per arrival quicker (1.9 quicker to 0.5 slower), and nine of the twelve hours quicker; against that, the one hour where 7 of 37 were still airborne at the end, which the network kept landed in full with six losses of separation. The networks taught on hard hours were measured before only alone, and with trying on the practice sessions, where the three could not be told apart. This is the first measure with trying where they can: the hard-hours training shows where it was aimed. The first hard-hours pass itself (`pupil_32`) was then flown on the same twelve hours, and it is that pass that did it: every arrival landed, one loss of separation where the network kept had 16 (15 fewer; none to 34 fewer), and 1.2 minutes per arrival quicker (0.3 to 2.0: beyond chance), nine of the twelve hours quicker. In the hour of 37 arrivals it landed all 37 with no loss of separation, where the judge network left 7 airborne and the network kept lost separation six times. Beside the judge network it is within chance on every count. So on hard hours, as alone on the 240 practice sessions, the first hard-hours pass is the better network than the one kept, and nothing taught after it has added to it; it is the one recommended to the user to be kept.

**The network kept from 4 December** (the user's decision, put with the tables above and a recommendation). The first hard-hours pass, `pupil_32_hard_hours.pt`, is the network kept: `--model kept` and `--pupil kept` fly it, with the planner with the direct routes under it as before. The grounds: alone on the 240 practice sessions, 209 losses of separation against 300, 120 go-arounds against 167 and 0.28 minutes per arrival quicker, all beyond chance; with trying on twelve hard hours, every arrival landed, 1 loss of separation against 16 and 1.2 minutes per arrival quicker (beyond chance); with trying on the 48 practice sessions, within chance of the network it replaces (no loss of separation, 7 go-arounds, 3 gaps inside the minimum, 16.71 minutes per arrival, against 2, 3, 1 and 16.73). In this document "the network kept" in anything dated before 4 December means the one it replaces, `pupil_24_realistic_world_direct_routes.pt`, which stays in the repository with its results. Its own 120 test sessions were flown the same day, and a live hour with it (both below).

### The test of the network kept (4 December)

The 120 test sessions (1,785 arrivals; hours never learnt from and never tuned on) flown once by the network kept from 4 December, trying before it speaks as trying stands (level holds on, a look every 30 seconds), in the standard world (`fly --model kept --test --trying 2` at 89046e2; `runs/pupil/test120_41_network_kept_from_4_december_trying.csv`). To report only.

| 120 test sessions, 1,785 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The network kept, trying (4 December) | 1,784 | 1 | 9 | 3 | 16.84 |
| The first network, trying (1 December; the world before crews flew as real ones do) | 1,784 | 14 | 16 | 6 | 17.25 |
| The planner with its look-ahead (standard world) | 1,768 | 6 | | | 16.9 |
| The real controllers, the same hours scored by the same code | 1,785 | 4 | 14 | | 17.8 |

Beside the first network's test, session by session: 13 losses of separation fewer (5 to 22 fewer) and 0.41 minutes per arrival quicker (0.21 to 0.68), both beyond chance; 7 go-arounds fewer (18 fewer to 4 more). 112 of the 120 sessions had neither a loss of separation nor a go-around. The one loss of separation was in a session of 22 arrivals; the one arrival not landed was in a session of 5, with two go-arounds. In the busiest hour of the test, 36 arrivals, where the first trained network landed 16 on 29 November and the first network with its safety nets landed all 36 in 29.3 minutes per arrival with a loss of separation, the network kept landed all 36 in 23.6 with none. Runway 26L took 16.26 minutes per arrival over 67 sessions and 08R 17.58 over 53. Trying looked 15,049 times, made 574 changes and flew 33,097 copies; the safety check held back 858 of the network's instructions.

It is the first time a trained network here has come out ahead of the real controllers' hours on all three counts at once: 1 loss of separation against 4, 9 go-arounds against 14, and 16.84 minutes per arrival against 17.8. What that does and does not say: the real controllers' figures are their real hours, with real crews and everything a real hour holds, scored by the same code, and a loss of separation counted there is the scoring's count, not a finding that a rule was broken; the network's are a simulation of the same arrivals, with simulated crews drawn from how real ones were measured to fly, and with look-ahead copies that take most of a processor each. It is a result on the benchmark, and what the benchmark was built to show; a live hour with this network is the next check on it.

**Where the lead over the real controllers in the average comes from** (4 December, after the live hour below; from the test's rows, nothing flown). Session by session the network was quicker than the real controllers in 41 of the 116 sessions with arrivals and slower in 75, and in the middle session it was half a minute per arrival slower: 0.3 slower on 26L (quicker in 27 sessions of 63) and 1.2 slower on 08R (quicker in 14 of 53). The whole of its lead in the average is in the real controllers' slowest hours. In the 19 sessions where their arrivals took 20 minutes or more each (373 arrivals, 24.8 minutes on average, the slowest 36.8) the network took 17.5. In the other 97 sessions (1,412 arrivals) it took 16.67 against their 15.87, so 0.8 slower. The slowest real hours are on a few days (24 November 2024, 29 December 2024, 23 February 2025 among them), and whatever slowed them is not in the simulation unless it was the wind: low visibility, a runway out of use for a time, what the departures needed. So the average says the network brings a slow real hour's traffic down quickly in a world without the thing that slowed it. It does not say the network flies an ordinary hour quicker than the controllers did: in an ordinary hour they are quicker, by most of a minute, and the live hours say the same. The counts are not touched by this (1 loss of separation, 9 go-arounds). The earlier comparisons of an average with the real controllers' 17.7 or 17.8 in this document rest on the same real hours and are to be read the same way. From here the comparison is given both ways: the average, and the middle session with the number of sessions quicker.

**A live hour with it** (4 December, 15:20 to 16:20 UTC, runway 08R, from adsb.fi; [`runs/shadow/2026-12-04T1519`](../runs/shadow/2026-12-04T1519); the eleventh live hour). The network kept, trying before it speaks as trying stands. The spotter judged 194 aircraft and handed over 22, and they were the hour's 22 real arrivals: none missed, none handed over in error. All 22 landed, with no losses of separation, no go-arounds and no landing inside the wake minimum; the closest gap at the runway was 3.1 NM and every aircraft was stable at 1,000 ft. 17.2 minutes per arrival against the real controllers' 15.2 on the same 22 aircraft, which they too landed with none of the three, and with no holding; the network was quicker with 2 of them. It sent five to a stack (four to WILLO, one to TIMBA), and the largest differences were a 737 MAX that took 18.5 minutes with the network against 10.9, an A320 held at WILLO at 18.8 against 14.4 and a 737 MAX at 16.6 against 12.5. It gave 550 instructions, of which the safety check held back 10, and made 11 changes after trying, in 12 looks of 151 that showed trouble ahead (455 copies flown). It was at most 22 seconds behind the clock, with the other runs paused while it flew.

So the network kept is as safe live as it was on the test, and the gap to the real controllers in an hour they fly without holding is still there: 2.0 minutes per arrival here, 2.4 on 1 December with the network it replaces, on 19 arrivals. That agrees with the test read session by session (above): in an ordinary hour they bring aircraft straight in, and the network still flies the longer way round and uses the stacks. Here it flew 65.9 NM per arrival against their 58.6. The ten arrivals from the east flew 69 NM on average against 66. The difference is in those from the west, which on 08R are on the approach side: the ten from the south-west flew 62 NM on average against 53, and of the two from the north-west one flew 72 NM against 43 and the other 68 against 59.

**Where the minutes go in an ordinary hour: early slowing and height, and the way round from the west** (4 December; from the live hours' own files, the network's track of each aircraft beside the real one, nothing flown). By the miles each aircraft still had to fly, in the live hour above: over the last 30 NM the network's aircraft and the real ones flew at the same speeds (within 4 kt); from 30 to 50 NM to go the network's were 20 kt slower over the ground (254 against 273, 266 against 287), and beyond 50 NM 18 kt slower; and from 15 to 40 NM to go they were 1,500 to 2,000 ft lower. The network told 13 of the 22 to fly 220 kt within six seconds of handover and 8 to fly 250; they were handed over at about 270 kt. That early slowing is about 0.6 minutes per arrival, and the rest of the two minutes is the longer path from the west. The five earlier live hours flown by a network, all on 26L and all with the first network, show the same thing more plainly: its aircraft flew the same miles as the real ones from every direction (within 3 NM, and 7 NM fewer from the north-west) and still took 0.5 to 1.6 minutes longer, at 16 to 31 kt slower at every distance beyond 10 NM to go, which adds up to 1.4 minutes per arrival; that network's teacher slowed every aircraft to 220 kt at once, which the present teacher does only for an aircraft with a wait ahead of it.

So in an ordinary hour the time is not lost at the runway. It is lost far out, by slowing and descending aircraft for a wait that then turns out not to be needed, and on 08R by taking the arrivals from the west round. The real controllers leave an aircraft fast and high until it is plain it must wait. Trying does nothing about this as it stands, since it acts only where its copies show trouble. What follows from it is a look for time: where a look shows no trouble, try leaving an aircraft at its speed, or a shorter way in, and keep the change if the copies come out as safe and quicker.

### Another kind of model: boosted trees for the judge and for choosing what to try (4 December)

The user asked whether other kinds of machine learning (random forests and the like) were worth exploring. The controller is already a neural network, a small transformer, which suits a changing number of aircraft that all bear on one another. Trees suit a table: one row of numbers, one answer. Two jobs here have that shape, and both were tried offline with gradient-boosted trees (scikit-learn's histogram trees, which train in a minute or two on this machine; not a dependency of the project, and nothing of it is in the code), on records already held.

**Trees as the judge of trouble ahead.** Taught the labels the network's judge learns (a loss of separation, or a go-around, in the next five minutes, from how each recording went on), from each aircraft's own row, its order cues and the three aircraft nearest it, on 251,000 aircraft-steps of two recordings. Aircraft by aircraft on recorded sessions kept out, the trees rank an aircraft with a loss of separation ahead above one without 90.7% of the time and the network's judge 88.8%; for a go-around 99.2% and 97.0%. Look by look against what trying's copies then showed, which is what the judge is for: on the 48 practice sessions (5,990 looks, 349 that found trouble) the trees rank a look that found trouble above one that did not 87.0% of the time, the network's judge 87.6%, the two together 89.0%; on the twelve hard hours (1,856 looks, 528 with trouble) 74.4%, 78.5% and 78.3%. The same, within a point or two either way.

**Trees to choose which changes to try.** At a look with trouble trying flies about 17 candidate changes, each with two sets of crews, and on hard hours that is nine tenths of all the copies flown. Trees were taught to predict a candidate's gain from the picture, the candidate, and what the first copies showed (who is in the loss of separation or the close gap, and with whom), on 37,261 candidates from 46 hard-hour flights of four networks, and measured on hours they had not seen. Trying only their best five (a third of the candidates), a change worth making was still found at 87% of the looks that had one on hard hours and 92% on the practice sessions; five picked at random find one at 83 and 84%. The best change is among their five at 51 and 63% of looks, and the gain given up is 0.9 and 0.4 a look where the best averages 4.5 and 3.3. Where there is a change worth making there are usually several, so choosing among them by a model saves little that chance does not, and what it gives up is the best one about half the time.

Neither is worth building in. Two different kinds of model, taught the same thing from the same picture, come out the same: what limits the judge and the choice of what to try is what the picture holds about the next five minutes, not the kind of model reading it. That is the case for spending effort on the looking ahead itself: more computing, and a simulator that flies many copies at once. The user is looking into both. One saving found on the way needs no model: at a look with trouble every candidate is flown with both sets of crews, and most candidates could be judged, and dropped, on the first.

### Sifting the changes tried (4 December)

At a look with trouble, trying flies each of about 17 changes with both sets of crews, and on hard hours that is nine tenths of the copies flown. Trouble is found in the first copy, so a change that does nothing for it with the first set of crews is seldom the one made. With sifting (`fly --sift`, `Trying(sift=True)`), each change is flown with the first set alone, and the second set is flown only for the six that helped most there; the change made is still the best over both sets, by the gain a change needs. Measured with the network kept, trying as it stands, beside the same flights without it ([`runs/pupil`](../runs/pupil/README.md)):

| The network kept, trying | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Copies flown |
| --- | --- | --- | --- | --- | --- | --- |
| 12 hard hours (402 arrivals), as it stands | 402 | 1 | 3 | 10 | 20.25 | 16,064 |
| 12 hard hours, sifted | 402 | 1 | 2 | 9 | 20.20 | 11,120 |
| 48 practice sessions (753 arrivals), as it stands | 753 | 0 | 7 | 3 | 16.71 | 13,437 |
| 48 practice sessions, sifted | 753 | 0 | 8 | 3 | 16.76 | 11,328 |

Over the two sets together it is level: the same losses of separation and go-arounds, one gap inside the minimum fewer, the same minutes, for 31% fewer copies on hard hours and 16% fewer on the practice sessions. On the practice sessions alone it flew 45 of the 48 exactly as before, and the busiest (28 arrivals) came out with a go-around and 1.2 minutes per arrival slower; within chance, but not "no worse elsewhere" on that set, and the saving is in computing, not in how the aircraft are flown. So it stays off. It is the first thing to switch on where copies are what limits a flight: with a look that flies more of them (the look for time below), or on a machine where fewer copies means a look more often.

### A look for time (4 December)

Trying acts only where its copies show trouble, so it never makes the network quicker than its teacher taught it to be, and the live hour of 4 December showed where the teacher's way costs time in an ordinary hour: aircraft slowed at handover for a wait that is then not needed ([above](#the-test-of-the-network-kept-4-december)). With the look for time (`fly --quicker`, `Trying(quicker=True)`), at a look whose first copy shows no trouble, an aircraft 20 NM or more from the runway that the network is about to slow by 20 kt or more (not one holding, on the final approach or going around) is tried left at its speed for three minutes, with both sets of crews, two aircraft at a look, the furthest out first. It is left so if none of those copies shows any trouble and they come out quicker, counting the minutes still to fly when a copy ends.

A first version flew those copies for five minutes, as a look's are. On six practice sessions it came out no quicker (15.80 minutes per arrival against 15.64), with a go-around and a close gap more: an aircraft kept fast reaches the queue sooner, and what that does to the queue comes later than five minutes. The copies of the second version are flown ten minutes, and nothing is made at a look where the copies with nothing changed show trouble that far ahead. On the same six it was quicker in five and the same in one (15.39), with nothing more, so it was flown on all 48 practice sessions beside the same flights without it ([`runs/pupil`](../runs/pupil/README.md), `practice_43`):

| The network kept, trying, 48 practice sessions (753 arrivals) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Copies flown |
| --- | --- | --- | --- | --- | --- | --- |
| As it stands (`practice_33`) | 753 | 0 | 7 | 3 | 16.71 | 13,437 |
| With the look for time | 753 | 0 | 6 | 4 | 16.52 | 16,391 |

0.19 minutes per arrival quicker (0.08 to 0.31, beyond chance), quicker in 27 sessions, slower in 6 and the same in 15, on both runways (26L 16.12 against 16.33, 08R 17.76 against 17.90). It made 136 changes for time in 624 looks for time. A go-around fewer and a gap inside the minimum more, both within chance: the go-arounds of two sessions are gone, and one session has a go-around and a close gap it did not have and another a close gap. It is the first change here that makes the network quicker in the hours where it was slower than the real controllers, and it does a quarter of what those hours need (0.8 minutes per arrival). Beside the real controllers on these same 48 sessions (scored by the same code: all 753 landed, no losses of separation, 3 go-arounds, 17.69 minutes per arrival on average, their slowest hours 22 to 28), the network as it stands is quicker in 21 sessions and a tenth of a minute per arrival slower in the middle one (level on 26L, 0.7 slower on 08R); with the look for time it is quicker in 26 and a tenth of a minute quicker in the middle one (0.1 quicker on 26L, 0.2 slower on 08R). So on the practice hours the look for time brings the network level with the real controllers in an ordinary hour; what is left is on 08R. By the standing rule it is not "no worse elsewhere", one close gap being more, so it is put to the user, not switched on. Being flown before that: the twelve hard hours with it (heavy traffic, where an aircraft kept fast has most to run into), and the 48 practice sessions with it and sifting together (sifting takes back most of the copies it adds).

### Where a look-ahead copy's time goes, and the safety check's prediction compiled (4 December)

The user asked what would make the simulation faster. Measured on a copy of five minutes with 11 aircraft, in the busiest practice session (processor time, by where it is spent):

| A look-ahead copy of 300 s | Before | With the prediction compiled |
| --- | --- | --- |
| The whole copy | 3.25 s | 1.76 s |
| The safety check (of which its prediction of how each crew will respond) | 44% (41%) | 5% (1%) |
| The simulator, BlueSky, stepping | 20% | 35% |
| The network deciding (of which its own sums) | 19% (8%) | 30% (13%) |
| The simulated pilots | 10% | 18% |
| The picture every controller sees, made again | 9% | 14% |
| The teacher's marks, which a copy does not need | 6% | 11% |
| The wind looked up | 6% | 10% |

So the simulator itself is a fifth of a copy, not the half it is of a flight with no copies (a copy steps it once a second, the flight twice). A step of BlueSky costs nearly the same for 10 aircraft or 110 (0.7 ms; 1.3 ms for 410; 1.7 ms for 810), so many copies flown as one simulator would make that fifth nearly free; but everything around it (the pilots, the safety check, the controller) is written for one world, and rewriting it for many would be weeks of work on the part that has to be right, for a fifth. Not done.

The time was in the safety check. For every instruction it reviews it predicts the next two minutes twice, with and without the instruction: 48 short steps over the dozen aircraft in view, about 80 predictions in a copy. Written in numpy that is some 3,000 calls on arrays of a dozen numbers, nearly all of it overhead. It is now written out one aircraft and one step at a time and compiled (`approach/response_fast.py`, with numba, which was already installed here; without it the numpy version runs as before): 0.12 ms a prediction against 7.8 ms, 64 times quicker. The two agree to the last few bits: over 16,107 predictions on the traffic of three practice sessions (as it is and with a heading, a level, a speed or an expedite for one aircraft; the typical pilot and 16 drawn ones with wind and speed errors; descent rates by height and by airspeed) the largest difference was 4 millionths of a millionth of a foot. Four practice sessions flown with it by the network kept, trying, came out the same as before in every column, in 115, 165, 249 and 117 seconds against 194, 250, 470 and 202. A copy takes a little over half the processor time it did, and finds the same trouble.

What is left in a copy has no one large piece. The next two cheap ones are the teacher's marks, which a copy computes and throws away, and the picture of the traffic, made three and a half times a second where once would do. Beyond those it is the simulator and the network, and the way to more is more processors: every flight and every copy is its own process, so a machine with 32 cores would fly these measures about eight times as fast as this one with 4.

### A look for a way straight in, and how real crews come down on a short route (4 and 5 December)

In the live hour of 4 December the twelve arrivals from the west, landing on 08R, took 16.6 minutes each with the network against the real controllers' 13.8, and flew 63 NM against 53. The network sends such an arrival on east to its stack and back along a downwind, as its teacher does. The real controllers brought six of the twelve in by a short way, 41 to 48 NM of track from the handover and 11 to 13 minutes: the five of them from the south-west were turned north onto a short base about 12 NM out.

**The look.** With `--way-in` (off) the network's trying looks for a way straight in at a look that shows no trouble. An arrival on its way to a stack, 15 NM or more out on the approach side and 25 NM or more from the runway, is tried in copies on a heading straight to a place on the final approach line 12 to 16 NM out (and to one 4 NM further), kept off its stack and left at its speed for three minutes; the network turns it onto the line and clears it itself. The copies are flown fifteen minutes, until it should have landed. It is brought in so only if that is as safe with two sets of crews (no more trouble than with nothing changed, and none this aircraft is in), quicker, and still right with two more sets of crews.

| The eleven practice sessions that land on 08R (those flown) | Sessions | Minutes per arrival, as it stands | With the look | Go-arounds | Brought straight in |
| --- | --- | --- | --- | --- | --- |
| First version: no trouble at all allowed in any copy | 8 | 17.41 | 17.23 | 0 and 0 | 4 in 53 looks |
| Second: no more trouble than with nothing changed | 6 | 17.23 | 16.93 | 0 and 0 | 5 in 38 |
| Third: arrivals told nothing yet are tried too | 10 | 17.53 | 17.38 | 0 and 2 | 9 in 68 |
| Fourth: it must come right with two more sets of crews | 11 | 17.90 | 17.79 | 1 and 2 | 5 in 90 |

No losses of separation in any. Two sessions gain about a minute an arrival or more whenever an aircraft is brought straight in; one loses in both versions that flew it, with go-arounds by aircraft brought straight in whose own crews came down slower than the crews drawn for the copies. Not a clean gain, so it stays off. The live hour flown again offline: 17.18 minutes as it was flown, 17.16 with the look for time, 16.72 with the way straight in (third version) and 16.50 with both, every arrival landed and no trouble in any; the arrivals from the west 16.68 as flown and 15.72 with both, against the real controllers' 13.86.

**Why so few are brought in.** Most arrivals from the south-west for 08R are handed over near FL150 with about 40 NM of track to touchdown by the straight way: 370 ft or more above the airfield for each NM of it, steeper than a 3 degree path (318 ft). In the copies they ended some 2,000 ft high and went around, or left the area they may be vectored in. So how real crews come down on that route was looked at.

**The real crews of the live hour.** The six on the short way were handed over at FL134 to FL148, already descending at 1,000 to 3,900 ft/min at 290 to 355 kt over the ground. They stayed 265 to 390 ft above the airfield for each NM still to fly all the way down, two of them above 325 ft throughout, still at 240 to 280 kt over the ground with 20 NM to go, and came down from 7,000 ft to 3,500 ft at 1,100 to 1,700 ft/min. The simulated crews flying the same aircraft for the network were as low as the real ones for the first two or three minutes where they were left at their speed; where the network slowed one at once, it was over 2,500 ft higher than the real one five minutes on.

**Across the training days** (46 days, 16,000 arrivals) crews come down faster the shorter of distance they are. Each flight's rate while descending with 16 NM or more still to fly, brought to the usual airspeed for its height:

| Higher above the airfield, for each NM still to fly, than | 3,500 to 7,000 ft: flights, median (quickest tenth) | 7,000 to 11,000 ft | 11,000 to 16,000 ft |
| --- | --- | --- | --- |
| 320 ft | 2,035: 881 ft/min (1,457) | 1,220: 1,288 (1,843) | 753: 1,658 (2,561) |
| 350 ft | 472: 922 (1,557) | 313: 1,422 (2,075) | 214: 1,789 (2,767) |
| 380 ft | 42: 1,036 (1,513) | 65: 1,431 (2,072) | 39: 1,999 (2,606) |
| All descents (as the simulated crews are drawn) | 783 (1,118) | 1,010 (1,536) | 1,287 (1,977) |

**The simulator's expedite between 3,500 and 7,000 ft was no expedite.** A simulated crew told to expedite comes down at the rate real arrivals reach when short of distance, never slower than its usual rate. Short of distance was measured as higher than 300 ft for each NM still to fly, wherever the aircraft is. Between 3,500 and 7,000 ft that takes in 8,530 of the 16,000 arrivals, most of them already on the final approach, where every aircraft is on a 3 degree path and slowing down (their median airspeed is 183 kt): a median 734 ft/min, slower than the usual 783, so that an expedite changed nothing below 7,000 ft. Measured again with the final approach left out (higher than 320 ft for each NM, with 16 NM or more still to fly: the first row above), the median is 881 ft/min and the quickest tenth 1,457 where it was 1,088; higher up the two measures agree (1,288 and 1,286; 1,658 and 1,664). The new figures are in `data/real/egkk/response.json` beside the old ones (`descent.short_far_by_height_ft`; `python -m approach.data.response` measures both, and every figure that was there is unchanged to the last digit). The simulated crews still draw their expedite from the old ones: drawing from the new is a change to the simulated world, on trial on a branch, and the user's to decide.

**What the copies show with an expedite** (one practice session on 08R, four arrivals from the south-west each tried at its handover, two sets of crews):

- One handed over at 11,955 ft (283 ft for each NM of the straight way): straight in works in every copy as the look tries it, and lands two minutes sooner.
- One handed over level at 14,900 ft and 283 kt (368 ft for each NM): with its speed kept alone it goes around in every copy. Told to expedite as well, it comes down at about 2,650 ft/min while it keeps that speed and lands after 579 to 601 seconds against 933: five and a half minutes sooner. It then arrives too close behind the heavy ahead in most copies, so this one would still be turned down.
- Two more (382 and 386 ft for each NM; one slower at its handover, one that would meet the line at 60 degrees) fail whatever is added.
- Tried again each minute after the handover, on any heading up to a right angle to the line: once the network has slowed an arrival to 220 kt near FL120, as its teacher does at handover, it comes down at about 800 ft/min (up there the rate goes with the square of the airspeed), the way in gets steeper minute by minute (390, then 410, then 430 ft for each NM) and never opens again.

So a way straight in for a high arrival has to be taken at the handover, with the speed kept and an expedited descent, which is what the real crews are seen to fly. The versions that follow do that (next section).

**A caution on the measure.** Where no aircraft was brought straight in, a session came out the same as without the look to the last digit. Where one or two were, the session moved by up to 1.4 minutes an arrival either way, as much as 29 aircraft-minutes, several times what the one aircraft could itself gain or lose: one change early in an hour changes the hour. Eleven sessions cannot show a gain of a few tenths of a minute beyond chance, so the look will be judged first on its losses of separation and go-arounds, and on the live hours flown again.

### Kept fast and coming down from the handover (5 December)

**The fifth and sixth versions of the look for a way straight in.** The fifth adds an expedited descent to a way in steeper than 250 ft for each NM. On practice session 14 it brought in an arrival at 355 ft for each NM that the fourth could not; the ones a little steeper (368 to 384 ft) failed with one set of crews or another, and the try two minutes later was steeper every time (400 ft and more), the network having slowed the aircraft by then. So the sixth does not give a steep arrival up: where a way in steeper than 340 ft for each NM is turned down at the first try, the aircraft is left at its speed and told to expedite for three minutes on the way it is already going (it "runs on"), where copies show that as safe as leaving the network to it and no slower, and is tried again.

| The eleven 08R practice sessions, 182 arrivals | Minutes per arrival | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- |
| As it stands | 17.90 | 0 | 1 | 1 |
| As it stands, nothing changed but the draws | 17.75 | 0 | 1 | 1 |
| The fourth version | 17.79 | 0 | 2 | 1 |
| The sixth version | 17.47 | 0 | 2 | 0 |

In session 14 the sixth version made no turn straight in at all and still came out at 15.1 minutes per arrival against 16.5: four high arrivals were left to run on. Most of the gain is there. The network slows a high arrival to 220 kt at once, as its teacher does, and its teacher lengthens the way in of an aircraft that is high; an arrival kept fast and coming down is lower when its turn comes, and is turned in sooner. Over the eleven sessions 23 arrivals were left to run on and 9 were brought straight in.

**The expedite in the look for time as well** (`--hurry`: above 10,000 ft an aircraft left at its speed is also told to expedite). On six practice sessions it came out at 15.63 minutes per arrival against 15.62 with the look for time alone and 16.13 as it stands: it added in the one 08R session (15.4 against 15.8) and nothing in the five on 26L. It stays in the code, off; the run-on covers the arrivals it helps.

**A fault in the measure, found by one slow session.** Session 45 came out slower with every version (19.3 to 20.3 minutes per arrival against 18.7). In one of those flights the hour had gone a different way nine minutes before the only change was made. The extra sets of crews a way in must come right with were drawn from the same stream the looks draw their crews from, so a way in tried and turned down changed the crews of every later look. They are now drawn from each look's own draws, and a flight with the look is the same as one without it until an aircraft is brought in or left to run on. With that put right, on ten of the sessions: 17.66 minutes per arrival against 17.94, 2 go-arounds against 1, no gap inside the minimum against 1, quicker or level in eight sessions and slower in two. Session 45 as it stands with other draws is 19.0, so some of its difference is chance; and where the only change in an hour was one run-on ten minutes in, a go-around forty minutes later is the hour having gone a different way, not the run-on.

**On 26L the look does next to nothing.** Ten practice sessions that land on 26L (202 arrivals): 15.95 minutes per arrival against 16.02, a go-around each, 2 gaps inside the minimum against 1, no losses of separation; five sessions the same to the last digit, 8 arrivals brought straight in at 38 looks and none left to run on.

**The steep ways in are the fragile ones.** Of the ways straight in made on these sessions, the nine gentler than 340 ft for each NM were followed by no go-around; of the four steeper, one was. A way in steeper than 335 ft for each NM must now come right with four more sets of crews, not two.

**Both looks together, and the look for time tightened.** The live hour of 4 December flown again offline with the sixth version and the look for time together had 2 go-arounds where it had none as it stands, and 18.3 minutes per arrival against 17.19. Both go-arounds came out of changes for time: one aircraft left at its speed on a gain of 0.13 was in the way of a loss of separation two and a half minutes later, another left at its speed on a gain of 0.04 went around. The copies had shown no trouble with two sets of crews; the crews the aircraft had were not those. A change for time must now show no trouble with two more sets of crews as well. Flown again so, the same hour came out at 16.40 with no go-around.

**How the options stand** (in the code from 5 December, both off): `--way-in`, the look for a way straight in, with the expedite, the run-on and four more sets of crews for a steep way in; `--quicker`, the look for time, with two more sets of crews. A flight with neither is unchanged: five practice sessions flown on the new code with both off are the same as before in every column.

### The eleven live hours flown again, as the network stands and with both options (5 December)

The recorded live hours give the same real traffic to the network as often as wanted. All eleven (18 November to 4 December; four on 08R, seven on 26L) were flown again offline by the network kept, trying before it speaks, from the arrivals each hour handed over live: as it stands, and with both options as above.

| Eleven live hours, the 178 aircraft the real controllers also landed in the hour | The real controllers | The network as it stands | With both options |
| --- | --- | --- | --- |
| Minutes per arrival | 15.30 | 16.32 | 15.87 |
| On 08R (63 aircraft) | 14.88 | 16.79 | 16.10 |
| On 26L (115 aircraft) | 15.53 | 16.07 | 15.74 |
| The middle hour, against the real controllers | | 1.24 slower | 0.78 slower |
| Hours quicker than the real controllers | | 2 of 11 | 2 of 11 |
| Aircraft quicker than with the real controllers | | 44 | 56 |

All 179 arrivals landed both ways, with no losses of separation, no go-arounds and no gaps inside the minimum either way. With both options every one of the eleven hours was quicker than as it stands, by 0.07 to 0.91 minutes per arrival. So on real traffic of ordinary hours the network is safe, a minute per arrival slower than the real controllers as it stands, and a little over half a minute slower with both options; most of what is left is on 08R. (`runs/shadow/flown_again_2026-12-05.json`.)

One hour flown six ways shows how far a single hour can be trusted. The hour of 4 December came out between 16.4 and 18.3 minutes per arrival and with none to two go-arounds over six flights with one option or another; in one, the only change in the hour was a run-on two minutes in, and the aircraft that went around was handed over an hour later. An hour is judged with the others, not alone.

### A twelfth live hour (5 December)

Flown live on the morning of 5 December for the fourth post's video: 10:05 to 11:05 UTC, runway 08R, from adsb.lol's feed polled every 15 seconds ([`runs/shadow/2026-12-05T1004`](../runs/shadow/2026-12-05T1004)), by the network kept as it stands on the main branch, trying before it speaks, with no option.

| The twelfth live hour, 18 arrivals | The network | The real controllers |
| --- | --- | --- |
| Landed | 18 | 18 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival | 16.72 | 16.49 |
| Aircraft held | 2 | 0 |

The spotter judged 161 aircraft that entered the handover region and called the 18 arrivals with none missed and none called wrongly. The network gave 372 instructions, 3 of them stopped by the safety check; of 148 looks one showed trouble, and one change (a speed) was made. It was quicker than the real controllers for 6 of the 18 aircraft, and 0.65 minutes slower for the middle one. It was at most 16 seconds behind the clock.

A quiet hour: one hour says little by itself (the eleventh, with 22 arrivals, was 17.2 against 15.2). The replay's scores now say "Losses of separation", and a replay with real tracks behind it names where the real positions come from in its legend, so that a picture or a video of it carries the credit.

### A thirteenth live hour (5 December)

Flown live straight after the twelfth, 11:55 to 12:55 UTC, runway 08R, from adsb.lol's feed ([`runs/shadow/2026-12-05T1154`](../runs/shadow/2026-12-05T1154)), by the network kept as it stands on the main branch.

| The thirteenth live hour | The network | The real controllers |
| --- | --- | --- |
| Landed | 16 | 15 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival | 16.91 | 16.43 |
| Aircraft held | 4 | 1 |

The spotter judged 183 aircraft and called all 15 real arrivals; it also called one aircraft an arrival that was not, and the network landed it with the rest. The network gave 343 instructions, one stopped by the safety check; of 141 looks five showed trouble, and five changes were made. It was quicker than the real controllers for 7 of the 15 aircraft both landed, and 0.2 minutes slower for the middle one. It was at most 18 seconds behind the clock.

With the twelfth, two quiet hours on 08R in one morning: 34 aircraft handed over and landed, no losses of separation and no go-arounds, and within half a minute per arrival of the real controllers in each. The replay has a second way of showing a finished hour (`?trail=all&tracks=compare`): the network's tracks in one colour and the real aircraft's, from their handover on, in another.

### What chance alone does on the hard hours, and the look for time there (5 December)

The look for time as it was on 4 December, flown on the twelve hard hours, had 7 losses of separation where the network as it stands had 1. To tell chance from cause the twelve hours were flown again as they stand with nothing changed but the draws.

| Twelve hard hours, 402 arrivals, all landed in each | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- |
| As it stands | 1 | 3 | 10 | 20.25 |
| As it stands, nothing changed but the draws | 3 | 1 | 14 | 20.04 |
| With the look for time as it was | 7 | 4 | 13 | 20.33 |

Chance alone gives one to three losses of separation on these hours, and moves a single hour by more than a minute per arrival. Seven is more than either flight, four of them in one hour, and no time was gained: with a queue ahead there is none to gain. So the look for time as it was should not be on in heavy traffic. With the two more sets of crews it is being flown on the same hours, with the look for a way straight in, and on the 48 practice sessions.

### The way straight in from the far side, and a crew that stays slow (5 December)

Both options went onto the main branch on 5 December, off, and the 48 practice sessions were being flown with them when one came out badly: practice session 45, 24.1 minutes per arrival and a go-around where the network as it stands has 18.7 and none. An arrival handed over 39 NM north-west of 08R had been brought straight in. It came down well, and three miles north of the final approach the network cleared it for the approach on heading 045. That is the intercept heading it has learnt, from a teacher whose aircraft all come from the south; from the north it points away from the line. The aircraft flew beside the approach at 3,000 ft past the runway, went around, and landed 31 minutes after its handover. Four sets of crews had shown no trouble: with theirs it had drifted across the line before the clearance came.

**A first repair, which measured worse.** The way in was given two legs, a first heading to the place where a last leg begins and a last leg closing the line at 30 degrees from the aircraft's own side, and the look held the closing heading and the clearance itself, for every aircraft, the last leg begun by the clock. The aircraft of session 45 then landed 13 minutes after its handover. On the eleven recorded live hours this version came out at 16.15 minutes per arrival with two go-arounds, where the single heading had given 15.87 and none; it was worse in eight hours of the eleven and better in one. Its flights of the hard hours and practice sessions were stopped.

Both go-arounds were traced.

- *A crew that stays slow.* An arrival from the north-west in the hour of 4 December was brought in on a way of 301 ft for each mile, with an expedite. Its crew came down at about 1,000 ft/min for five minutes at 284 kt, at the very bottom of the measured spread, where the middle crew does about 1,950 ft/min. All four sets of crews drawn in the copies had made the way in. It was 2,300 ft above the glide path when it reached the final approach and went around. The simulated crews' random draws were checked (679 draws in that flight, mean -0.02, spread 0.99): they are sound, and this crew had a run of low ones. A drawn crew wanders back to the middle of the spread within a minute or two, so no number of drawn crews shows what a crew that stays slow does.
- *Told to climb.* In practice session 37 the network told an aircraft on its way in to descend to FL70, climb to FL110 and descend to 3,000 ft within twenty seconds. The aircraft was where the network's teacher never had one. It lost a minute of its descent and went around.

**As it was reworked** (on a branch, not on the main branch; see the last section of this day).

- An aircraft on the side of the line the teacher works from (the south of either runway) is turned straight towards the line as before, and the network turns it on and clears it, as it has learnt to.
- An aircraft on the far side is not tried. Over all 106 days the real controllers bring an arrival from the north-west straight in for 08R about one time in ten: the middle one that is not held flies 74 NM, the shortest tenth 46 NM. The two-leg way in was kept in the code for that side, its last leg begun by where the aircraft is, and was off until it had been measured by itself.
- A way in must also come right with the aircraft's own crew flown as one of the slowest twentieth for the whole of the copy.
- An aircraft on a way in is not told to climb.

### Where the real controllers turn in, and a look for a shorter final (5 December)

The network kept, with both options, is still half a minute per arrival slower than the real controllers on the live hours, most of it on 08R. The hour of 4 December as it was flown live shows what the difference is made of. Flow by flow the two fly at the same speed; the network's aircraft fly further.

| Live hour of 4 December (08R), by where handed over | Aircraft | The real controllers, NM flown | The network, NM flown | Further |
| --- | --- | --- | --- | --- |
| South-west | 10 | 53.1 | 62.2 | 9.1 |
| South-east | 6 | 63.4 | 67.2 | 3.9 |
| East | 4 | 68.9 | 71.1 | 2.2 |
| North-west | 2 | 51.4 | 69.9 | 18.5 |

The south-west is what the way straight in is for. The arrivals from the south-east and east come round the downwind, and there the difference is where they are turned onto the final approach.

| Where aircraft join the final approach, NM from the threshold | A twentieth inside | A quarter inside | The middle | Three quarters inside |
| --- | --- | --- | --- | --- |
| The real controllers, 08R, 106 days (16,912 arrivals) | 8.4 | 9.6 | 10.6 | 11.6 |
| The real controllers, 26L, 106 days (19,759 arrivals) | 8.4 | 9.7 | 10.7 | 12.0 |
| The network kept, 08R, the eleven live hours | | 11.6 | 12.1 | 12.3 |
| The network kept, 26L, the eleven live hours | | 12.1 | 12.5 | 14.2 |

The real controllers' aircraft join a mile and a half to two miles nearer in, at about 3,200 to 3,450 ft and still descending; 2% of them join inside 8 NM, and between 22:00 and 06:00 UTC the middle join is 11.0 NM. The planner's shortest final is 11 NM and its turn off the downwind three and a half miles beyond that, and the network has learnt both. For an aircraft on the downwind each mile of final is two miles flown. This answers a question the plan had kept open.

A third option, off, was built for it on the same branch: a look for a shorter final (`--shorter`).

- *When.* At a look that shows no trouble, for an aircraft the network has on the downwind (within 60 degrees of the outbound course, not yet cleared, not holding), abreast of 9.3 to 11.5 NM out along the approach, 3 to 9 NM beside the line, and low enough to be at 3,000 ft at the line coming down 250 ft for each mile.
- *What is tried.* The aircraft turned square towards the line now, at 180 kt (or the slower speed it has been told) and to 3,000 ft; from 3 NM from the line the look holds the closing heading, 30 degrees to the line, and the clearance for the approach.
- *When it is made.* If the copies come out as safe with four sets of crews, as safe with the aircraft's own crew flown as one of the slowest twentieth when it is still above 3,300 ft, and quicker. An aircraft is tried twice at most.

Two things were put right on the way. The window was first 11.5 to 16 NM and then 10.5 to 13 NM: the network turns of its own accord by then, and the turn itself carries the aircraft two miles further along. And turned at 230 to 240 kt an aircraft flew a mile and a half through the line and was established 5 to 8 NM out; it landed, so nothing counted it. The base leg is now flown at 180 kt and the closing turn begins 3 NM from the line.

| Eleven live hours, the 178 aircraft the real controllers also landed in the hour | The real controllers | The network as it stands | The two options, reworked | The three options |
| --- | --- | --- | --- | --- |
| Minutes per arrival | 15.30 | 16.32 | 15.96 | 15.67 |
| On 08R (63 aircraft) | 14.88 | 16.79 | 16.33 | 15.79 |
| On 26L (115 aircraft) | 15.53 | 16.07 | 15.76 | 15.60 |
| The middle hour, against the real controllers | | 1.24 slower | | 0.53 slower |
| Aircraft quicker than with the real controllers | | 44 | | 58 |

All 179 arrivals landed each way, with no losses of separation, no go-arounds and no gaps inside the minimum. Against the two options the three were quicker in nine hours, equal in one and slower in one, by 0.08 minutes per arrival. The 43 aircraft the look turned joined the final approach 10.3 NM out on 08R and 10.9 NM on 26L in the middle, at 3,000 ft and 180 kt, none of them inside 8 NM.

| Eleven 08R practice sessions, 182 arrivals, all landed in each | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- |
| The network as it stands | 0 | 1 | 1 | 17.90 |
| As it stands, other draws | 0 | 1 | 1 | 17.75 |
| The two options, reworked | 0 | 1 | 0 | 17.68 |
| The three options | 0 | 2 | 0 | 17.55 |

The second go-around with the three options was traced: an arrival in practice session 24 that trying's level holds, as they already are, kept at FL90, FL80 and FL70 in turn behind others, with no look for a shorter final or a way in near it.

**On the hard hours the three options had more losses of separation.** The twelve hard hours (402 arrivals, every one landed in each flight):

| Twelve hard hours, 402 arrivals, all landed in each | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- |
| The network as it stands | 1 | 3 | 10 | 20.25 |
| As it stands, other draws | 3 | 1 | 14 | 20.04 |
| The three options | 5 | 3 | 12 | 19.92 |

A third of a minute per arrival quicker, with five losses of separation where the network as it stands had one and three. By the standing rule the options are not switched on as they are. Three of the five were in one hour, and that hour was flown again and kept whole to see how they came about (below): none of the three was between an aircraft an option had turned and another. The other two (hours 5 and 7) were traced afterwards (the section after next).

The 37 practice sessions on 26L were still being flown when the machine was replaced, and were not tallied.

### How the losses of separation at the stacks come about, and a ladder (5 December)

Hard hour 1 (35 arrivals) with the three options had three losses of separation, all between aircraft at or bound for a stack. The flight was flown again exactly, with every instruction and every aircraft's place kept. All three were the network's own level instructions.

- *Down and up again.* An aircraft holding at WILLO at 7,000 ft was told to descend to 6,000 ft. Ten seconds later a second aircraft, at 8,000 ft and ten miles from the fix on a heading towards it, was told FL70, and the first, 59 ft into its descent, was told to climb back to FL70. Fifty seconds on the second was told to climb back to FL80. It was 146 ft short of it when the two came within three miles.
- *Stepped down together.* Two aircraft going to TIMBA two and a half miles apart, at FL100 and FL110, were told FL90 and FL100 in the same breath. The upper one came down at 1,160 ft/min and the lower at 850, and they were 894 ft apart for a few seconds.
- *A level hold that was a climb.* An aircraft holding at TIMBA, passing 10,400 ft on its way down to FL90, was held by trying at "the thousand above where it is", FL110: a climb of 600 ft. The safety check kept the climb back for 80 seconds and then let it through, at the moment an aircraft above was being brought down to FL100 and then FL90.

In each the safety check and the copies looked ahead along tracks, and round a stack tracks do not hold: aircraft circle, join and leave. A controller does not rely on tracks there. Levels in a stack are a ladder: an aircraft is given a level when the one below has left it, and nobody climbs.

**A ladder, tried three ways, and put aside.** A guard on the network's levels was built on a branch (option `--ladder`): in a stack's area a level is an aircraft's from when it is given it until it has left it behind, and the network's level for an aircraft is kept back, or its descent stopped short, where the levels it would pass through are not free.

| Hard hour 1, 35 arrivals | Landed | Losses of separation | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- |
| The three options, no ladder | 35 | 3 | 0 | 24.7 |
| The three options, the ladder's third form | 35 | 0 | 0 | 28.5 |
| As it stands, no ladder (two sets of draws) | 35, 35 | 0, 1 | 0, 0 | 25.0, 23.4 |
| As it stands, the ladder's third form | 33 | 0 | 0 | 31.4 |

- *First form:* no aircraft in a stack's area told to climb, and every aircraft there counted for every other. On hard hour 4 it had no loss of separation and took 22.1 minutes per arrival where the hour had taken 18.7 and 21.5, with 1,521 levels kept back: arrivals on headings were stepped down behind the one ahead of them miles away, and came in high.
- *Second form:* a level above an aircraft given where it was free, and aircraft on headings counted for each other only within 5 NM. It left a gap: an arrival cleared, 25 NM out, down through the level of an aircraft holding at the stack it was going to. The ladder had looked only at new levels.
- *Third form:* a clearance already standing checked too, and only pairs with an aircraft of the stack. No losses in the two flights of hard hour 1, and four to six minutes per arrival more.

The stacks did not let aircraft go much more slowly with the ladder (every 190 seconds at TIMBA against 170). The minutes went elsewhere: with its levels overridden the network's picture is one it has not learnt, and it holds more aircraft and for longer (161 aircraft-minutes of holding in the hour against 94). A guard that changes what the network has told its aircraft changes how the network flies. The ladder was not put on the main branch.

### Seven losses of separation on hard hours traced, and a margin in the safety check (5 December)

Four more hard hours with a loss of separation were flown again exactly and kept whole: two of the three options' (hours 5 and 7) and two of the network's as it stands (hour 4, and hour 1 with the other draws). With hard hour 1 above that is seven losses traced.

| Hard hour | The two aircraft | What happened | Nearest |
| --- | --- | --- | --- |
| 1, three options | Two bound for TIMBA, FL100 and FL110 | Told FL90 and FL100 in the same breath; the upper came down at 1,160 ft/min, the lower at 850 | 2.7 NM, 894 ft |
| 1, as it stands, other draws | Two holding at TIMBA, told FL100 and FL110 twenty seconds apart | Stepped down together; the upper came down faster over the last thousand feet | 1.2 NM, 872 ft |
| 5, three options | A holder at TIMBA at FL90; an arrival 4 NM away passing 7,900 ft for 6,000 | The holder was told FL80 and came down at 1,560 ft/min; the arrival below was coming down at 1,000 and then 800 | 2.6 NM, 893 ft |
| 7, three options | Two on headings towards each other, level at 6,000 and 5,000 ft | Both told 3,000 ft at the same moment, 3.4 NM apart; the upper came down at 1,000 ft/min, the lower at 800 | 1.4 NM, 896 ft |
| 4, as it stands | Two on headings towards each other, both level at 6,000 ft, 9 NM apart | One was told 3,000 ft and its crew came down at 450 to 600 ft/min; 70 seconds on, 4 NM apart, the other was told 3,000 ft too | 2.8 NM, 613 ft |
| 1, three options | A holder at WILLO told down and up again as another was given its level | (above) | 2.9 NM, 854 ft |
| 1, three options | A holder at TIMBA climbed 600 ft by trying's level hold | (above) | 2.8 NM, 603 ft |

**Four of the seven are one thing.** An aircraft is told down while another about 1,000 ft below it is coming down too, and the two are within three miles or about to be. The safety check predicts both crews at the middle rate, finds them 1,000 ft apart all the way down, and lets the instruction through: it blocks at exactly 1,000 ft, and its messages show it ("blocked: would bring it within 2.9 NM and 998 ft"). The upper crew then comes down a little faster than the lower one, and the pair are 100 to 150 ft inside the minimum for a few seconds. A controller does not step two aircraft down together a thousand feet apart: the upper one is given the level when the lower one is seen to have left it.

The fifth (hour 4) is a different fault. Two aircraft were at one level on headings that met, and the descent that was to part them was flown by a crew at the very bottom of the measured spread. The check lets through an instruction that makes a loss already predicted no sooner, so nothing stopped the second descent either.

**A margin, as an option, off.** A level or an expedite is also blocked where, with both aircraft still changing height and within the lateral minimum of each other (or in one stack), it would leave them less than 1,000 ft plus a margin apart, and closer than they would be without it. With 300 ft the upper aircraft waits until the lower one has a head start of some 300 to 600 ft. Once the lower one is level the upper one may come down to 1,000 ft above it as before: an aircraft does not go through the level it has been given. Unlike the ladder, this changes nothing the network has already told an aircraft; it keeps an instruction back for a few seconds, as the check already does some forty times in a hard hour.

The margin was built and its test passed with the whole suite. Its flights of the twelve hard hours had just begun when the machine was replaced, so it has not been measured.

### The machine replaced, and what went with it (5 December)

At about 14:15 UTC on 5 December the machine this work runs on was replaced by a new one. What had been pushed to the repository came back; what had not was lost.

- *Lost: three branches that had never been pushed.* The reworked way straight in and look for time with the look for a shorter final (the three options measured above); the ladder (already put aside); and the margin in the safety check. The main branch holds the two options as they were when they first went onto it, and no shorter final, ladder or margin.
- *Lost: result files not yet in the repository.* The hard hours flown with the three options, the kept flights the traces were made from, the eleven live hours flown again with the reworked and the three options, and the practice sessions on 26L that were under way. The figures in the sections above were taken from those files before they were lost; they cannot be checked again without building the options again and flying the hours again.
- *Lost: the downloads.* The raw ADS-B days, the recorded feeds of the live hours and the fetched winds. The arrivals drawn from them, each live hour's sessions and results, and every score are in the repository; the winds are fetched again by `scripts/setup_machine.sh`. The three live hours recorded from adsb.fi cannot be recorded again.
- *Kept:* everything on the main branch, to the thirteenth live hour.

### The options and the margin built again, in the open (5 December, afternoon)

The user was asked how to go on after the machine was replaced, and chose to have the lost work built again and to have work in progress kept on branches of the public repository named `wip/...`, results included, as it is made. The main branch still takes only finished, measured work.

Built again and pushed the same afternoon: the way straight in from the near side with its slow-crew copy, the look for a shorter final, the margin in the safety check, and the two tools the traces are made with (`scripts/keep_flight.py` flies a flight again keeping every aircraft's place and every instruction; `scripts/trace_loss.py` reads a loss of separation out of what it kept). Hard hour 8 was flown on the new machine as a check and matched the record row for row.

**The live hours flown again from their sessions.** Nine of the thirteen live hours kept no file of the arrivals as they were judged at handover, and the recorded feeds went with the machine. Each hour's session is in the repository, so the handovers are rebuilt from it: each aircraft as it first appears. On the two hours of 5 December, which have both, the rebuilt handovers are the same aircraft within 0.4 NM, 50 ft, 1 kt and 1°. Only the real rate of descent at handover is missing from a rebuilt one.

**A go-around from the look for time, and a rule.** In the hour of 19 November flown again with the three options, an aircraft on its way straight in, 23 NM out, was kept at 250 kt for three minutes by the look for time. It was turned onto final 13 NM out at 240 kt and went around. The look for time now leaves alone an aircraft that would be within 18 NM of the runway when its three minutes end.

| Thirteen live hours, 210 aircraft the real controllers also landed | Landed | Losses of separation | Go-arounds | Minutes per arrival | 08R | 26L |
| --- | --- | --- | --- | --- | --- | --- |
| The real controllers | | | | 15.48 | 15.41 | 15.53 |
| The network as it stands | 212 of 213 | 0 | 2 | 16.48 | 16.86 | 16.16 |
| With the three options | 213 | 1 | 0 | 15.97 | 16.13 | 15.84 |

The three options were quicker than the network as it stands in all thirteen hours, by 0.01 to 0.89 minutes. Their one loss of separation was not made by an option (below).

### The margin alone on the hard hours (5 December)

The twelve hard hours were flown with the 300 ft margin and nothing else changed, on both sets of draws.

| Twenty-four hard hours, 804 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The network as it stands | 804 | 4 | 4 | 24 | 20.15 |
| With the margin as it first was | 803 | 3 | 7 | 20 | 20.44 |

One loss fewer is within chance, and there were three more go-arounds, an aircraft not landed and 0.3 minutes more. The margin alone stayed off. It did remove the loss it was built for (two holders stepped down together in hour 1). Its own three losses were flown again and traced.

- *Two were a catch-up from above, minutes after the instruction.* An arrival handed over at FL126 was cleared at once to 4,000 ft with an expedite, 22 NM from an aircraft leaving TIMBA at 9,700 ft and coming down at 700 ft/min. Two hundred seconds later it came down onto it at 1,800 ft/min as their tracks crossed: 2.3 NM and 895 ft. The second was the same, 176 seconds after its clearance (2.8 NM, 892 ft). The safety check looks 120 seconds ahead when an instruction is given, so a margin at that moment cannot see these.
- *One was a hole in the margin.* A holder at 7,000 ft was given a heading and 6,000 ft, and ten seconds later the aircraft above it was given FL70. The lower one was no longer holding, so the two were judged by their tracks, six miles apart. They were inside three miles 80 seconds on, by when the upper one was level and the margin no longer applied: 2.9 NM, 869 ft.

### A catch-up from above counted as trouble in trying's copies (5 December)

Trying flies its copies five minutes on, where the safety check looks two minutes ahead, so it can see such a meeting. But the pair end a hundred feet inside the minimum with one set of crews and a hundred feet outside it with another, so a copy does not always show it as trouble. An option (`--catch-up FT`, off) makes the near miss count: in a copy, two aircraft within three miles and less than 1,000 ft plus the margin apart, the upper one coming down at least 100 ft/min faster than the lower one and cleared down through its level, count as a loss of separation. Trying then looks for a change that removes it, as it does for any loss.

Hard hour 3, where the margin alone had its catch-up loss, flown with the margin and `--catch-up 300`: 36 of 36 landed, no loss of separation, no go-around, no gap inside the minimum, 20.2 minutes per arrival (the margin alone: one loss and 19.5; as it stands: none and 21.1).

### Rules for the stacks in the safety check (5 December, evening)

Each further loss of separation was flown again and traced before anything was changed. All of them were at or near a stack, and each showed a place where the safety check trusted a predicted track.

| Flight | The two aircraft | What the check did not see | Nearest |
| --- | --- | --- | --- |
| Hard hour 10, the margin alone | A holder given a heading and 6,000 ft, and the aircraft above it given FL70 | Once released, the lower one was no longer "holding", and the pair were judged by their tracks | 2.9 NM, 869 ft |
| Hard hour 3, the margin's second form with catch-up | An arrival 13 NM from TIMBA given FL100, and a holder there coming down through FL100 | The arrival was not yet in the stack, and by the predicted tracks they passed more than three miles apart | 2.8 NM, 396 ft |
| Live hour of 1 December, 06:28, the three options | Two arrivals bound for TIMBA, ten miles apart, both given FL80 by trying | Neither was holding yet, so both were flown straight on; one then turned into the hold | 2.6 NM, 0 ft |

The margin was reworked three times on the way, and the rules it ends with are these. All of them are part of the one option (`--level-margin FT`; the environment variable `APPROACH_LEVEL_MARGIN_FT` where the option is not given), and none applies with it off.

1. *Height only, by a stack.* Distance over the ground is not counted between an aircraft and another in its own stack, between two aircraft either of which is holding while they are within 10 NM of each other, or between two aircraft bound for the same fix within 10 NM of each other. Such pairs are kept apart by height alone, as a controller keeps a stack.
2. *No level that brings an aircraft closer than it would be.* A level or an expedite is kept back where, at any moment of the look-ahead, it leaves the aircraft within the lateral minimum of another, less than 1,000 ft from it (1,000 ft plus the margin while the other is changing height), and more than 50 ft closer than it would be without the instruction. It holds where the usual test lets an instruction through because a loss already predicted comes no sooner.
3. *A route to a fix is checked.* An instruction to fly direct to a fix or to hold at it is checked as a heading towards the fix would be, against the aircraft already at or bound for that fix.

The live hour of 1 December flown again with the three options and all of this: 14 of 14 landed, no loss of separation, no go-around, 16.4 minutes per arrival (the options alone 16.5 with the loss; as it stands 17.0).

### An arrival that was told no level (5 December, night)

Hard hour 3 flown with the three options and every safeguard had one loss of separation. An arrival was handed over at 12,200 ft and sent to TIMBA, where the stack was full up to FL120. The stack rules kept back every descent the network asked for it, some twenty times, so it had been told no level at all. It flew on at 12,200 ft into the holder at 12,000 ft: 2.9 NM and 200 ft.

The safety check only keeps instructions back. It does not give one. Trying could have, but its level changes start from the level an aircraft has been told, and this one had none. With the catch-up option on, trying now also tries the thousand below and the thousand above for an aircraft that has been told no level and that a copy shows in a loss. The hour flown again with that: 36 of 36 landed, no loss of separation, one go-around, 21.4 minutes per arrival (22.9 with the loss). Every flight in the next section was then flown again from the start on that one version.

### The safeguards, and the three options with them, measured (6 December)

"The safeguards" are the margin with its stack rules (`--level-margin 300`) and the catch-up in trying's copies with the level for an aircraft told none (`--catch-up 300`). Flown alone, and with the three options (`--way-in --quicker --shorter`), on the twelve hard hours with both sets of draws and on the thirteen live hours. Records: `runs/pupil/all/` and `runs/shadow/flown_again/`.

| Twenty-four hard hours, 804 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | Instructions kept back |
| --- | --- | --- | --- | --- | --- | --- |
| The network as it stands | 804 | 4 | 4 | 24 | 20.15 | 1,104 |
| With the safeguards | 801 | 1 | 7 | 19 | 20.59 | 3,325 |
| With the three options and the safeguards | 803 | 3 | 9 | 18 | 20.60 | 3,834 |

| Thirteen live hours, 210 aircraft | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival | 08R | 26L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The real controllers | | | | | 15.48 | 15.41 | 15.53 |
| The network as it stands | 212 of 213 | 0 | 2 | 0 | 16.48 | 16.86 | 16.16 |
| With the safeguards | 213 | 0 | 0 | 0 | 16.45 | 16.94 | 16.05 |
| With the three options | 213 | 1 | 0 | 0 | 15.97 | 16.13 | 15.84 |
| With the three options and the safeguards | 213 | 0 | 0 | 0 | 16.02 | 16.18 | 15.89 |

**On the live hours both meet the rule for a change** (no more losses of separation and no worse elsewhere). The safeguards cost nothing there and the two go-arounds are gone; the options with the safeguards are quicker than the network as it stands in twelve hours of thirteen and keep nearly all of what the options gain.

**On the hard hours neither does.** The safeguards have three losses of separation fewer and three go-arounds more, are 0.44 minutes per arrival slower (slower in 13 hours, quicker in 9), and left three aircraft of the heaviest hour unlanded at its end. They keep back three times the instructions, and in the heaviest hours that holds aircraft up. With the options as well the losses of separation are back to three, with nine go-arounds. Everything stays off, and the trade is the user's to weigh: the hard hours are harder than any real hour recorded.

Three of the flights were flown again and traced.

- *Hard hour 9, the options and the safeguards: one loss of separation and four go-arounds, where the network as it stands, and the safeguards alone, flew the hour with none in 16.4 minutes.* The options changed one thing in it (a shorter final at t = 750 s), and the hour then went another way. An arrival handed over at FL143, 39 NM out, was pointed at the final approach by the network itself and told 180 kt ten seconds later; it met the localiser 2,900 ft above the glide path and went around. Trying saw that go-around coming only when it was too late, and told the aircraft to climb to 4,000 ft under four miles from the runway: a change that scored well because the go-around was coming anyway. After a second go-around the network took a third aircraft off its turn onto final and climbed it to 6,000 ft, the level the one that had gone around was flying, and the two crossed levels 2.9 NM apart (439 ft); the safety check had kept the closing turn back three times and then let it through, for a reason not yet found. With the other draws the same hour came out with nothing but two close gaps.
- *Hard hour 2, other draws, the options and the safeguards (2.6 NM, 822 ft), and hard hour 0, other draws, the safeguards alone (2.8 NM, 595 ft).* One fault. In the first, a holder at WILLO was given FL90 while an arrival bound for the stack was coming down through it to FL80; in the second, a holder at 12,000 ft was cleared down through the level of an arrival at 11,000 ft, 16 NM away. Each time the check had the descending aircraft clear by the time the two were within 10 NM, at the rate it predicts; the crews came down at 500 to 750 ft/min, at 190 to 220 kt, and were not. The margin of 300 ft covers a crew a little slower than predicted, not one half as fast for a minute or more.

**What these ask for next** (each means flying the hard hours again):

1. *In a stack, a level on what is seen, not what is predicted.* For aircraft at or bound for the same stack, the change of height is to be tested at a slow crew's rate as well as the predicted one, whichever aircraft is changing height: the upper one gets the level when the lower one is seen to have left it.
2. *Trying leaves the level of an aircraft on the glide path alone.* A climb there is a go-around by another name, and a copy does not count it as one.
3. *The turn the check let through in hard hour 9*, to be found.
4. *The network's own short routes for high arrivals* (next section).

### Why no arrival is brought straight in on 08R, and what real crews do that the simulated ones cannot (5 and 6 December)

With the three options and the safeguards the network is 0.54 minutes per arrival behind the real controllers on the thirteen live hours. Counted by runway and by where each aircraft was handed over, over half of that is on 08R in the arrivals from the west and the south: 46 aircraft, each 1.3 to 1.4 minutes slower than its real flight. The real controllers bring many of them almost straight in (9 to 10 minutes from the handover in the hour of 28 November, where the network took 13 to 14). On the six live hours that land on 08R the look for a way straight in was made 59 times and brought no aircraft in.

**One hour followed** (28 November), with every way in tried kept in the hour's result and one look tried with six sets of crews (the tools are on the branch below):

- *Every way in was turned down because the aircraft went around in a copy.* One brought in at its handover (forced, to see) landed stable 9.2 minutes after it with the crew it had (its real flight: 9.3; the network's way: 13.1), and went around with another set of crews. Brought in two minutes later it met the final approach line 10 NM out at 211 kt and could not slow down in the miles left.
- *The real crews are slower there.* On the two hours of 5 December that kept their real tracks (33 arrivals), the aircraft are at 185 to 190 kt over the ground 12 to 15 NM from touchdown and join the final approach at about 185 kt, 8 to 12 NM out.
- *The aircraft it meets.* Slowed so, the aircraft made a stable approach in most copies and was then in a loss of separation or a close gap with one other aircraft: the one on the downwind that would land at the same moment. The real controllers landed that aircraft after the one brought straight in, 2.1 minutes later than the network lands it.

**A seventh version of the way in** (`--way-slowed`, off; branch `wip/way-in-managed`). Each way in is tried a second way: told no more than 220 kt from four minutes before it reaches the line and 180 kt from two and a half, turned onto the line and cleared from 3 NM as for a shorter final; where the copy shows it right but in the way of an aircraft on the downwind, with that aircraft kept on its downwind until this one is on the localiser; and given up six miles from the line if it will be too high there. Where the best way with the first crews is turned down with the others, the next best is tried. On the six 08R hours it brought in two aircraft at 58 looks: 16.33 minutes per arrival against 16.21, not a gain. The aircraft itself still went around in the copies of over half the ways tried, and no way steeper than 335 ft for each NM was made: 39 of the 58 looks.

**What the real crews do.** How fast each real arrival came down through a band of height, against how short of distance it was at the top of the band (its height above the airfield for each NM of track it went on to fly), on the 46 training days (`python -m approach.data.response --pressed`):

| Height for each NM still to fly, at the top of the band | 7,000 ft down to 3,500 ft: arrivals, middle rate | 11,000 ft down to 7,000 ft |
| --- | --- | --- |
| 200 to 250 ft | 5,881: 716 ft/min | 3,243: 977 ft/min |
| 250 to 275 ft | 3,421: 819 | 1,734: 1,196 |
| 275 to 300 ft | 2,397: 903 | 1,421: 1,337 |
| 300 to 325 ft | 1,209: 984 | 804: 1,464 |
| 325 to 350 ft | 521: 1,075 | 296: 1,666 |
| 350 to 400 ft | 225: 1,201 | 129: 1,906 |

A real crew comes down about as fast as its distance asks, and at much the same airspeed whatever that is (195 to 205 kt in the lower band). The 244 arrivals that came into the lower band 350 ft or more for each NM came down at a middle 1,207 ft/min at 194 kt, the slowest tenth of them at 998 and the quickest at 1,578. A simulated crew's rate is drawn from the spread of all descents (a middle 783 ft/min in that band) and goes with its airspeed, so one slowed to 190 kt comes down at about 750 ft/min however short of distance it is. It cannot slow down and get down at once, and a short way onto the final approach asks for both in its last fifteen miles. The real ones can (flap, gear and speed brake). The same fault met the network's own flying in hard hour 9 above.

**A trial of a change to the simulated world** (`--pressed needed`, off; branch `wip/descents-needed`, where the measurement above is in `data/real/egkk/response.json` as `descent.pressed_by_height_ft`, every other figure in the file unchanged). A crew that has been cleared for the approach or told to expedite, and whose track meets the final approach line ahead, comes down as fast as it has to so as to meet the glide path there, never slower than its drawn rate and no faster than its own place in those measured rates; above the glide path on the localiser it comes back down to it as fast as that allows. Nothing else about a crew changes. The look followed above, tried again with six sets of crews in that world: the aircraft made a stable approach in every copy of every way and landed 9.1 to 10.4 minutes after its handover.

| Thirteen live hours, 210 aircraft | All | 08R | 26L | Landed | Losses of separation, go-arounds, gaps | Brought straight in |
| --- | --- | --- | --- | --- | --- | --- |
| The real controllers | 15.48 | 15.41 | 15.53 | | | |
| Crews as drawn: the network as it stands | 16.48 | 16.86 | 16.16 | 212 of 213 | 0, 2, 0 | 0 |
| Crews as drawn: the three options and the safeguards | 16.02 | 16.18 | 15.89 | 213 | 0, 0, 0 | 3 |
| Crews as needed: the network as it stands | 16.53 | 16.85 | 16.27 | 213 | 0, 0, 0 | 0 |
| Crews as needed: the three options and the safeguards | 15.92 | 16.02 | 15.84 | 213 | 0, 0, 0 | 7 |
| Crews as needed: with `--way-slowed` as well | 15.80 | 15.74 | 15.86 | 213 | 0, 0, 0 | 17 |

In that world the seventh version brings 17 arrivals straight in and the network is 0.32 minutes per arrival behind the real controllers, 0.33 on 08R where it was 0.77; on 26L it changes next to nothing. Thirteen hours cannot show a tenth or two of a minute beyond chance, and a change to the simulated world moves every other result: the practice sessions and the hard hours have not been flown in it. Whether crews short of distance come down so in the standard world is the user's to decide, as the slowing on the glide path was.

### The trial world on the hard hours, and its four losses of separation traced (6 December)

The trial world (`--pressed needed`: a crew short of distance comes down as fast as its distance asks) had only been flown on the live hours. The twelve hard hours were flown in it on both sets of draws by the network as it stands, with no option and no safeguard ([`runs/pupil/pressed_needed`](../runs/pupil/pressed_needed/) on branch `wip/descents-needed`).

| Twenty-four hard hours, 804 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Crews as drawn (the standard world) | 804 | 4 | 4 | 24 | 20.15 |
| Crews as needed (the trial world) | 802 | 4 | 2 | 10 | 20.16 |

Level: the same losses of separation and the same minutes, fewer close gaps, and two aircraft not landed when their hours ended. No hour has a loss in both worlds, which is what chance alone was found to do to these hours on 5 December. Whether the trial world becomes the standard is the user's to decide.

The four losses in the trial world were flown again, keeping every aircraft's place and every instruction, and traced.

| Hour | The two aircraft | How it came about | Nearest |
| --- | --- | --- | --- |
| 5 | An aircraft taken off TIMBA at 11,000 ft and cleared to 3,000 ft with an expedite, and one 8.7 NM away passing 8,300 ft for 3,000 ft | A catch-up from above, 180 seconds after the clearance: the upper one came down at 1,700 to 1,900 ft/min, the lower at 900 to 1,100 | 2.4 NM, 890 ft |
| 0, other draws | An arrival cleared from 12,000 ft to 6,000 ft with an expedite, and one 29 NM away levelling at 7,000 ft on its way to hold at WILLO | Down through an occupied level beside the stack, 234 seconds after the clearance | 2.7 NM, 558 ft |
| 9 | An aircraft taken off its approach at 3,000 ft and told to climb to 6,000 ft, and one on the downwind coming down to 3,000 ft | The climb was flown at 450 to 800 ft/min, through the other's level; the safety check lets a turn through on a climb of 1,500 ft/min | 2.8 NM, 780 ft |
| 5, other draws | An aircraft on the downwind turned 95° onto a track beside one coming down through its level | The safety check judged the two tracks just over 3 NM apart; they were flown 2.6 to 2.8 NM apart | 2.8 NM, 359 ft |

Two are the catch-up the safety check cannot see (it looks 120 seconds ahead), one is a climb, and one is a predicted track through a large turn that came out a quarter of a mile off. None is special to the trial world.

### Every loss of separation read from a flight's saved steps, and sorted by kind (6 December)

Tracing a loss had meant flying its hour again with everything kept. A flight already saves every step (where each aircraft was and what it had been told, every ten seconds), and a loss can be read straight out of that: the two aircraft, their heights and rates, and what each was doing in the minute before. Every loss of every hard hour whose steps were kept was read so and sorted.

| Hard hours | Hours | Losses read | Catch-up from above | Stack levels | A climb | Other |
| --- | --- | --- | --- | --- | --- | --- |
| The trial world, as it stands | 24 | 4 | 2 | | 1 | 1 |
| The safeguards, first round | 24 | 1 | | 1 | | |
| The three options and the safeguards | 24 | 2 | | 1 | 1 | |
| The safeguards, second round | 24 | 2 | | 1 | 1 | |

With the safeguards the catch-ups from above are gone. What is left is stack levels (two aircraft of one stack stepped down together, or one level given twice) and climbs. (The scoring counts three losses in the third set. The third, in hour 3 on the other draws, is not seen by this reading, which looks every ten seconds and allows a tenth of a mile and a hundred feet.)

**The teacher alone.** The planner the network learnt from was flown alone on the twelve hard hours of the first draws: 397 of 402 landed, 55 losses of separation, 12 go-arounds, 30 gaps inside the minimum, 22.3 minutes per arrival. The network trying before it speaks, on the same hours: 402, 1, 3, 10 and 20.25. The network with its look-ahead is far safer than the teacher it learnt from, so what is left at the stacks is a matter of what the look-ahead foresees, not of the teacher.

### Real controllers do not climb arrivals; an option that does not either, and why it is not a gain (6 December)

The climb in hour 9 was looked into. The simulated world flies an instructed climb at the crew's descent rate for its height and speed, some 450 to 800 ft/min at approach speeds. Real climbs of arrivals are much the same where there are any, and there are almost none:

| The 46 training days, 16,000 real arrivals | Climbs of 800 ft or more | Middle rate | The middle half |
| --- | --- | --- | --- |
| From 2,500 ft or above (on vectors or in a hold) | 12 | 840 ft/min | 490 to 980 |
| From below 2,500 ft near the airport (going around; the data counts 127 go-arounds on these days) | 157 | 1,780 ft/min | 1,310 to 2,220 |

A real controller all but never climbs an arrival: 12 times in 16,000. The trained network does it often. In the two hard hours traced (66 arrivals) it gave 16 instructions to climb, about ten of them a climb of 1,000 ft or more from level flight; on the thirteen live hours as they were flown live, 25 instructions to 18 of 213 aircraft. Most are trying's: among the changes it tries for an aircraft in trouble are the level a thousand feet above the one it has, which is a climb for an aircraft already level there, and "the thousand above where it is". Some are the network's own (an aircraft taken off its approach, an aircraft in a hold).

**An option (`--no-climbs`, off).** The network gives no level more than 300 ft above where an aircraft is, and trying tries none. A descent stopped at the level just above is still given, and an aircraft below 2,700 ft (an approach broken off low down) may still be climbed.

| Five hard hours (4; 1, 2, 3 and 10 on the other draws), 182 arrivals | Landed | Losses of separation | Go-arounds | Gaps inside the minimum | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| As it stands | 182 | 4 | 0 | 8 | 21.26 |
| With no climbs | 182 | 3 | 2 | 6 | 21.89 |

Not a gain, and the set was stopped there. Read from their steps, its three losses were a catch-up from above, two aircraft of one stack stepped down together, and one that the option itself let through: an arrival handed over at 13,000 ft and sent to hold at TIMBA, where an aircraft was holding at 13,000 ft. As it stands the network or trying sends such an arrival back up a thousand feet. With no climbs there is no such way out, and the mistake that needs it is still made. Flown with the first round's safeguards as well, the same happened low down: two aircraft at 3,000 ft, one taken out of a hold on a heading and one going direct to TIMBA, met head-on. Real controllers do not climb arrivals because they do not get into these places; the network does, and a climb is its way out of them. The option stays off.

**What the hard hours can and cannot say.** Whatever single option is on, about one hard hour in six has a loss of separation, from a cast that changes: a catch-up from above, two aircraft stepped down together, one level given twice, a climb, a large turn. Twenty-four hours cannot tell one loss from four. A sharper test would replay the minutes before each traced loss many times with other crews, which costs hours of machine time for each. On real traffic (the 48 practice sessions and the fourteen live hours, some 980 arrivals) the network as it stands has no loss of separation at all.

### A fourteenth live hour, and the options on an hour they were not shaped on (6 December)

Flown live on 6 December, 11:55 to 12:55 UTC, runway 08R, from adsb.lol's feed polled every 15 seconds ([`runs/shadow/2026-12-06T1155`](../runs/shadow/2026-12-06T1155) on branch `wip/all`), by the network as it stands, trying before it speaks, with no option.

| The fourteenth live hour | The network | The real controllers |
| --- | --- | --- |
| Landed | 15 | 14 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival, the 14 both landed | 17.37 | 17.67 |

The spotter judged 192 aircraft and called all 14 real arrivals; it also called one aircraft an arrival that was not, and the network landed it with the rest. The real controllers held two of the 14 for nearly six minutes each, which is why the network is quicker on average here; it was quicker for 6 of the 14 and 0.6 minutes slower for the middle one. It gave 333 instructions, 22 of them kept back by the safety check, and was at most 57 seconds behind the clock, on a machine full of other flights (25 seconds or less on the hours before).

Every option of the last days was shaped on the thirteen hours before this one, so this hour is a fair test of them. It was flown again offline each way:

| Live hour 14, the 14 aircraft the real controllers also landed | Minutes per arrival | Brought straight in |
| --- | --- | --- |
| The real controllers | 17.67 | |
| Crews as drawn: the network as it stands | 17.37 | |
| Crews as drawn: the safeguards | 17.30 | |
| Crews as drawn: the three options | 16.36 | 0 |
| Crews as drawn: the three options and the safeguards | 16.36 | 0 |
| Crews as needed: the network as it stands | 17.36 | |
| Crews as needed: the three options and the safeguards | 16.81 | 0 |
| Crews as needed: with `--way-slowed` as well | 16.08 | 2 |

All 15 aircraft landed in every flight, with no loss of separation, go-around or gap inside the minimum. The three options take a minute per arrival off the hour, as they did on the thirteen; the safeguards cost nothing; and the slowed way in, in the trial world, takes off a quarter of a minute more. One hour says little by itself, but it is the first that could not have been fitted to.

### A fifteenth live hour (6 December)

Flown live on 6 December, 15:55 to 16:55 UTC, runway 08R, from adsb.fi's feed polled every 5 seconds ([`runs/shadow/2026-12-06T1555`](../runs/shadow/2026-12-06T1555) on branch `wip/all`; adsb.fi's data is for personal, non-commercial use, so its positions stay off any public page), by the network as it stands, trying before it speaks, with no option.

| The fifteenth live hour | The network | The real controllers |
| --- | --- | --- |
| Landed | 22 | 21 |
| Losses of separation | 0 | 0 |
| Go-arounds | 0 | 0 |
| Minutes per arrival | 18.2 | 17.2 |

Safe again, and a minute slow again on 08R. The network was at most 18 seconds behind the clock.

### The surprises of stages 4 to 6: built, and how the network of today copes with each (6 December)

Stages 4 to 6 ask the controller to cope with what a day throws at it. Four surprises can now be put into any session, each an option that is off unless asked for; with none, a session flies as it always has (practice session 0 and hard hour 8 fly to the figure of their records on every branch below).

| Surprise | Stage | Option (`pupil fly`) | What the simulated world does |
| --- | --- | --- | --- |
| A lower landing rate for a spell | 5 | `--rate FROM_MIN TO_MIN NM` | Every pair on the final approach needs that spacing for that spell (low visibility, a strong wind, departures to fit in); told ten minutes before |
| An emergency | 4 | `--emergency AT_MIN PICK` | An arrival squawks 7700 at that minute: the one that far down the queue of those at least 12 NM out and not yet on the final approach. Its crew comes down as fast as its distance asks |
| The runway closed for some minutes | 5 | `--closed FROM_MIN TO_MIN` | No aircraft lands; one that comes within 2 NM goes around; told five minutes before |
| Storm cells | 6 | `--storms N` | N cells, 3 to 6 NM in radius, drift across the sector at 8 to 25 kt (made up, drawn by the session's seed; never over the last 14 NM of the final approach). The safety check keeps back an instruction that would take an aircraft into one, and each aircraft that goes into one is counted |

Each was first flown by the network kept, trying before it speaks, with nothing taught for it, on the busiest of the 48 practice sessions. "Nothing happening" is the same sessions' rows of the record (`practice_33`).

**A lower landing rate** (8 sessions, 202 arrivals; 6 NM asked from minute 10 to minute 40; [`runs/pupil/landing_rate`](../runs/pupil/landing_rate/) on branch `wip/landing-rate`). The network is shown each gap smaller by what the rate asks beyond the radar minimum, so it keeps the rate's spacing as far as it keeps any.

| | Landed | Losses of separation | Go-arounds | Pairs inside the spacing asked | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Nothing happening | 202 | 0 | 3 | 3 | 18.13 |
| 6 NM for half an hour | 202 | 1 | 3 | 8 | 21.35 |

It copes: every arrival landed, the spacing kept by all but eight pairs, three minutes an arrival more (the half-hour takes some eight landings fewer than the traffic brings). One loss of separation, where the waiting is done: in the stacks.

**An emergency** (the last aircraft in the queue declares at minute 20; branch `wip/together`). The network treats it as any arrival: nobody that had further to fly passes it, and it waits its turn.

| The emergency, from declaring to landing | Session 35 | Session 17 | Session 6 |
| --- | --- | --- | --- |
| How far out it was | 32 NM | 35 NM | 20 NM |
| Minutes, the network of today | 16.3 | 16.8 | 17.0 |
| Aircraft that landed ahead of it | 6 | 5 | 5 |
| Minutes, with priority given through trying | 15.7 | 17.1 | |

Priority through trying (the emergency taken off its stack, told to expedite, a way straight in looked for with room made, its minutes weighing heavily in every copy's score) moved it by under a minute, with a go-around more in each session. A way straight in runs into the traffic that cannot wait: the aircraft just ahead on the same route below it, the aircraft overhead. Showing the untaught network the queue as if the emergency were first in it did nothing either (17.3 and 17.0 minutes in session 35, two ways). Putting an aircraft first means planning the whole sequence again round it, which is the teacher's job to show and the network's to learn.

**The runway closed for ten minutes** (minute 20 to 30; branch `wip/together-next`). Session 35: 27 landed, no loss of separation, 6 go-arounds, every one of them an aircraft flown down to the closed runway; 22.8 minutes per arrival against 17.8. Shown the closure in its cues (no landing reckoned while the runway is closed) but not taught: 5 go-arounds. The network of today knows how to make an aircraft wait; it does not know that a closure is a reason to.

**Storm cells** (two cells; branches `wip/storms`, `wip/together-next`). The first version kept back headings into a cell; the second also routes and holds, and tries a heading for an aircraft whose route a cell has drifted across.

| | Sessions | Landed | Aircraft into a cell | Losses of separation | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Nothing happening | 4 | 112 | | 0 | 18.87 |
| Headings into a cell kept back | 4 | 112 | 9 | 2 | 21.67 |
| Routes and holds kept back too (session 35 alone) | 1 | 27 | 1 | 1 | 24.0 (17.8 without weather; 28.6 with the first version) |

The network cannot see the weather: it asks for a way the safety check keeps back (277 instructions kept back in session 35 against some 25 on a clear day), asks again, and loses minutes and separation doing it. Real crews do not wait to be told either: they will not fly into a cell, and take a heading round it. That is now an option of the simulated world (`--crews-avoid`, branch `wip/crews-avoid-weather`): a crew looks two and a half minutes along its way, turns the least that clears a cell by a mile, and turns back once its way is clear; each time one does is counted. With it, session 35 again, the network kept: 27 landed, no aircraft into a cell, no loss of separation, no go-around, and 27.5 minutes per arrival; the crews turned off their way 79 times, and 587 of the network's 1,420 instructions were kept back. Safe, and ten minutes an arrival slow: one of the two cells sits on the base leg of 26L for the first twenty minutes, and a controller that cannot see it keeps asking for the way through.

### Teaching the network the surprises: the teacher first (6 December)

Rounds of the network's own flying have taught it nothing that could be measured; hours flown by the planner, its teacher, have taught it everything it does. So each surprise is first given to the planner, as an option that is off unless asked for, and tested with the planner flying alone (half a minute a session, where a flight of the network trying before it speaks takes twenty).

**Priority for an emergency** (`"priority": true`; branch `wip/teach-scenarios`, [`runs/pupil/teacher_priority`](../runs/pupil/teacher_priority/)). An aircraft that has declared is first among the aircraft not yet released: the landing order is planned again at once, it is the first looked at to be brought straight in and the first to leave for the runway. Nothing already released is moved back for it.

| The planner alone, 48 practice sessions, an emergency in each | The emergency: minutes from declaring to landing | Losses of separation | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- |
| No priority | 14.8 | 33 | 9 | 17.04 |
| Priority: first among those not yet released | 14.4 | 36 | 12 | 17.06 |
| Released aircraft that would not land a gap ahead of it moved back as well | 14.6 | 36 | 13 | 17.11 |
| That, and the emergency ordered among those on base once on its downwind | 16.0 | 47 | 20 | 17.40 |

The emergency lands sooner by 0.5 to 4.1 minutes in the seven sessions where it was waiting its turn and as before in the other 39. The fuller forms did worse: an aircraft moved back behind the emergency could not always take the delay on its downwind, turned in on time all the same, and the emergency went around behind it. What the priority does not do: fly the emergency any faster than the planner's usual paths and speeds (14.4 minutes where a straight line at 220 kt would take 12.4), bring one in that is too high for a straight-in, or take one out of a stack past the aircraft below it.

**A closed runway** (`"closures": true`; branch `wip/planner-closures`, [`runs/pupil/teacher_closures`](../runs/pupil/teacher_closures/)). A landing time that falls in a closure the planner has been told of is moved to when the runway opens again: an aircraft not yet released waits in its stack; one on its downwind that cannot take the wait there goes back to its stack; one on base or cleared for the approach, not yet on the localiser, is taken off its approach and brought round.

| The planner alone, 8 busy sessions, the runway closed for ten minutes | Go-arounds | of them at the closed runway | Losses of separation | Minutes per arrival |
| --- | --- | --- | --- | --- |
| Knowing nothing of the closure | 39 | 35 | 28 | 24.51 |
| With closures | 10 | 5 | 36 | 24.47 |

**A landing rate** needed nothing new: the planner spaces by the rate told.

**Storm cells** (`"weather": true`; branch `wip/weather-seen`, [`runs/pupil/teacher_weather`](../runs/pupil/teacher_weather/)). The simulated crews first: with `--crews-avoid` a crew goes round weather from the moment it is handed over, and leaves a hold a cell is coming to, saying so. The first sessions flown that way still had 12 aircraft into a cell in eight sessions, every one of them holding where a cell drifted over a stack, or not yet given a heading; a cell over a stack closes the stack, and holding somewhere else is a scenario for later, so drawn cells now keep clear of the two stacks' holding areas as they do of the final approach. The planner then plans round what is left: the other stack when a cell is coming to an aircraft's own or lies on its way there; a release, a straight-in or a base turn only by a join whose whole way in is clear of weather as it will be flown. Where no way is clear it waits.

| The planner alone, 8 busy sessions, two cells, crews going round them | Landed | Aircraft into a cell | Times a crew turned off its way | Losses of separation | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Knowing nothing of the weather | 191 of 202 | 0 | 118 | 45 | 24.57 |
| With weather | 194 of 202 | 0 | 86 | 21 | 24.12 |

No aircraft into a cell either way (the crews see to that); planning round the weather halves the planner's losses of separation. Two of the eight sessions stay slow whoever plans: a cell sits on the base leg for twenty minutes or more, no way in is clear, and the traffic waits in the stacks. A downwind on the north side, or a final shorter than 11 NM, would be the ways round, and the planner has neither.

**A change of runway** (`fly --change AT_MIN`; branch `wip/runway-change`, [`runs/pupil/runway_change`](../runs/pupil/runway_change/)) is built from the closure. The runway in use closes at the change for good, told ten minutes before, so an aircraft that cannot land before it waits. Once nobody is left on the old runway's approach the session is carried on in another, on the other runway: every aircraft in the air is handed over again where it is, the arrivals still to come follow at their times, and a planner, a safety check and a controller for the other runway start afresh; the two parts are scored as one session. The planner takes the aircraft already in the stacks in the order of their heights (queued as they happened to reach the fix, one session stalled with 8 of 30 landed).

| The planner alone, 8 busy sessions, 202 arrivals | Landed | Went around at the closed runway | Minutes with no landing | Losses of separation | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| No change | 202 | | | 16 | 18.63 |
| A change at minute 25 | 202 | 0 | 12.5 on average | 59 | 22.08 |

The change itself is clean: nobody is flown to the closed runway, every arrival lands, and the airport goes some twelve minutes without a landing. The planner alone then loses separation in the dense start on the new runway (up to ten aircraft in the stacks, one stack beside the new downwind) as it does in any dense start; how the network copes with that start, trying before it speaks, is still to fly.

**What the network is shown.** Five more numbers in every aircraft's row: whether it has declared an emergency; the spacing a landing rate told asks above the radar minimum; whether a closure has been told, the time until the runway closes and the time until it opens again. All nought on an ordinary day, and a network saved before them loads with those columns counting for nothing, so it answers as it always did. Eight more show the weather where there are cells (branch `wip/weather-seen`): how soon an aircraft's heading takes it into a cell, the smallest turn that clears it, whether its crew is going round weather now, how near the nearest cell is and where, and, the same for every aircraft, the shortest final whose base leg is clear. The cues it works out for itself allow for them too: room to spare is room beyond the rate's spacing, no landing is reckoned while the runway is closed, and an emergency is reckoned to land as soon as it can fly there, with the others a gap round it.

**The first teaching round.** Surprises are drawn into training sessions by seed, harder and more often than real days have them (`pupil teach --emergencies 0.8 --rates 0.3 --closures 0.9`: an emergency in four sessions of five, half of those with a second; a spell of 4 to 7 NM asked in three of ten; the runway closed for 5 to 15 minutes). 880 hours were recorded with the teacher that has the priority and the closures, in the kinds the network kept was taught from (the teacher alone, the teacher disturbed, the network aboard making its own slips, and hard hours of each): 460 with emergencies and landing rates drawn in, 180 ordinary, and 240 with closures. The network kept is taught on with them (`fit --start`, 6 passes). Not kept in the repository; a recorded hour takes a quarter of a minute to make again ([`runs/pupil/teaching_round_1`](../runs/pupil/teaching_round_1/) has the scripts). All 880 hours are some 850,000 pictures, more than the machine's memory holds beside the flights in the air, so the first fit takes 540 of them: emergencies and rates with the teacher alone, with the network aboard and on hard hours; closures with the teacher alone and with the network aboard; and ordinary busy hours with the network aboard.

**The second round** adds the weather: 280 hours with one to three cells in nine sessions of ten, crews going round them, and the teacher that plans round them (`pupil teach --weather 0.9`), fitted beside hours of the first round once the first is measured.

### The first network taught the surprises, and what it showed (6 December)

**The first network** was taught emergencies, landing rates and the first closure hours (five passes over 540 recorded hours, from the network kept). Flown on the eight busiest practice sessions, first alone (no trying: a minute a session, so every surprise can be flown) beside the network kept flown the same way:

| Alone, eight busy practice sessions, 202 arrivals | The network kept | The first network taught |
| --- | --- | --- |
| Ordinary hours: losses of separation, go-arounds, minutes per arrival | 27, 11, 18.56 | 14, 5, 18.11 |
| An emergency (the last in the queue, minute 20): minutes from declaring to landing | 16.7 | 18.7 (one session 35.4; the other seven within 0.4 of the network kept) |
| The runway closed for ten minutes: landed, go-arounds at the closed runway, losses of separation | 202, 31, 26 | 187, 3, 60 |
| 6 NM asked for half an hour: landed, pairs inside the spacing asked, losses of separation | 202, 50, 15 | 182, 29, 39 |

Three things in that. Ordinary flying was not harmed by the new lessons; alone it is better. The network learnt what it was shown of each surprise: almost no aircraft is flown to a closed runway, and more pairs keep the spacing asked. And it learnt the teacher's faults with them, then got into places the teacher never does and could not get out: aircraft sent back for the closure at whatever level they had (the fault that gave the planner its waiting levels, above), and in the busiest hour, with a dozen aircraft holding after a spell of 6 NM, it stopped taking aircraft off the stacks at all (8 of 28 landed). A network flying alone has nothing to catch that; trying before it speaks looks for a runway standing idle.

With trying, on four of the emergency sessions (35, 20, 6, 28): no loss of separation and no go-around in any of them, as with the network kept; the emergency landed 16.8, 12.5, 19.1 and 14.8 minutes after declaring against 16.3, 13.2, 17.0 and 14.8. The priority was not there. It had been at the third pass of five (alone: 15.0 and 9.9 minutes in sessions 35 and 20, the teacher's own figures) and was gone by the fifth: the lesson is in a few hundred answers among hundreds of thousands.

**The teacher under a landing rate is a cautious example.** In the busiest practice hour (28 arrivals, a 30 kt headwind) with 6 NM asked for half an hour, the planner alone lands 24 of the 28 and has 4 losses of separation, all high in a full stack. It keeps 7.1 NM at touchdown where 6 is asked (its margin, and what closing up on final takes), which in that wind is a landing every 3.9 minutes: 15 an hour against 28 arriving. The network kept lands all 28 in the same hour by flying nearer the spacing asked. So for the rate the network is not shown a better way than its own; what the hours of it teach is the spacing.

**A stronger lesson for an emergency** (branch `wip/emergency-lesson`, all off unless asked for). `fit --urgent-weight` counts every answer for an aircraft that has declared several times. `teach --emergency-picks 0.6 1` draws the aircraft that declares from the back of the queue, where priority has most to give, and 260 more hours were recorded so: busy and hard hours, an emergency in every one. `fly --weigh-emergency` has trying count each minute the emergency still has to fly several times in every copy's score, with nothing forced (the priority through trying tried earlier forced the emergency off its stack and straight in, and cost a go-around a session).

**Room made for an emergency** (branch `wip/priority-room`; [`runs/pupil/teacher_priority`](../runs/pupil/teacher_priority/)). The planner's priority puts an emergency first among the aircraft not yet released. A fuller form (`"priority": "room"`) also moves back the aircraft already released: the place the emergency could land in is kept for it, and an aircraft on a downwind that would not land its gap ahead of it goes behind that place on a longer downwind, but only where it and every aircraft behind it can take the delay there. The two earlier attempts moved back aircraft that could not, and they turned in on time all the same. On the 48 practice sessions, the planner alone: room can seldom be made. In 43 sessions nothing differs from the plain priority, because the aircraft already released are near their turn, at their longest downwind, or ahead of the emergency anyway. In one session an aircraft could wait and the emergency landed in 13.8 minutes instead of 17.3. Over all: 14.36 minutes against 14.44, with 39 losses of separation against 36 in flights that lose separation in any case. Not a gain by the rule for switching things on; it stays an option, and the hours the network learns from are the plain priority's.

What is left of an emergency's delay is the planner's own way in, not the order. The least an emergency could take (a straight line at 220 kt to a short final) is 12.4 minutes on these sessions; with priority it takes 14.4. One released the moment it declared, 26 NM out, still took 13 minutes, the last 12 NM at 170 to 140 kt as every arrival flies them, and one that arrived on the far side of the runway flew the whole pattern round. A quicker way in for an emergency (speed kept up, a base leg on its own side) is a further step, not built.

**Stacks emptied in order: a count.** Stage 4's gate asks for it, and nothing counted it. A session now counts every aircraft that stops holding at a fix, and those that do so while an aircraft that began to hold there before them is still holding (out of turn; an emergency's leaving is in turn). `fly --stack-order` adds the two columns to a flight's scores. The planner alone, 48 practice sessions with an emergency in each: 88 aircraft left a stack, one out of turn.

### The second round and after: what each lesson is worth, and the way out of a stall (6 and 7 December)

**The second network** was taught every surprise together: emergencies, landing rates, closures from the teacher that gives a waiting level, and storm cells (five passes from the network kept; [`runs/pupil/teaching_round_2`](../runs/pupil/teaching_round_2/)). Alone on the eight busiest practice sessions (202 arrivals), beside the network kept flown the same way:

| Alone, eight busy practice sessions | The network kept | The second network |
| --- | --- | --- |
| Ordinary hours: losses of separation, go-arounds, minutes per arrival | 27, 11, 18.56 | 17, 13, 18.75 |
| An emergency: minutes from declaring to landing | 16.7 | 19.1 |
| The runway closed for ten minutes: landed, go-arounds at the closed runway, losses of separation | 202, 31, 26 | 169, 4, 59 |
| 6 NM asked for half an hour: landed, pairs inside the spacing asked, losses of separation | 202, 50, 15 | 185, 35, 23 |
| Two storm cells, crews going round them: landed, aircraft into a cell, losses of separation | 202, 0, 24 | 175, 0, 52 |
| A change of runway: landed, losses of separation | 200, 151 | 174, 209 |

It does what each lesson showed and then, in the busiest hours, stalls: with its stacks full after the surprise it takes no more aircraft off them (4 of 30 landed in one closure session; none of 27 in one storm session, waiting for a way in that stayed wet). It gives an emergency priority, taking it off its way to the stack at once, then brings it in too short for its height or too close behind the one ahead, and the emergency itself goes around. The network kept, alone, never stalls: it flies to the closed runway and goes around.

**With trying before it speaks**, the flights that count (one session an arm so far; each takes most of an hour beside the rest):

| With trying | The network kept | The second network |
| --- | --- | --- |
| 6 NM asked for half an hour, the busiest session (28 arrivals) | 28 landed, 0 losses of separation, 1 pair inside the spacing, 29.5 min | 28 landed, 0 losses of separation, 0 pairs inside, 32.3 min |
| The runway closed for ten minutes, session 35 (27 arrivals) | 27 landed, 6 go-arounds at the closed runway, 22.8 min | 27 landed, no go-around, 0 losses of separation, 24.3 min |
| Two storm cells, crews going round them, session 17 (30 arrivals) | 30 landed, none into a cell, 0 losses of separation, 0 go-arounds, 19.7 min | 30 landed, none into a cell, 1 loss of separation, 1 go-around, 24.4 min |

Trying catches the stall, as it catches most of what a network alone gets wrong. The closure lesson is a clear gain: no aircraft is flown to a closed runway. The rate lesson keeps the spacing, at three minutes an arrival more. The weather lesson is a loss.

**The weather needs no lesson.** With crews that go round a cell by themselves, leave a hold a cell comes to, and cells drawn clear of the stacks, the network kept has no aircraft into a cell: none alone in the eight sessions, none with trying, and no loss of separation with it. What the planner adds, and the network learnt from it, is waiting while every way in is wet; that costs minutes, fills the stacks, and gave a loss of separation and a go-around the network kept does not have. So the next network is taught everything but the weather. Its weather inputs stay, unused.

**An emergency.** The third fit gave the emergency lesson more weight (260 emergency hours from the back of the queue, every answer for the aircraft that has declared counting five times). Alone it is no better: the emergency still goes around in the busiest sessions. With trying, the minutes from declaring to landing:

| Trying before it speaks | Session 35 | Session 20 |
| --- | --- | --- |
| The network kept | 16.3 | 13.2 |
| The network kept, the emergency's minutes weighed (`--weigh-emergency 1`) | 17.0 | 13.0 |
| The first network taught | 16.8 | 12.5 |
| The first network taught, weighed | 14.8 (a go-around elsewhere) | 12.5 |
| The second network taught, weighed | 16.9 | 9.6 |
| The planner alone with priority (it loses separation; for the time only) | 14.4 | 10.0 |

No loss of separation in any of them. Weighing the emergency's minutes does nothing for a network that was never shown priority, and brings a taught network to the planner's own time in one session of two. Not settled; more sessions are flying.

**The way out of a stall: takeover hours.** The teacher's own hours never show a stall, so nothing in them shows the way out. The network's own flights cannot be learnt from as they are: the teacher's marks in them come from a plan that ran on as if it had been obeyed, and in a stalled flight they mark five aircraft that are still holding as released. So hours were recorded where a taught network flies alone to a minute drawn between 20 and 45, and the teacher then takes the traffic as it stands, every aircraft handed over again where it is, and flies the rest (`teach --pupil <network> --takeover 20 45`; [`runs/pupil/teaching_round_3`](../runs/pupil/teaching_round_3/)). Only the teacher's part is kept: it is really flying, so its marks are sound, and it begins from wherever the network had got to. 170 such hours (busy hours with closures and rates, hard hours, hours with storm cells), fitted with a quarter of the earlier sets, gave the fourth network. Alone on the same eight sessions:

| Alone: landed of 202 | The second network | The fourth (with takeover hours) |
| --- | --- | --- |
| The runway closed for ten minutes | 169 | 202 |
| 6 NM asked for half an hour | 185 | 202 |
| A change of runway | 174 | 202 |
| Two storm cells | 175 | 181 |

The stall is gone wherever it was a stall. In the storm session it is the weather wait, which the teacher has too.

**Stacks in order, the taught networks.** Alone, the fourth network takes about one aircraft in eight off a stack out of turn (19 of 134 with a closure, 11 of 114 at a landing rate), and half of those from above an aircraft still holding below. The planner alone: one in 88. With trying the counts so far are small (2 of 18 for the network kept in the storm session, none in three emergency sessions). To be measured on the network that comes out of this.

### The fifth network: everything but the weather, and where it stands beside the network kept (7 December)

**How it was made.** Five passes from the network kept over emergencies and landing rates, closures with waiting levels, the emergency hours and the takeover hours that have no storm cells in them, every answer for an aircraft that has declared counting five times; no hour with storm cells ([`runs/pupil/teaching_round_3`](../runs/pupil/teaching_round_3/), `fit5.sh`). Alone on the eight busy sessions it lands every arrival with the runway closed, at a landing rate and in ordinary hours, and 201 of 202 with storm cells (no aircraft into a cell): the stall is gone and the weather wait with it. Alone after a change of runway one session still stalls.

**With trying before it speaks**, session by session (losses of separation / go-arounds / pairs inside the spacing, minutes per arrival):

| | The network kept | The fifth network |
| --- | --- | --- |
| Ordinary busy hours, sessions 6, 7, 10, 17, 20, 28, 35 | 0 / 3 / 3 in all | 1 / 2 / 3 in all (the loss in session 6); minutes within 0.7 either way |
| An emergency, session 20: minutes from declaring to landing | 13.2 | 9.9 |
| An emergency, session 35 | 16.3 | 17.1 |
| 6 NM asked for half an hour, session 6 | 0 / 0 / 1, 29.5 | 0 / 1 / 0, 31.9 |
| The runway closed ten minutes, session 35 | 0 / 6 / 1, all six at the closed runway, 22.8 | 0 / 0 / 1, 24.1 |
| The runway closed ten minutes, session 17 | 0 / 7 / 0, six at the closed runway, 25.4 | 2 / 2 / 0, two at the closed runway, 27.0 |
| A change of runway at minute 25, session 35 | 0 / 2 / 2, 12.6 min with no landing, 22.0 | 7 / 0 / 0, 20.3 min with no landing, 35.7 |
| Two storm cells, session 17 | 0 / 0 / 0, none into a cell, 19.7 | 0 / 0 / 0, none into a cell, 20.3 |
| Two storm cells, session 35 | 1 / 1 / 0, none into a cell, 31.2 | 0 / 0 / 0, none into a cell, 26.4 |

**What it shows.** The lessons do what they are for: twelve go-arounds at a closed runway become two, every pair keeps the spacing asked, an emergency that was waiting its turn lands three minutes sooner, and without the weather lesson the storm sessions are as the network kept flies them or better. And it is not yet a network to put in the other's place: it has a loss of separation in an ordinary busy hour, two with the runway closed in the busiest session, and seven after a change of runway, where the network kept has none (the network kept has one of its own, in a storm session). By the rule for switching things on, it stays a candidate. These are one session an arm in the busiest hours; the losses are to be traced one by one, as every loss of the network kept was.

**The change of runway.** Both taught networks do the same thing there: shown the old runway's end as a closure that never opens, they hold every aircraft back before the change, have thirteen in the air at it where the network kept has nine, and twenty minutes without a landing where it has twelve and a half. A change of runway is not a closure: the other end opens as this one shuts. `fly --change-unseen` (branch `wip/change-unseen`, off) leaves the old runway's end out of the network's picture, as it is out of the network kept's by its never having learnt it; trying's copies still have the closed runway in them, so an aircraft that would arrive after the change is still held back. Being flown.

**Stacks in order, with trying.** In ordinary hours the fifth network takes 4 of 48 aircraft off a stack out of turn and the network kept 3 of 25 in the two sessions counted; with a closure 11 of 46, after a change of runway 14 of 32. Stage 4 asks for stacks emptied in order: neither network does it strictly, and the taught one less so when the stacks are full. A rule in the safety check (no aircraft leaves a stack while one that was in it first is still holding) is the obvious next thing to try, off until measured.

### Two networks flown as one: the network kept for ordinary traffic, the taught one while a surprise is on (7 December)

**Why.** Two tries at making the fifth network do in place of the other came out short. With the change of runway left out of its picture it had four losses of separation and three go-arounds after the change where it had seven shown it, and the network kept none. With climbs barred the loss in the ordinary busy hour was still there (the two with the runway closed were gone, at two minutes an arrival more). Taught the surprises, a network is a little worse at ordinary flying and at sorting out a sky handed over all at once, whatever is hidden from it or barred.

**The pair** (`fly --model kept --surprise-model <network>`, off; branch `wip/change-unseen`). The first network answers every picture in which nothing is out of the ordinary. The second answers while any aircraft's row says otherwise: an emergency declared, a landing rate told, a closure told. Storm cells do not count. So ordinary hours, storm hours and a change of runway are flown exactly as the network kept flies them, flight for flight, and what was taught is used only while it applies.

| With trying (losses of separation / go-arounds / pairs inside the spacing, minutes per arrival) | The network kept | The fifth network | The pair |
| --- | --- | --- | --- |
| 6 NM asked for half an hour, session 6 | 0 / 0 / 1, 29.5 | 0 / 1 / 0, 31.9 | 0 / 0 / 0, 29.1 |
| 6 NM asked for half an hour, session 35 | 1 / 0 / 1, 24.9 | 0 / 0 / 0, 22.9 | 0 / 0 / 0, 23.3 |
| The runway closed ten minutes, session 35 | 0 / 6 / 1, six at the closed runway, 22.8 | 0 / 0 / 1, 24.1 | 0 / 0 / 0, 25.4 |
| The runway closed ten minutes, session 17 | 0 / 7 / 0, six at the closed runway, 25.4 | 2 / 2 / 0, two at the closed runway, 27.0 | 1 / 0 / 0, none at the closed runway, 27.1 |
| The runway closed ten minutes, session 6 | being flown | 0 / 2 / 2, 27.7 | 0 / 1 / 1, 30.7 |
| An emergency, session 20: minutes from declaring to landing | 13.2 | 9.9 | 13.8 |
| An emergency, session 35 | 16.3 | 17.1 | 18.5 |

**What it shows.** At a landing rate the pair is better than either alone: no loss of separation, no go-around, every pair at the spacing asked, and no slower than the network kept. With the runway closed no aircraft is flown to it (thirteen go-arounds become none) for some two minutes an arrival more, and one loss of separation remains: two aircraft sent back to the same stack were both given 6,000 ft and held there 2 NM apart. That is the waiting-level lesson half learnt, and a thing the safety check should refuse. The safety check vets an aircraft sent to a stack against the aircraft in it only with its stack margin on (the safeguards, off); flown with them (`--level-margin 300 --stack-seen`) the same session has no loss of separation, and 28 of its 30 arrivals landed by its end with 425 instructions refused: too blunt as they are. A narrower rule was then built: one level to one aircraft in a stack (`APPROACH_STACK_LEVELS=1`, off): a level another aircraft at that stack has is refused, and so is a hold at a fix for an aircraft whose own level another there has. With it the two aircraft are no longer parked at one level, every arrival lands, and two ordinary busy hours flown by the network kept are as good as without it or a little better (no loss of separation, one go-around in both, a minute an arrival quicker in one). The session still has one loss of separation, another one: at minute 54, long after the runway opened again, two aircraft taken off the stacks close together came down through the same levels 3 NM apart on the downwind. That is the dense hour the closure leaves behind, flown by the network kept, and the kind of loss its hard hours have (about one hour in six). For an emergency the pair gains nothing: the fifth network's three minutes in session 20 came from flying the whole hour its own way, not from what it did after the aircraft declared.

**Where stages 4 to 6 stand, with trying, on the busiest practice sessions.** Storm cells (stage 6): no aircraft into a cell in any flight; one loss of separation in two sessions for the network kept. Landing rate (stage 5): the spacing kept and no loss of separation, with the pair. Change of runway (stage 5): completed with no loss of separation and nothing flown to the closed runway, the network kept, one session. Closed runway: nothing flown to it, one loss of separation in three sessions, the pair. Emergency (stage 4): never passed by an aircraft with further to fly; lands when its turn comes, not sooner. Stacks: not emptied strictly in order by either network. Each of these is one to three sessions; none is yet a gate passed.

### A look for an emergency, and the stack rule on hard hours (7 December)

**The look** (branch `wip/urgent-look`; `fly --weigh-emergency 1`, off). Weighing the emergency's minutes in trying changed nothing by itself, because trying only compares answers where it sees trouble. So trying now looks for the emergency as it looks for an idle runway: an aircraft that has declared and is still holding, or on its way to its stack, is tried taken off it; the copies are flown ten minutes with each minute it still has to fly counting ten times an ordinary one, and it is taken off where they come out better: sooner on its way, and no loss of separation or go-around for it. Nothing is forced. The network kept, trying, the last aircraft in the queue declaring at minute 20:

| Minutes from declaring to landing | Session 35 | Session 20 | Session 6 |
| --- | --- | --- | --- |
| The network kept | 16.3 | 13.2 | 17.0 |
| With the look | 14.2 | 13.0 | 17.7 |
| The planner alone with priority | 14.4 | 10.0 | 18.6 |

No loss of separation and no go-around in any of the six flights, and the minutes per arrival of the whole session within 0.4 either way. Where the emergency was waiting in a stack with room to take it out (session 35) it lands two minutes sooner, as the planner's priority has it; where it was not, nothing changes. Three sessions; the other busy sessions are to be flown.

The other five busy sessions since, eight in all (the kept network's rows are `runs/pupil/emergency/session_<n>_pick_0.9_baseline.csv` on `wip/together`):

| Minutes from declaring to landing | 35 | 20 | 6 | 7 | 10 | 17 | 24 | 28 | Mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| The network kept | 16.3 | 13.2 | 17.0 | 16.4 | 23.4 | 16.8 | 16.9 | 14.8 | 16.9 |
| With the look | 14.2 | 13.0 | 17.7 | 15.8 | 18.6 | 16.7 | 16.9 | 14.8 | 16.0 |

No loss of separation in any of the sixteen flights; two go-arounds with the look against three without; 18.2 minutes an arrival either way. An aircraft with further to fly landed ahead of the emergency once with the look (session 7) and three times without (sessions 7 and 10). The gain is where the emergency waits in a stack (sessions 35 and 10); where it is already on its way in, the look has nothing to try, and it lands three to five minutes later than the least it could (sessions 6, 20 and 35). A way straight in for such an emergency was tried next (`fly --emergency-way-in` on `wip/stack-order`, off: once a minute, made only where the copies have it as safe and sooner) and gained nothing in the three sessions flown (17.7, 13.1 and 14.2 minutes against 17.7, 13.0 and 14.2): in each the emergency was on the downwind or too near for a way straight in, and what would bring it in sooner is an earlier turn ahead of those in front, which neither the network nor the look tries.

**The stack rule on a hard hour.** The first hard hours' record has one loss of separation in twelve hours (its session 6). Flown again with one level to one aircraft in a stack: 36 landed, no loss of separation, no go-around, half a minute an arrival more (19.2 against 18.7). The other eleven hours are being flown; the rule is switched on only by the user's decision.

**The pair, more sessions.** With the runway closed for ten minutes, sessions 10, 20 and 28 as well: no loss of separation and no go-around in any (seven sessions now: one loss of separation, no aircraft flown to the closed runway). At a landing rate, session 7 as well: no loss of separation, every pair at the spacing asked (four sessions, none with a loss).

Sessions 10 and 20 since, and session 24 with the runway closed. At a landing rate, six sessions (158 arrivals): no loss of separation, one pair inside the spacing asked (the network kept: one loss of separation and eight pairs inside), at 23.4 minutes an arrival against 22.2. With the runway closed, eight sessions (202 arrivals): one loss of separation, two aircraft flown to the closed runway (sessions 6 and 24, one each).

### Stacks in order: three rules tried in the safety check, and why none of them makes it so (7 December)

Stage 4 asks for stacks built and emptied in order. The count is in every flight flown with `fly --stack-order`: an aircraft that stops holding at a fix while one that began to hold there before it is still holding has left out of turn (an emergency's leaving is in turn), and one that leaves while another is holding more than 300 ft below it has left from above. The planner alone takes 1 aircraft in 88 off a stack out of turn. The networks do not keep the order by themselves.

**Three rules, as options of the safety check, off** (branch `wip/stack-order`; the environment variable `APPROACH_STACK_ORDER`; the first two are on the main branch). Each keeps an instruction back; none changes one. An aircraft that has declared an emergency is never kept back.

- `first`: no aircraft is taken out of its hold while one that began to hold at that fix before it is still holding there.
- `bottom`: none is taken out while another is holding there more than 300 ft below it.
- `built`: as `bottom`, and no aircraft of a stack is given a level at or below that of one ahead of it there (one that began to hold there before it; for one still on its way, every aircraft holding there).

**A quick look, the networks alone** (no trying, a minute a flight: more losses of separation than a flight that counts, and the same for every rule, so it shows what a rule does to the stacks and little else). The network kept on the eight busy practice sessions (202 arrivals); the pair of networks on four of them with the runway closed for ten minutes, and on the same four at a landing rate of 6 NM (112 arrivals each). `runs/pupil/stack_order/alone.sh` flies them and `tally.py` adds them up.

| | Rule | Landed | Losses of separation | Minutes per arrival | Left a stack | Out of turn | From above | Instructions kept back |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ordinary hours, the network kept | off | 202 | 27 | 18.6 | 56 | 7 | 5 | |
| | `first` | 202 | 26 | 18.6 | 56 | 0 | 4 | 36 |
| | `bottom` | 202 | 23 | 18.5 | 56 | 3 | 0 | 27 |
| Runway closed, the pair | off | 86 | 54 | 37.3 | 76 | 20 | 18 | |
| | `first` | 62 | 45 | 45.4 | 47 | 0 | 11 | 226 |
| | `bottom` | 84 | 57 | 39.5 | 68 | 14 | 1 | 192 |
| | `built` | 82 | 32 | 36.9 | 76 | 26 | 0 | 809 |
| Landing rate, the pair | off | 97 | 15 | 27.8 | 63 | 6 | 2 | |
| | `first` | 95 | 17 | 29.1 | 61 | 0 | 3 | 72 |
| | `bottom` | 96 | 27 | 28.5 | 61 | 4 | 0 | 3 |
| | `built` | 100 | 13 | 26.9 | 64 | 5 | 0 | 139 |

What each does:

- *`first` holds the order and stops the flow.* Nothing leaves out of turn, but the network does not then take the first one instead. It goes on asking for the aircraft it wanted and is refused each time: with the runway closed, 62 of 112 landed in the hour against 86. And the first one in is not always the lowest, so it leaves from above the others, which is where losses of separation at a stack come from. Put aside.
- *`bottom` ends the exits from above* (18 to 1 with the runway closed, 5 to 0 in ordinary hours) and costs little, but aircraft still leave out of turn: fewer, not none.
- *`built` does not make the order either.* With the runway closed 26 of 76 left out of turn, more than with no rule.

**Why.** One session with the runway closed was flown with every out-of-turn exit written out (`runs/pupil/stack_order/why.py`). With no rule, all five were a later arrival holding below an earlier one and leaving first; none left from above. The stack had been built out of order: two aircraft at one level, an arrival put under one that had come half a minute before it, an aircraft passed by two later ones that went out under it, one that held for seconds on its way through. With `built` on, the nine that were left came in ways a refusal cannot reach: an aircraft that arrives already lower than those holding and is told to hold where it is; one sent back from the approach that holds low for a few minutes and goes again; one that holds for ten seconds on its way through. To refuse those a hold would leave an aircraft with nowhere to wait.

**With trying.** Trying's look for an idle runway already takes the lowest aircraft of a stack, so exits from above are rare in the flights that count (1 of 25 for the pair at a landing rate, session 6). `bottom` with the network kept, practice session 6: 28 landed, no loss of separation, no go-around, 21.3 minutes an arrival (21.2 without), 2 of 19 out of turn (3 of 18 without), none from above. The pair with the runway closed, session 17: no exit from above (4 without the rule), 11 of 32 out of turn (8 of 30), 27.0 minutes an arrival (27.1), and the same one loss of separation as without it, two aircraft at one level by a stack, which is the stack-level rule's to stop.

**What order would take.** The planner keeps its stacks in order because it runs them as a ladder: a level for each aircraft in the order they came, each stepped down as the one below leaves, the lowest out first. A stack is in order only if it is built that way, and the building is in the levels the network gives, which a rule that only refuses cannot set. A ladder that set them was tried on 5 December ([above](#how-the-losses-of-separation-at-the-stacks-come-about-and-a-ladder-5-december)): no loss of separation, and three to six minutes an arrival slower, because the network then flies a picture it has not learnt. So order in the stacks is one of two things: a ladder the network is taught with from the start (the planner's levels in its lessons, and a network that gives them), or a ladder laid over it at a cost in minutes. Which, or whether leaving from the bottom is order enough, is the user's decision; `bottom` is the part that costs nothing so far, and stays off until then.

**The ladder lesson** (`../runs/pupil/pupil_60_ladder.pt`, `runs/pupil/ladder`; the user's choice of 7 December, the stacks taught as a ladder). From the network kept, four passes over the teacher's ordinary busy and hard hours and the takeover hours, every answer for an aircraft of a stack counting five times. Alone on the eight busiest hours: 20 losses of separation against 27, 7 go-arounds against 11, 18.03 minutes an arrival against 18.56; 6 aircraft off a stack out of turn against 7, and 5 from above against 5. With trying before it speaks (8 December): no loss of separation either way, 1 go-around against 3, no pair inside the spacing against 3, 18.22 minutes an arrival against 18.15; 5 of 51 off a stack out of turn against 5 of 57, and 4 from above against 4. It is the cleaner network, but the stacks are no more in order: weighting the stacks' answers did not teach the order. It does not replace the network kept without the user's decision.

**What the real controllers do with their stacks** (`scripts/real_stack_order.py`, 8 December). Counted from the real holds as `fly --stack-order` counts them: over the 106 days held, of 7,213 aircraft taken off a stack, 5.9% left out of turn and 1.2% from above; in the hours of the eight busiest practice sessions, 4 of 58 out of turn and none from above. The real controllers do not empty their stacks strictly in order either (an aircraft for the other runway's end, a slower type, one already lower in its turn). Against that, the network kept with trying, 5 of 57 out of turn, is about where they are; what is not is the 4 from above. The `bottom` rule in the safety check (no aircraft taken out while another holds more than 300 ft below it; `APPROACH_STACK_ORDER=bottom`, off) ended the exits from above in the flights it was tried in. With trying on the eight busiest hours (`runs/pupil/stack_order/trying_bottom_<n>.csv`): no loss of separation, 2 go-arounds and 2 pairs inside the spacing against 3 and 3, 18.06 minutes an arrival against 18.15; 6 of 59 off a stack out of turn and 1 from above, against the real controllers' 4 of 58 and none. The one left came between the instruction and the aircraft leaving its hold. So `bottom` brings the stacks to about where the real controllers keep theirs, at no cost; whether it is on is the user's to decide.

**Stages 4 to 6 again, with the network flying from handover and the bottom rule** (8 December; `runs/pupil/stages456_handover_bottom`). The standard of 7 December with both, on the eight busiest sessions of each surprise, against the arrangement on record: losses of separation 1 against 0 with an emergency (the aircraft in the emergency landing 15.9 minutes after declaring, as before), 0 against 0 at a landing rate, 2 against 1 with the runway closed, 1 against 2 in storm cells (no aircraft into a cell either way), 7 against 3 with a change of runway; 11 in all against 6. Minutes per arrival within half a minute either way. Aircraft off a stack from above, 1 against 26. Flown one at a time on the sessions with more losses: four of them come with the network flying from handover, all in sessions 35 and 7 (35 with every surprise), the first minutes of a session it was never taught, its lessons having all begun once the first arrival was within reach; two come with the rule, both in a change of runway, keeping an aircraft in a full stack while the traffic moves to the other end. So neither is free on the surprise hours: flying from handover wants the opening taught, and the rule costs in the reshuffle of a change. Both stay off, and the user decides.

**The opening lesson** (`../runs/pupil/pupil_63_opening.pt`, `runs/pupil/opening`, `runs/pupil/stages456_opening`; 8 December). Every lesson had begun once the first arrival was within reach, so a network flying from handover meets the first minutes of a session for the first time. The teacher was recorded from each handover (`teach --from-handover`: 100 hours of any traffic alone, 100 busy hours with the network kept aboard and disturbed), and a network fitted from the network kept over these and its ordinary lessons, four passes. Flown on the five surprises as the network kept was, from handover with the `bottom` rule: 9 losses of separation against 11 (the arrangement on record, with the planner flying the openings and no rule: 6), 11 go-arounds against 26 (20), 12 pairs inside the spacing against 14 (13), no aircraft off a stack from above; better than the network kept with an emergency (0 against 1) and a change of runway (5 against 7, go-arounds 4 against 14), worse with the runway closed (3 against 2). On the 48 ordinary practice hours in the stage 3 world from handover, though, it was a little worse than the network kept: one loss of separation with a departure where the network kept had none, 4 go-arounds against 2, 2 pairs inside the spacing against 1, 17.21 minutes an arrival against 16.96 (`runs/pupil/opening/practice48`). Better with the surprises, a little worse on ordinary hours: it does not replace the network kept as it is, and that is in any case the user's to decide.

### The whole arrangement, first run: levels at the stacks, again (7 December)

**The arrangement.** The pieces that came out ahead, flown together on the eight busy practice sessions under each surprise, trying before it speaks: the network kept, with the fifth taught network answering while a surprise is told (`--surprise-model`); a change of runway unseen by the networks (`--change-unseen`); the look for an emergency (`--weigh-emergency 1`); and in the safety check one level to one aircraft in a stack (`APPROACH_STACK_LEVELS=1`). `runs/pupil/whole_arrangement/whole.sh` flies it; the files are `whole_session_<n>_<arm>.csv`. Forty-eight flights were meant. It was stopped after ten.

| Ten flights | Landed | Losses of separation | Go-arounds |
| --- | --- | --- | --- |
| An emergency, sessions 35, 17, 6, 7, 10 and 20 | 158 of 158 | 0 | 3 |
| Landing rate of 6 NM, session 35 | 27 of 27 | 0 | 0 |
| Landing rate of 6 NM, session 17 | 30 of 30 | 2 | 0 |
| Runway closed, session 35 | 27 of 27 | 0 | 1 |
| Runway closed, session 17 | 30 of 30 | 1 | 1 |

Session 17 is the fullest of the eight, 30 arrivals in the hour. The pair of networks without the level rule had no loss of separation in it at a landing rate and one with the runway closed. Traced from the flights' steps, all three losses were about levels at a stack, and each got round the rule in a different way:

- *Stepped down too soon* (landing rate, minute 15). An aircraft holding at 9,000 ft was given 8,000 ft as soon as the one below had been given 7,000 ft, and was level at 8,000 ft while that one was still 700 ft below it, 2.8 NM away. The rule counts a level as free once its aircraft has been given another.
- *The same level, a minute and a half apart* (landing rate, minute 42). An aircraft was taken off the stack on a heading at 6,000 ft. Ninety seconds later the next was taken off on the same heading and given 6,000 ft too. The first had been flying away from the airport when it was released and made a wide turn back; the second turned inside it: 2.9 NM at one level. The rule had let the level go when the first left the stack. The safety check's own look ahead did not see it either: an aircraft told a heading is still shown as holding until its crew turns, and the check takes a holding aircraft to stay where it is.
- *Refused its place to wait* (runway closed, minute 54). An arrival 20 NM out was sent direct to TIMBA at 9,000 ft, where an aircraft was holding at 9,000 ft. The rule refused the direct, and the network went on asking for it at the same level. The arrival flew on towards the stack on its heading, at 9,000 ft, and met the holder as it was leaving 9,000 ft for 8,000 ft: 2.0 NM and 844 ft.

**The rule tightened: a level is an aircraft's until it has left it behind** (`APPROACH_STACK_LEVELS=left` on `wip/stack-order`, off). As before, and: a level is refused while another aircraft of the stack is within 900 ft of it in height, whatever it has been given since; and an aircraft taken out of its hold still counts as of the stack until it is on the localiser, 10 NM from the fix or sent to another fix, so that its level is not given to the next one out. That is the first two kinds. The third is not a refusal's to cure: what the arrival needed was another level, and a rule that only refuses cannot give one.

**A free level after a refusal** (`APPROACH_STACK_LEVELS=free`, off). For the third kind: as `left`, and where the pupil's hold or direct is refused because its aircraft's level is another's at that stack, the pupil's level for that aircraft is held for four minutes at the lowest free level above that is no climb, so that the arrival is given a level and its place to wait.

**The four ways on the two fullest sessions**, trying before it speaks, the same arrangement otherwise (losses of separation / go-arounds, minutes per arrival; `left_…` and `free_…` in `runs/pupil/whole_arrangement`, flown by `fly.sh` and `fly_free.sh`):

| | No level rule | One level to one aircraft | Until left behind | And a free level |
| --- | --- | --- | --- | --- |
| Landing rate, session 17 | 0 / 0, 27.6 | 2 / 0, 26.4 | 1 / 0, 29.1 | 0 / 0, 28.2 |
| Runway closed, session 17 | 1 / 0, 27.1 | 1 / 1, 27.5 | 1 / 2, 28.2 | 1 / 2, 26.1 |
| Landing rate, session 6 | 0 / 0, 29.1 | | 0 / 0, 31.4 | |
| Runway closed, session 6 | 0 / 1, 30.7 | | 0 / 0, 33.7 | |

Each tightening stopped the losses it was written for, and the flight then had another:

- *Until left behind, landing rate:* an aircraft from the TIMBA stack, on a heading east past the WILLO stack at 9,000 ft, was cleared down to 3,000 ft and passed 2.4 NM from an aircraft holding at WILLO, 564 ft apart. It was of neither stack as the rule counts them, and the safety check's look ahead takes a holding aircraft to stay where it is, where it flies a racetrack eight miles long.
- *Until left behind, runway closed:* the same place and the same way, with a climb: an aircraft on a heading past the WILLO stack at 10,000 ft was given 11,000 ft and passed 2.0 NM from an aircraft of the stack, 896 ft apart. With the runway closed both stacks were full to 12,000 ft.
- *A free level, runway closed:* an aircraft taken off the WILLO stack at 9,000 ft and cleared to 3,000 ft came down at 600 ft a minute, and three minutes later was still passing 7,200 ft when an arrival bound for the stack at 8,000 ft came over it: 2.5 NM and 890 ft. The rule looks at the level an aircraft is given, not at those it goes down through.

**What this says.** In the fullest hour, thirty arrivals with a surprise on top, there is about one loss of separation in every two flights whichever rule is on, and one flight cannot tell the rules apart: with no rule at all the same two flights have one loss between them. The rules do cost time: in session 6, with no loss of separation either way, `left` is two to three minutes an arrival slower, with six to eight hundred instructions kept back in the hour. This is the finding of 5 December over again ([above](#how-the-losses-of-separation-at-the-stacks-come-about-and-a-ladder-5-december)): round a full stack the tracks the check looks along do not hold, and a guard on one path moves the loss to the next. What is left for the stacks is what was left then: levels given by rule from the start (a ladder the network is taught with, or one laid over it), or the margin with its stack rules, which was too blunt when tried with the runway closed. Both are the user's decision. The three level rules stay in the code, off.

**The whole arrangement is flown with no level rule** (`whole2_…`, `run.sh`): the two networks as one, a change of runway unseen, the look for an emergency. Its landing-rate and closed-runway flights are the pair's already flown (the look does nothing without an emergency), and its ordinary hours are the network kept's record, so the second run flies the other three arms: an emergency, storm cells, a change of runway, eight sessions each.

### The arrangement on the eight busiest hours, and where stages 4 to 6 stand (7 December)

**Two more options for the pair, both off.** The second run of the whole arrangement found two faults in how its pieces were put together:

- *The pair answered through an emergency.* With an emergency in every session, the network kept with the look for an emergency had no loss of separation in the eight busiest hours. The pair, whose taught network takes over while any aircraft has declared, had one in session 6: it told two aircraft of the TIMBA stack to swap levels, one taken off the stack and climbed from 9,000 ft to 10,000 ft as the one above was brought down from 10,000 ft to 7,000 ft (2.5 NM, 308 ft), and the hour took 24.9 minutes an arrival against 21.6. With `fly --surprise-not-for-emergencies` the network kept answers through an emergency.
- *The change of runway was hidden from the networks.* `--change-unseen` had been written for the taught network, which held every aircraft back when shown a closure that never ends. The network kept was taken to be blind to closures, and is not: its order cues reckon no landing on a closed runway. Hidden from it, the change sent aircraft to the old runway: flying session 35 alone, 21 losses of separation against 12 when shown it; with trying, 2 and 7 go-arounds (3 of them at the closed runway, and 4 approaches broken off) against none and 2. With `fly --surprise-not-for-changes`, a closure that does not open again within the half hour a row shows is not a surprise for the pair, so the network kept answers through a change and sees it. Flown alone, the pair then flies that session exactly as the network kept.

**The arrangement.** The network kept, trying before it speaks, with the look for an emergency; the fifth taught network answering only while a landing rate or a closure is told; no level rule. Where it flies an arm exactly as a flight already on record, that flight stands for it (checked: ordinary hour 17, the change of session 35 and the storm hours came out the same to the figure). The eight busiest practice hours under each surprise, 202 arrivals each (`runs/pupil/whole_arrangement`):

| Surprise | Landed | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival | And |
| --- | --- | --- | --- | --- | --- | --- |
| None | 202 | 0 | 3 | 3 | 18.13 | |
| An emergency at minute 20 | 202 | 0 | 2 | 2 | 18.17 | 16.0 minutes from declaring to landing (16.9 without the look) |
| 6 NM between every pair for half an hour | 202 | 0 | 0 | 2 | 22.24 | |
| The runway closed for ten minutes | 202 | 1 | 5 | 3 | 23.42 | 2 went around at the closed runway |
| Two storm cells | 202 | 2 | 3 | 0 | 19.76 | no aircraft into a cell |
| A change of runway at minute 25 | 202 | 3 | 10 | 6 | 21.24 | 12 minutes with no landing at the change, on average; 1 went around at the old runway |

**The losses of separation, traced.** Three kinds, all seen before:

- *Levels at a stack:* the runway closed, session 17 (two aircraft given 6,000 ft at one stack, 7 December); the change of runway, session 17 (two minutes after the change, an aircraft holding at TIMBA brought down from 8,000 ft to 7,000 ft as another joined the hold at 7,000 ft: 2.8 NM at one level).
- *A quicker descent from above onto a slower one below:* both storm hours. In session 35 an aircraft at 6,000 ft was cleared to 3,000 ft a mile beside one coming down slowly from 5,000 ft to 4,000 ft (2.3 NM, 921 ft); in session 7 the same on the way to the base leg east of the airport (2.4 NM, 925 ft). The storms crowd the traffic (session 35 takes 31 minutes an arrival against 18 on an ordinary day), and neither aircraft was near a cell. After the change of runway in session 6, the same again: an aircraft coming down from 7,800 ft onto one level at 6,000 ft (3.0 NM, 659 ft).
- *A climb after a go-around:* the change of runway, session 6, whose reshuffle had six go-arounds. An aircraft that had gone around was climbed back to 6,000 ft into one coming down (3.0 NM, 934 ft).

How that hour went wrong, read from its saved flight: two of its six go-arounds came at the change itself. Two aircraft were still on the final approach to the old runway when it closed, 0.4 NM and 2.9 NM out, and went around into an hour already full, with the traffic being turned round for the other runway. The network kept was never taught closures; its order cues reckon no landing after the closure, but by then the two were established on the final, and trying's copies, five minutes long, saw the go-arounds only once nothing better than a go-around was left to try. Real controllers stop feeding the old runway in time, or put the change back by a minute for the last arrival; the simulated world closes the runway on the second. Whether the world should let the change wait for an aircraft on short final is a question about the simulator, the user's to decide; on the network's side, the cure is the same as for a closure, a network taught when to stop feeding a runway.

**Where the stages stand.** None of the three gates is passed on these hours:

- *Stage 4 (holds, go-arounds, emergencies):* no loss of separation with an emergency in eight hours, and the emergency landed ahead of every aircraft with further to fly in seven of the eight. The stacks are not emptied in order ([above](#stacks-in-order-three-rules-tried-in-the-safety-check-and-why-none-of-them-makes-it-so-7-december)).
- *Stage 5 (runway change, low visibility):* the lower landing rate with no loss of separation in eight hours, and two pairs a little inside the spacing asked; the runway closed, one loss of separation in eight; the change of runway, three losses of separation in eight hours (two in session 6), about 12 minutes with no landing at the change, and one aircraft went around at the old runway.
- *Stage 6 (storms):* no aircraft into a cell in eight hours, and two losses of separation, neither in the weather.

What is left is mostly the first two kinds of loss above, and both are known: the levels at the stacks, which a rule that only refuses cannot set ([above](#the-whole-arrangement-first-run-levels-at-the-stacks-again-7-december)), and the descent from above onto a slower one below, which the safety check's margin was written for and which was too blunt with the runway closed. The cures are the user's to choose: a ladder of levels taught to the network, or laid over it; and the margin, with or without its stack rules. Until then every option stays off, and the network kept flies as it has since 4 December.

### Catch-ups from above counted in trying's copies, with the arrangement (7 December)

Three of the arrangement's six losses of separation on the busiest hours were a quicker descent from above onto a slower one below. Trying has an option for exactly that (`--catch-up 300`, 5 December, off): in a copy, an aircraft coming down faster onto another within three miles and less than 1,300 ft apart, cleared down through its level, counts as a loss of separation, so trying looks for a change that removes it. It had been measured only with the safety check's margin, and alone on one hard hour. Flown now with the arrangement (`runs/pupil/catch_up`):

| Hours flown | Losses of separation | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- |
| Storm cells, all eight | 0 (2 without) | 5 (3) | 19.61 (19.76) |
| No surprise, six of the eight | 1 (none) | 5 (3) | 19.12 (18.43) |
| Change of runway, session 6 | 7 (2) | 12 (6) | 34.90 (28.30) |

It cleared both storm losses, and session 35 of the storms was five minutes an arrival quicker with it. But it added a loss of separation in an ordinary hour (session 17: an aircraft taken off the stack coming down slowly through 7,000 ft as an arrival joining the stack was brought down to 7,000 ft), and in the reshuffle after a change of runway it made trying change far more (117 changes in the hour) and the hour went badly wrong: aircraft at one level side by side, climbs after go-arounds into others. Counting near misses as losses makes trying act more often, and where the picture is already in disorder that is worse, not better. The run was stopped there, as it could no longer meet the rule for a change, and the option stays off.

### The trial world on the 48 practice sessions (7 December)

On the user's go, the 48 practice sessions were flown in the trial world (`--pressed needed`: a crew short of distance, cleared for the approach or told to expedite, comes down as fast as its distance asks, up to what real crews short of distance reach), by the network kept as standard, trying before it speaks ([`runs/pupil/trial_world_practice`](../runs/pupil/trial_world_practice/README.md)):

| 48 practice sessions, 753 arrivals | Landed | Losses of separation | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The standard world | 753 | 0 | 7 | 3 | 16.71 |
| The trial world | 753 | 0 | 3 | 1 | 16.62 |

Quicker in 20 sessions, slower in 12, the same in 16: 0.09 minutes an arrival quicker, within chance. With the live hours (no go-around against 2) and the hard hours (the same losses of separation, 10 close gaps against 24), the trial world is no worse anywhere it has been flown, with fewer go-arounds and close gaps. Whether it becomes the standard is the user's to decide; it would change every check flight's record.

### A change of runway with a cutoff, on the eight busiest hours (7 December)

The user's decision: the last aircraft to land on the old runway is chosen while the aircraft are still being vectored, and everything after it goes to the other end (`fly --change-cutoff`). Five minutes before the change is due, the aircraft that can land on the old runway soonest is made the cutoff; the old runway closes a minute after it has landed (at the latest five minutes after the change was due), and from then on the networks see the closure ([`runs/pupil/change_cutoff`](../runs/pupil/change_cutoff/README.md)):

| Eight busiest sessions, 202 arrivals | Losses of separation | Go-arounds | Approaches broken off | Minutes with no landing at the change | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| Without the cutoff | 3 | 10 | 2 | 12.2 | 21.24 |
| With the cutoff | 5 | 7 | 0 | 11.6 | 21.69 |

At the runway it does what it was for: no approach broken off, three fewer go-arounds, and session 6, the worst hour without it, flown clean. Its losses come in the reshuffle after the change, of the kinds seen before: in session 17 an aircraft told down through a holder being stepped down at WILLO, and two on converging headings both cleared to 3,000 ft; in session 35, whose old runway stayed open until minute 31.8 for its last aircraft, two aircraft near TIMBA sent down towards 6,000 ft together. Eight hours cannot tell three losses from five beyond chance. The option stays as it is, off, until the reshuffle's losses are dealt with.

### Stage 3: departures and the other traffic in the simulated world (7 and 8 December)

Stage 3's gate is no loss of separation, with each other or with the other traffic, and every pair at its wake minimum, over 100 sessions. Until now the simulated world held Gatwick's arrivals alone. Everything below is on the branch `wip/stack-order`, and every piece of it is off unless asked for, so no flight on record changes.

**Gatwick's departures** (`fly --departures`). Each hour's real departures from the runway in use wait from the moment they really took off, and go when the runway allows, by rules measured from 37,176 real departures on 106 days (`other_traffic --releases`): airborne no sooner than 95 s after the last landing and 60 s after the last departure, with the next arrival still 20 s from the threshold. Each flies its real climb-out for ten minutes. A loss of separation with one counts once it is 1,500 ft above the airfield (below that it is the tower's, by the runway's rules). The rows say how long the departures waited beyond when they really went.

**The other traffic** (`fly --others`). Heathrow's traffic, other airports' and overflights near Gatwick, replayed where they really were. Only aircraft with an airline's call sign: a private aircraft or a helicopter flying by sight in Gatwick's airspace is given traffic information, not separation. About 3% of the airline traffic saved as other traffic turned out to be pieces of Gatwick's own arrivals (parts of tracks the arrivals were not given), and replayed, each was a copy of an arrival the world already flies, on its final (practice session 3: one 0.2 NM and 97 ft from the simulated arrival). Any aircraft coming down one of Gatwick's finals is now left out (`on_a_final`); 26 of the 48 practice sessions had one, and every flight with other traffic in them was flown again.

**What the AI sees of them.** The safety check refuses an instruction that would bring an arrival within separation of a departure or the other traffic in the next two minutes; trying's copies count a loss with either as a loss, and a departure's minute of waiting as an arrival's minute in the air. The network sees three more columns: how many departures wait, how soon the next is ready, and the longest wait (`DEP`; a network saved before reads them as nothing).

**The yardstick.** The same counts for the real controllers on the same hours, from the real tracks (`other_traffic.real_losses_with_traffic`). On the eight busiest practice hours (202 arrivals, 161 departures): one loss of separation with a departure (session 6), none with the other traffic, and every departure gone when it really went. They took about 20.6 minutes an arrival (the hour's own figure; the sessions start part-way into their hours). A departure in the simulated world waits from when it really took off, so the real controllers' own departures waited nothing by that measure, and any rule for releasing them costs some of them a little. Run against the real arrivals, landing when they really did (`scripts/release_check.py`), the release rules alone would have kept the real departures waiting 0.68 minutes on average over the 48 practice hours (876 departures; the longest 7.4, and 236 of them a minute or more) and 1.07 on the eight busiest (162; the longest 5.1). The rules are set at the twentieth of real departures released soonest, so the other nineteen twentieths fit them, but one late release puts back the next. That is the fair yardstick for the departures' wait: what the AI's departures wait beyond it is the AI's.

**The first flights, alone** (the network kept or the planner, no trying; `runs/pupil/stage3`):

| On the eight busiest hours | Losses of separation | with a departure | with other traffic | Departures' wait, mean (longest) | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The planner | 16 | 6 | – | 2.9 (17.3) | 18.63 |
| The planner leaving gaps for departures | 19 | 13 | – | 1.2 (5.9) | 20.30 |
| The network kept | 27 | 12 | – | 3.0 (15.8) | 18.56 |
| The network kept, the safety check seeing them | 23 | 10 | 1 | 2.8 | 18.41 |
| ... and the departure controller | 24 | 7 | 1 | 3.1 (14 departures held, 46 minutes in all) | 18.34 |

**With trying** (the network kept, trying before it speaks, the safety check and the copies seeing the departures; no departure controller, no other traffic; `kept_trying_departures_<n>.csv`): no loss of separation between arrivals in the eight hours, 3 go-arounds, no pair inside the spacing, 18.39 minutes an arrival against 18.13 on the same hours without departures; 160 of the 161 departures gone, waiting 3.3 minutes on average beyond when they really went (the longest 18.6), and 4 losses of separation with departures (3 of them in session 10). The departures cost the arrivals a quarter of a minute each because the network hardly makes room for them: they wait instead.

**Where the losses with departures happen.** Traced, they are of three kinds. *An arrival at 6,000 to 7,000 ft over the departure side of the field* meeting a departure two and a half to five minutes after take-off, climbing through the same height. Real arrivals are rarely there so low: west of the field on 26L, 95% of the real arrivals' points are at 8,000 to 14,000 ft, and the real departures climb under them (three in four of them without a level-off in their first ten minutes). *A go-around* right behind a departure just airborne (11 to 22 s after take-off), twice after an arrival was put on the localiser far above the glide path (5,300 ft at 8 NM). *An arrival high on the final* passing a departure that had turned back over it.

**A departure controller** (`fly --departure-control`, off). The real departures climbed round the real arrivals; ours are elsewhere, so a replayed departure climbs into an arrival no controller would have let it reach. As a best guess at the departure controller, a departure is stopped where it is (below 4,000 ft, the SIDs' first altitude, at no higher than that) while an arrival will be within 3 NM of its way in the next minute and in the way of its climb, and climbs back onto its real climb once clear. Run against the real arrivals of the eight busiest hours (`scripts/departure_control_check.py`), it would have stopped 3 of the 162 real departures, 4.6 minutes in all: it rarely changes what the real controllers did. Against the network kept, alone, it stopped 14 departures for 46 minutes, and losses with departures fell from 10 to 7. Whether the world should have it is the user's to decide: without it, the replay counts losses no controller would have allowed; with it, part of keeping departures clear is done for the AI.

**A map of where departures climb** (`other_traffic --floors`, `data/real/egkk/departure_floors.json`). For each runway, the squares that at least 1% of its departures cross between 3,000 and 9,000 ft, and the height real arrivals keep above there. Measured and kept, not used: a fixed floor from it would not have stopped the losses traced (on 08R, 5% of the real arrivals are at 6,000 ft where one of them happened; the real controllers kept them apart by timing).

**Gaps for departures.** The planner can leave a gap for each departure as it becomes ready (`departure_gaps`, off): it cut the departures' wait from 2.9 minutes to 1.2, and cost the arrivals 1.7 minutes each, with more of them meeting departures in the air. The network leaves no gaps of its own: with trying it packs the arrivals tighter still (session 10: departures waited 6 minutes on average, the longest 18.6).

**The departure lesson** (`pupil_61_departures.pt`, saved; `runs/pupil/stage3/record_departure_lesson.sh`, `fit_departure_lesson.sh`). From the network kept, four passes over its ordinary busy and hard hours and 200 hours of the teacher leaving gaps for departures (`teach --departures`, the teacher with `departure_gaps`; 100 alone, 100 with the network kept aboard, disturbed). Alone on the eight busiest hours with departures, against the network kept:

| Alone, eight busiest hours | Losses of separation | Go-arounds | Minutes per arrival | Departures' wait (longest) | Losses with a departure |
| --- | --- | --- | --- | --- | --- |
| The network kept | 23 | 9 | 18.41 | 2.8 (14.7) | 10 |
| The departure network | 17 | 5 | 19.43 | 1.6 (12.8) | 11 |

It leaves gaps: the departures wait little more than half as long, for a minute an arrival. It did not learn to keep away from their climbs.

**The whole of it with trying** (trying before it speaks, departures, the departure controller and the other traffic; `kept_trying_departures_control_others_<n>.csv`, `lesson_trying_departures_control_others_<n>.csv`, `practice48/`):

| | Losses of separation, between arrivals / with a departure / with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival | Departures' wait (longest) | Held by the departure controller |
| --- | --- | --- | --- | --- | --- | --- |
| Eight busiest hours, the network kept | 0 / 0 / 0 | 1 | 3 | 18.30 | 3.1 (17.7) | 10, 28.8 minutes |
| Eight busiest hours, the departure network | 0 / 0 / 0 | 0 | 1 | 19.42 | 2.2 (13.5) | 14, 34.5 minutes |
| All 48 practice hours, the network kept | 0 / 0 / 2 | 3 | 3 | 16.77 | 1.4 (17.7) | 60, 185 minutes |
| All 48 practice hours, the departure network | 0 / 2 / 3 | 2 | 2 | 17.67 | 1.1 (13.5) | 67, 193 minutes |

The 48 practice hours without departures had 0 losses, 7 go-arounds and 3 pairs inside the spacing, at 16.71 minutes an arrival; with them every one of the 875 departures went, and the arrivals lost six hundredths of a minute each. The two losses with the other traffic are of one kind (and the one the network had alone in session 17 too): an arrival north-west or south-west of the field coming down from 10,000 to 12,000 ft through a Heathrow departure climbing (AFR44HU in session 15, 1.6 NM and 906 ft; BAW2LJ in session 41). Trying's copies see them, but what it tries (the descent stopped at the thousand above or below, ten degrees either way) does not clear an aircraft climbing through every level. Real arrivals keep high there (9,000 to 14,000 ft west of the field on 26L).

**Turns away from traffic** (`fly --traffic-turns`, off; `runs/pupil/stage3/traffic_turns`). An aircraft a copy shows losing separation with a departure or the other traffic is also tried on turns of 30 and 60 degrees either way from its track, held while the copies fly, whatever it was doing. On the two sessions with those losses and the eight busiest: session 15's loss gone (a 60-degree turn, 54 minutes in), session 41's unchanged (marginal, 3.0 NM and 997 ft at the nearest ten-second step, and in no copy, so nothing was tried); no loss of separation between arrivals or with a departure either way, 18.05 minutes an arrival against 18.11. On all 48 practice sessions with the turns: no loss of separation between arrivals or with a departure, one with the other traffic (session 41) against two, 4 go-arounds against 3, 4 pairs inside the spacing against 3, 16.87 minutes an arrival against 16.77, and 55 departures held for 177 minutes against 60 for 185.

*Session 41's loss with the other traffic is not the network's.* Traced (8 December): it came before the network had been given an aircraft. A session's world runs on its own, with the planner in charge, until the first arrival comes within the network's reach (in session 41, 990 seconds in), and trying's first look was at 1,020 seconds. In that time the planner had brought EZY86HC down from 15,000 ft north-west of the field towards its stack, to 11,000 ft, beside BAW2LJ coming down through 10,000 ft for Heathrow. The real controllers had EZY86HC at 15,000 ft there, nine miles from BAW2LJ. And BAW2LJ appeared in the world only 86 seconds before: the other traffic is saved within 10 NM of the radar manoeuvring areas (`other_traffic.NEAR_RMA_NM`), so a jet coming in from further out is not there until it is close. A controller would have seen it on radar minutes earlier. So on the 48 practice sessions, with trying and the turns, the network had no loss of separation of its own, and the gate's other half is short: 4 pairs inside the spacing (sessions 7, 17 and 24) where it asks for none. The traffic margin in trying's copies (`fly --traffic-margin`, off: an arrival within half a mile and 300 ft of a loss of separation with a departure or the other traffic counts as one) left session 41 as it was, as it would: nothing in trying was flying then.

With trying, the departure network gives the departures little more than the network kept already does (a quarter of a minute less waiting on average, and a shorter longest wait), for nine tenths of a minute an arrival, and it had five losses of separation with the traffic against two. Trying makes most of the room the lesson was for: it does not replace the network kept, which is in any case the user's to decide.

**Intercepts** (stage 2's gate, every intercept at 45 degrees or less; `scripts/intercepts.py`). Read from saved flights: the heading the aircraft was told to close with the final approach, and its track, just before the localiser was captured. Alone, the network kept and the planner never told more than 31 degrees (184 and 205 intercepts on the eight busiest hours). With trying, about one intercept in a hundred was 54 to 71 degrees, each from a heading trying had tried (it tries 10 and 20 degrees either side for an aircraft turning in). A 45-degree rule in the safety check (`APPROACH_INTERCEPT_MAX_DEG=45`, off) refuses a heading that would close more steeply for a cleared aircraft within two minutes of the line, and a clearance on one within a minute. A first form checked a clearance against the heading told only, and let one through in session 17: an aircraft turned in from a base leg in the same breath as its clearance caught the localiser 10 s later, still turning, at 82 degrees of track; the clearance is now checked against the steeper of the heading and the track. The eight busiest hours with it, trying before it speaks (`runs/pupil/intercept_rule`): 205 intercepts, none more than 45 degrees told or tracked (the steepest 39 and 45); no loss of separation, 3 go-arounds, 4 pairs inside the spacing, 18.08 minutes an arrival (without it 0, 3, 3 and 18.13); 527 instructions refused against 143, each answered with another. The other half of stage 2's gate, 95% of approaches stable at 1,000 ft, is met already: an approach not stable at 1,000 ft goes around, and there are 3 go-arounds in 753 arrivals on the 48 practice hours. On all 48 practice sessions: 758 intercepts, none more than 45 degrees either way; 5 go-arounds against 7, 6 pairs inside the spacing against 3, 16.70 minutes an arrival against 16.71, and one loss of separation where there was none without it (session 41: an aircraft that had gone around, climbing across the final approach area into one coming down on its approach, 2.5 NM and 425 ft). Off unless set; the user's to decide (`runs/pupil/intercept_rule`).

**Where stage 3 stands.** On the 48 practice sessions, with departures, the departure controller and the other traffic, the network kept trying before it speaks with the turns away from traffic, and flying every arrival from its handover, had no loss of separation of any kind, 2 go-arounds and 1 pair inside the spacing (8 December; below). The gate asks for no loss of separation and every pair at its spacing over 100 sessions: it is not passed until the 120 test hours have been flown in this world, and they have not been. What is left: arrivals coming down where the departures and Heathrow's traffic climb, which the departure controller held 60 departures for (185 minutes) where the real arrivals of the busiest hours would have needed it for 3 (4.6 minutes); and the departures' wait, 1.39 minutes on average where the release rules alone, with the real arrivals, give 0.68 (on the eight busiest, 3.10 against 1.07): the network adds about three quarters of a minute a departure, two minutes on the busiest hours. Where the departures are held, read from five hours flown alone with each stop logged: a departure a minute and a half to three minutes after take-off, at 3,000 to 5,000 ft west of the field on 26L, held at 4,000 ft under an arrival at 6,000 to 7,000 ft crossing the extended centreline 6 to 12 NM beyond the runway; real arrivals cross there at 9,000 to 14,000 ft. (The controller also stops a departure a few seconds after take-off while the next arrival is on short final, which costs nothing: below 4,000 ft it is never held under what it would climb to anyway.) Both what is left come to the same thing: our arrivals come down before they have crossed the departures' way, where real controllers keep them high. Taught to the network (the planner first) or kept to as a rule, that is the next piece of stage 3.

*The network flying every arrival from its handover* (`fly --from-handover`, off; `runs/pupil/stage3/from_handover`). A session was handed to the network only once its first arrival came within reach (on the downwind, the base leg or cleared), and the planner flew the arrivals alone until then: a median of 5 minutes into a practice session, 40 in session 26. With `--from-handover` the network has every arrival from its handover. All 48 practice sessions with trying and the turns, departures, the departure controller and the other traffic: 753 arrivals landed, no loss of separation between arrivals, with a departure or with the other traffic; 2 go-arounds (sessions 6 and 45) and 1 pair inside the spacing (session 17: an A319 2.8 NM behind an A320 as it landed, where the spacing is 3 NM; trying's copies showed it coming, and slowing either on the final did not open it), against 4 and 4 with the planner flying the opening; 16.96 minutes an arrival against 16.87; departures waiting 1.34 minutes on average against 1.37 (the release rules alone, with the real arrivals, 0.68), 56 held for 168 minutes against 55 for 177. Session 41's loss with the other traffic did not happen: flying EZY86HC from its handover, the network kept it clear of BAW2LJ. Session 35 came out 2.7 minutes an arrival slower, its stacks fuller from twenty minutes in; the network was taught only on sessions the planner had opened.

*Held departures costed, and a margin round traffic, in trying* (`fly --hold-weight`, `--traffic-margin`, both off; `runs/pupil/stage3/hold_margin`). With the hold weight, a departure stopped below its climb costs 0.5 a minute in a copy (a go-around costs 3), and an arrival it is stopped for is tried on changes as one losing separation. With the margin, an arrival within half a mile and 300 ft of a loss of separation with a departure or the other traffic counts as one, and is tried on turns away. On the eight busiest hours with trying, departures, the departure controller and the other traffic, against the network kept's 0 losses of separation, 1 go-around, 18.30 minutes an arrival and 10 departures held for 28.8 minutes: costing held departures gave 0, 2, 18.23, and 8 held for 30.3 minutes; the margin with the turns gave 0, 1, 18.54, and 7 held for 23.7. Neither is a gain. An arrival already at 6,000 to 7,000 ft over the departures' way is not cleared by stopping its descent, and that is what trying tries; the margin buys a few minutes of departures' climb for a quarter of a minute an arrival. Both stay off.

*A floor over the departure side, tried as a rule* (`APPROACH_DEPARTURE_SIDE_FLOOR_FT=8000`, off; `runs/pupil/stage3/departure_side_floor`). The safety check refuses an arrival a level below 8,000 ft 4 to 20 NM beyond the runway's end within 4 NM of its line (on 26L, 95% of 617 real arrivals crossing there are at 8,000 ft or above). On the eight busiest hours with trying, departures, the departure controller and the other traffic: 13 departures held, 39.9 minutes in all, against 10 and 28.8 without it; one loss of separation between arrivals and one with a departure (session 35, against none), no go-around against one, 18.12 minutes an arrival against 18.30. Not a gain: an arrival kept at 8,000 ft is still in the way of a departure climbing from 4,000 to 6,000 ft (the real arrivals there are at 11,500 ft in the middle of them), and a rule that only refuses does not bring up an arrival already lower when it gets there. It stays off. Keeping arrivals as high as the real ones over the departures' way needs the arrivals planned so, by the teacher and then the network, not refused one level at a time.

*The corridor lesson* (`runs/pupil/stage3/corridor`, `../runs/pupil/pupil_62_corridor.pt`). The planner keeps an arrival whose way to its stack crosses beyond the runway's end at 10,000 ft or above until it has crossed (`corridor_floor_ft`, off). Alone on the eight busiest hours (departures, the departure controller and the other traffic), the planner held 12 departures for 25.7 minutes against 15 for 43.7, at no cost in time. A network fitted from the network kept over 200 busy hours of that teacher with departures in the world (and its ordinary lessons), four passes:

| Eight busiest hours | Losses of separation | with a departure | Go-arounds | Minutes per arrival | Departures' wait | Departures held |
| --- | --- | --- | --- | --- | --- | --- |
| Alone, the network kept | 24 | 7 | 9 | 18.34 | 3.1 | 14, 46.0 minutes |
| Alone, the corridor network | 12 | 5 | 5 | 17.88 | 2.3 | 11, 33.3 minutes |
| Trying, the network kept | 0 | 0 | 1 | 18.30 | 3.1 | 10, 28.8 minutes |
| Trying, the corridor network | 1 | 0 | 2 | 18.36 | 2.7 | 13, 38.5 minutes |

Alone it is the better network by some way: half the losses of separation, fewer go-arounds, quicker, and the departures held for less (more pairs inside the spacing, 25 against 17). Trying before it speaks, the network kept already does as well, and the corridor network held more departures and had one loss of separation (session 17: an aircraft holding at WILLO stepped down through one passing the stack, the stacks' kind). As with the departure lesson, what the lesson gives the network alone, trying gives the network kept. It does not replace the network kept, which is in any case the user's to decide. Three things are the user's to decide before the test hours: whether the world has the departure controller, whether the trial world becomes the standard, and which network flies.

**The user's decisions of 8 December, for the 120 test hours.** The world is stage 3's (Gatwick's departures, the departure controller and the other traffic) with the trial world (`--pressed needed`); the network flies every arrival from its handover; trying's turns away from traffic are on, and the `bottom` rule is off; the network kept flies (with its pair and the emergency look). Flown once: `fly --model kept --test --seed 2026 --sessions 120 --trying 2 --stack-order --departures --departure-control --others --traffic-turns --from-handover --pressed needed`.

**The 120 test hours in the stage 3 world** (8 December, as the user decided; `runs/pupil/test120_42_stage3_world_from_handover_turns.csv`, `runs/pupil/fly_test120_42.sh`). The network kept, trying before it speaks with the turns away from traffic, flying every arrival from its handover, with Gatwick's departures, the departure controller and the other traffic, in the trial world; flown once, to report only.

| 120 test sessions, 1,785 arrivals | Landed | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The network kept, 4 December (arrivals alone, the standard world) | 1,784 | 1 | | | 9 | 3 | 16.84 |
| The network kept, 8 December (the stage 3 world, from handover) | 1,785 | 2 | 0 | 0 | 2 | 2 | 16.85 |
| The real controllers, the same hours scored by the same code | 1,785 | 4 | 5 | 0 | 14 | | 17.8 |

All 1,912 departures went, waiting 1.13 minutes on average beyond when they really took off (the longest 19.8); the departure controller held 91 of them for 261 minutes in all. 117 of the 120 sessions had neither a loss of separation nor a go-around. Of 241 aircraft taken off a stack, 6 left out of turn and 2 from above. The real controllers' count with departures comes from their tracks by the same rule (`scripts/real_traffic_test_hours.py`: an arrival and a departure above 1,500 ft within 2.9 NM and 900 ft), which knows nothing of how they were kept apart, so it is a measure of closeness, not of anything they did wrong.

Both losses of separation were between arrivals, of stage 2's kind (flown again with each loss printed, the same flights): in session 19 two arrivals vectored north towards the final, both cleared down to 3,000 ft, the one above coming down faster until they were less than 900 ft apart one over the other; in session 74 two converging onto the base leg, both cleared to 3,000 ft, at 2.8 NM and about 700 ft. None was with a departure or the other traffic. Stage 3's gate asks for no loss of separation and every pair at its spacing over 100 sessions: on the 120 test hours the part that is stage 3's own, with departures and the other traffic, was met (none, where the same count gives the real controllers' hours 5), and the gate as a whole was not, by two losses between arrivals and two pairs inside the spacing. Both losses are of the catch-up kind (an aircraft coming down onto one below it, both cleared to the same level), the kind the storm hours' losses were too.

**The decided setup on the 48 practice hours, and the safeguards again** (9 December; `runs/pupil/stage3/decided_setup_practice48`). Flown on the practice hours as on the test hours: 1 loss of separation between arrivals, 1 with the other traffic, no go-around, 3 pairs inside the spacing, 16.74 minutes an arrival; the same without the trial world had 0, 0, 2, 1 and 16.96. With the safeguards added (the margin and the catch-up, off since 7 December, because both losses on the test hours were catch-ups): 1, 1, 2, 3 and 17.00; the loss between arrivals moved to another session, and they stay off. Traced, the two losses were an arrival vectored across the path of one bound for TIMBA, both coming down through 6,000 ft, and an arrival the network had come down from 11,000 ft at 1,800 to 2,000 ft a minute, as a pressed crew does in the trial world, beside a Heathrow arrival coming down through the same height. The trial world takes away go-arounds and is quicker; where the network presses an aircraft down, it comes down faster into the traffic. Whether the trial world stays the standard is the user's to decide, as is whether the network should be taught in it (its lessons were all recorded without it).

**The trial-world lesson** (9 December; `../runs/pupil/pupil_64_trial.pt`, `runs/pupil/trial_lesson`; a candidate). The network's lessons had all been recorded without the trial world, and in it, on the practice hours, the network kept lost separation twice where it had not without it. The teacher was recorded in the decided world (the trial world, departures and the departure controller, from handover: 100 hours alone, 100 busy hours with the network kept aboard and disturbed) and a network fitted from the network kept over these and its ordinary lessons, four passes. On the 48 practice hours in the decided setup: no loss of separation of any kind, 1 go-around, 1 pair inside the spacing, 17.08 minutes an arrival, against the network kept's 1 between arrivals and 1 with the other traffic, no go-around, 3 pairs and 16.74 in the same setup. It does not replace the network kept without the user's decision.

**The surprises in the decided setup** (9 December; `runs/pupil/stages456_decided`). The five surprises, the eight busiest practice hours each, in the setup decided for the test hours, for the network kept (as the standard, with its pair and the emergency look) and the trial-world network (with the same pair). Losses of separation between arrivals, with a departure, go-arounds and pairs inside the spacing, over 202 arrivals each:

| Eight busiest hours | Network kept | Trial-world network |
| --- | --- | --- |
| Emergency | 0, 0, 0, 2; 17.93 min | 0, 0, 0, 0; 18.69 min |
| Landing rate | 2, 0, 0, 4; 22.54 min | 1, 0, 0, 2; 22.03 min |
| Runway closed | 2, 0, 6, 6; 23.18 min | 3, 1, 6, 4; 23.16 min |
| Storms | 0, 0, 1, 2; 19.59 min | 0, 0, 1, 2; 20.08 min |
| Change of runway | 8, 2, 5, 8; 22.42 min | 7, 0, 13, 4; 22.13 min |
| All five | 12, 2, 12, 22 | 11, 1, 20, 12 |

No loss with the other traffic and no aircraft into a storm cell with either. The trial-world network has fewer pairs inside the spacing and a loss fewer, and more go-arounds, eight of them in a change of runway. Against the arrangement on record without the stage 3 world (0, 0, 1, 2 and 3 losses between arrivals; 6 in all), the decided setup has twice as many, most of them in a change of runway.

*A fault found and fixed on the way.* When the runway changed in the middle of a session, the departures still to go kept the climb-outs recorded for the old direction, so each took off and climbed head-on into the arrivals now coming from that side (13 losses in one session, 36 to 49 minutes an arrival). Each is now turned round the middle of the runway (`pupil.turned_round`, acbc0ed): it leaves from the new end and climbs away the new way, its turns and heights as they were. The change arm was flown again after the fix; no earlier run flew a change of runway with departures.

*Session 6, traced* (`scripts/keep_flight_deps.py`, which keeps the departures' positions too, both parts of a change of runway, and each loss with a departure as it is counted). Its three losses between arrivals all come after the change to 08R, round the hold at WILLO, in the reshuffle: an aircraft climbed back into the hold across one pressed down through its height (2.8 NM and 843 ft), one turned out of the hold and descended across one holding level, and one held at 3,000 ft closed on by one climbing away under it. The network was never taught that reshuffle in this world. Its two losses with departures were a fault in the world: a departure was released while an arrival was going around over the runway, in the same second as one go-around and 55 s after another, because the release rules looked only at arrivals short of the threshold. No tower releases a departure into a go-around: now none is airborne within two minutes of one starting (`DEP_AFTER_GO_AROUND_S`, 50171b7). Flown again with it (`go_around_hold/`), session 6 had no loss with a departure (2 before), 3 losses between arrivals as before, 3 go-arounds (5), 2 pairs inside the spacing and 26.0 minutes an arrival (35.2). The other session with a loss with a departure, the trial-world network's session 17 with the runway closed, still had one: the network climbed an arrival to FL80 over a departure and two minutes later brought it back down to FL70 above the departure, level at 6,200 ft on its real climb-out, and coming down at 1,300 ft a minute it passed 2.4 NM and 840 ft from it. The safety check let the descent through; that one is the AI's. The other sessions with go-arounds were not flown again.

**The user's decisions of 9 December.** The trial world stays in the standard world. The trial-world network (`pupil_64_trial.pt`, with the pair for landing rates and closures and the emergency look) goes forward as the standard, and flies the 120 test hours once in the decided setup (`runs/pupil/fly_test120_43.sh`, being flown; departures now held after a go-around). The change of runway is to be taught next.

**The teacher in a change of runway** (`runs/pupil/change_lesson`). No network had been taught a change from the teacher, so `teach --changes` was added. Flown alone on the eight busiest hours in the decided world, the teacher loses separation 43 times between arrivals with a change at minute 25, against 14 on the same hours with none; the network with trying goes from about one to eight. At the change every aircraft was handed over afresh, those holding flying on straight, and the planner, taking them for new arrivals, released the top of the WILLO stack down through four aircraft holding below it. `--change-holds` keeps them holding, as real aircraft would be, and the planner's `adopt_holders` takes them as holding from its first look, queued by height (both off unless asked for): 37 losses. The rest are aircraft vectored across each other on their way to the new final and pairs too close on it. A lesson recorded from a teacher this far from good would teach its faults, so the teacher's change comes first.

**The change lesson, flown** (`runs/pupil/change_lesson`, `../runs/pupil/pupil_65_change.pt`, a candidate). The lesson was recorded from the teacher as it now is, holds kept and adopted (100 hours alone, 1,686 arrivals, 177 losses; 100 busy hours with the trial-world network aboard and disturbed, 1,966 arrivals, 440), and a network fitted from the trial-world network over its lessons and these. On the eight busiest change hours, trying before it speaks: 11 losses of separation between arrivals, 8 go-arounds, 3 pairs inside the spacing, 21.45 minutes an arrival, against the trial-world network's 7, 13, 4 and 22.13 (holds not kept) and 6, 12, 3 and 22.92 (holds kept). It learnt the teacher's change, as feared: fewer go-arounds and a little quicker, more losses. Keeping the holds alone shows nothing in eight hours. Neither replaces anything. The change needs a better teacher first, or another way to learn it.

**The 120 test hours with the trial-world network** (9 December, as the user decided; `runs/pupil/test120_43_trial_network.csv`, `runs/pupil/fly_test120_43.sh`). The trial-world network (its pair, the emergency look), trying before it speaks with the turns away from traffic, from handover, in the stage 3 world and the trial world, departures held two minutes after a go-around; flown once, to report only.

| 120 test sessions, 1,785 arrivals | Landed | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The network kept, 8 December (the same world, no hold after a go-around) | 1,785 | 2 | 0 | 0 | 2 | 2 | 16.85 |
| The trial-world network, 9 December | 1,784 | 2 | 0 | 0 | 2 | 3 | 17.08 |
| The real controllers, the same hours scored by the same code | 1,785 | 4 | 5 | 0 | 14 | | 17.8 |

1,911 departures went, waiting 1.37 minutes on average beyond when they really took off; the departure controller held 98 of them for 295 minutes. The losses were in sessions 67 and 74 (flown again with every position kept, the same flights). In session 74 two arrivals converged onto the base leg, both cleared down to 3,000 ft and coming down together; the safety check refused three turns for one of them, and they passed 2.9 NM and 83 ft apart (the network kept lost separation in the same session, of the same kind). In session 67 one arrival was brought down through 6,000 ft past another levelling there, the two side by side 17 NM out, and for a few seconds they were 2.9 NM and 877 ft apart: a catch-up from above by a hair. One aircraft did not land: in session 41, a quiet hour of five arrivals, the last was sent to hold at TIMBA, brought down to 3,000 ft in the hold and never turned in; it held for 25 minutes with nothing else in the air until the hour ran out. The network kept landed it in 14 minutes. That is a stall, the failure the takeover hours were taught to cure, and the trial-world network has it where the network kept does not. On the test hours the two networks are level on losses and go-arounds; the trial-world network has a pair more inside the spacing, a quarter of a minute more an arrival, and the stall. Stage 3's gate is not passed by either.

**The stall guard** (10 December; the user's decision to build it; `runs/pupil/stall_guard`). `fly --stall-guard MIN`: an aircraft of the network's that has held for MIN minutes, the lowest holding, with the runway open and nothing that is not holding nearer the runway, is handed to the teacher, who brings it in. With 5 minutes, test session 41 lands all five (15.4 minutes an arrival). On the 48 practice hours in the decided setup it never acted, and every session came out as without it, to the figure (753 landed, no loss of separation, 1 go-around, 1 pair inside the spacing, 17.08 minutes an arrival). Off until the user decides.

**Avoiding action** (10 December; `runs/pupil/avoid`; `fly --avoid`, off). For stage 3's own losses, the user's choice: a conflict alert that acts, as a controller does on a short-term conflict alert. A loss of separation the safety check's look-ahead has coming within 90 s on what the aircraft have been told gets avoiding action: the aircraft coming down onto the other stopped 1,000 ft above it, else a turn of 30 or 60 degrees. Three forms, each mending what the last was traced to: the first turned an aircraft cleared for the approach off its intercept (a go-around); the second, which leaves those alone, climbed an aircraft being cleared in the same breath, which climbed far slower than the look-ahead has crews climb (a loss); the third only stops a climb or descent. With trying, on the same hard hours: the second form 2 losses against 5 over twelve hours, no go-around; one loss more on the 48 practice hours; level on the eight busiest change hours (8 losses each, all kinds). The third did worse on the hard hours (7 against 3 over ten, one hour jamming). No form is a clear gain, and it stays off.

**The user's decisions of 10 December.** The stall guard is on as standard (`fly --stall-guard`, 5 minutes by default; 0 turns it off). Avoiding action stays off. Next for stage 3's own losses: more caution in trying, each change tried with four sets of crews instead of two (`fly --draws 4`), so that a change must hold whichever way the crews fly it (test session 74's loss was a change that came out clear in the copies and missed by a hair in the air).

**Four sets of crews in trying** (10 December; `runs/pupil/draws4`; `fly --draws 4`). Each change tried against four sets of crews instead of two: on the 12 hard hours 2 losses of separation against 5 (three more landed); on the 48 practice hours 2 (one with a departure) against none; on the eight busiest change hours level (8 of every kind each, 11 go-arounds against 14). Over all 68 hours, 12 losses against 13, 11 go-arounds against 15, 14 pairs inside the spacing against 15, at twice the flying time: a little better, within what chance gives over so few hours. The user's to decide.

**The user's decisions of 10 December, evening.** Trying keeps two sets of crews (`--draws 4` stays an option). Stage 3 stands as it is for now: its losses are rare (about two in 120 test hours) and marginal, and the three ways measured (avoiding action, the safety margins before them, four sets of crews) moved them about without clearly removing them. The work goes back to stages 4 to 6, the change of runway first (8 losses of separation of every kind in its eight busiest hours).

**A change of runway: the reset traced, and three fixes** (10 December; `runs/pupil/change_carry`). Traced on four of the eight busiest change hours in the decided setup, three of the seven losses of separation came from the way the simulator made the change: every aircraft in the air was handed over again as if new, with nothing it had been told, so aircraft low near the airfield were sent to the stacks as new arrivals (in session 6 two were held at WILLO at 2,900 and 3,000 ft and met there; in session 17 two were climbed back towards 6,000 ft and FL70, into each other and into an aircraft holding at FL70). The other four were catch-ups and one aircraft on the glide path coming down onto a vectored one. Three options were built, all off: `fly --change-carry` (every aircraft flies on through the change as it was, with its crew, its handover time and what it had been told, and the network's record of what it told each); `fly --departures-clear` (the tower releases a departure only while no arrival that is not on this runway's approach is low over its climb-out, to 10 NM beyond the threshold, within 2.5 NM of the centreline, below 5,000 ft: in session 10 an aircraft that had been on the old runway's final was vectored at 2,600 ft on the new climb-out, and the first departure was released a second after the change and climbed into it); and the cutoff of 7 December, flown again in this world. A loss of separation going on at the moment of the change had been counted twice, once in each part of the session; that is fixed. The losses below are the scored ones (the four-second radar frames), which differ from the environment's running count in one hour.

| Eight busiest change hours, 202 arrivals | Losses of separation | With departures | With other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- |
| As it stands | 7 | 1 | 0 | 14 | 4 | 22.45 |
| Carry-over | 6 | 1 | 0 | 14 | 8 | 22.94 |
| Cutoff | 4 | 1 | 0 | 4 | 3 | 22.34 |
| Carry-over and cutoff | 7 | 1 | 1 | 4 | 1 | 21.11 |
| Carry-over, cutoff and climb-out check | 7 | 0 | 1 | 3 | 1 | 20.97 |
| Cutoff and climb-out check | 4 | 0 | 0 | 4 | 3 | 22.46 |

On the next eight busiest practice hours with a change (161 arrivals), the cutoff and climb-out check against the change as it stands: 1 loss of separation each, no go-around against 2, no pair inside the spacing either way, 18.67 minutes per arrival against 18.65. Over all 16 hours: 5 losses against 8, none with a departure against 1, 4 go-arounds against 16, 3 pairs inside the spacing against 4, at the same minutes per arrival. The cutoff does what it was for at the runway; the climb-out check takes away the loss with a departure; the losses left are of the ordinary kinds (an aircraft climbing into one holding at FL90 just as the change was made, two descending onto one level at 6,000 ft, two catch-ups), and five against eight is within chance. The carry-over takes away the losses that came from the reset, but the network then re-plans abruptly at the change on its own (it sent both low aircraft of session 6 to hold at WILLO anyway, and took an aircraft holding at FL100 straight down to 3,000 ft with an expedite through one at FL90), and with the cutoff it is no better than without; it stays off. Session 17 with the cutoff is slow for the arrivals (30.6 minutes per arrival against 20.3, landings a median 135 s apart instead of about 80), but all 11 departures went, waiting 1.1 minutes on average, where the change as it stands left 4 of 12 waiting at the end of the hour (11.8 minutes on average): the network leaving gaps for the departures, not a stall. The code is on `main` with every option off (the whole suite, 240, and both check flights equal to their records). The user's to decide.

**The climb-out check on the 48 practice hours** (11 December; `runs/pupil/departures_clear`). With `--departures-clear` on, the 48 practice hours in the decided setup came out as without it: no loss of separation of any kind, 1 go-around and 1 pair inside the spacing either way, 17.08 minutes per arrival either way. Forty-four hours were the same in every column; in four the departures waited a little more or less. On ordinary traffic an arrival is seldom low over the climb-out, so the check seldom holds a departure.

**Stocktake of the surprises in the current standard** (11 December; `runs/pupil/stocktake`). The four other surprises on their eight busiest hours, with the stall guard and the departures' hold after a go-around in: an emergency, no loss of separation, no go-around, no pair inside the spacing (18.69 minutes per arrival); a lower landing rate, 1 loss and 2 pairs inside the spacing (22.25); a closed runway, 4 losses, 1 with a departure, 8 go-arounds and 1 pair inside the spacing (23.21); storms, no aircraft into a cell, 1 go-around and 2 pairs inside the spacing (20.08). The emergency, the landing rate and the storms came out as on 9 December, hour for hour; the closed runway's departures went at other times after its go-arounds, and three of its hours went their own ways (3 losses and 6 go-arounds on 9 December). With the change of runway's cutoff and climb-out check (4 losses, 4 go-arounds), the closed runway is the weakest. Its losses are of the ordinary kinds, none at the closure itself: a climb at about 1,000 ft/min into an aircraft level at 7,000 ft, a slow descent past one holding at TIMBA, a departure stopped under an arrival, and one aircraft climbing away from a go-around near one descending.

**The user's decisions of 11 December.** The runway change's cutoff and the departures' climb-out check are standard: `fly` has both on unless told otherwise (`--no-change-cutoff`, `--no-departures-clear`). The carry-over through a change (`--change-carry`) stays off. Next: stacks emptied in order (stage 4). Later the same day: the safety check's `built` stack rule is standard (`fly --stack-rule`, `built` unless told otherwise; `--stack-rule none` flies without it): over the eight busiest hours of every kind, 4 losses of separation against 10, none taken off a stack from above, 11.6% of real holds left out of turn against 16.1%.

**Stacks in order: a count like the real one, and stacks worked as a ladder** (11 December; `runs/pupil/held_stacks`). The real controllers' yardstick finds a hold by 300 degrees of turn near the fix, so an aircraft told to hold and taken out seconds later is never counted there; flights counted it. Flights with `--stack-order` now count both ways (`held_stack_exits` and its out-of-turn and from-above columns). The current standard on the eight busiest hours, ordinary and with each surprise (48 hours): 218 real holds, 16.1% left out of turn and 4.1% from above (counted as before, 17.0% and 3.3%), against the real controllers' 5.9% and 1.2%; the gap is in the surprise hours (a change of runway 35%, a landing rate 15%, a closed runway 14%, storms 11%; ordinary hours 1 of 13). Every out-of-turn exit traced was the lowest aircraft leaving under aircraft that had come before it and sat at FL100 to FL130 for ten or twenty minutes: emptied from the bottom, built out of order. `fly --stack-steps` (off) steps the lowest holder of each stack down a thousand feet where the level below is free, as a controller works a ladder, after the network has spoken: over the same 48 hours 13.6% out of turn and 4.2% from above, with 12 losses of separation against 9 and 13 pairs inside the spacing against 9. A little more order for less safety: a step cannot mend a stack where a later arrival is already under an earlier one. It stays off. Next, the two refusal rules of 7 December (`bottom`, `built`) in the current standard with the new count.

**The stack rules of 7 December, with the new count** (11 December; `runs/pupil/held_stacks/order`). On the eight busiest hours with stacks (ordinary, a landing rate, a closed runway, a change of runway; 32 hours), against no rule: `bottom` 13 losses of separation against 10, 18.3% of real holds left out of turn either way, none from above against 4.7%; `built` 3 losses of separation against 10 (a closed runway 0 against 5, a change of runway 2 against 4), 13.1% out of turn, none from above, with 16 go-arounds against 12, 9 pairs inside the spacing against 7 and 21.88 minutes per arrival against 21.57. `built` keeps a level an aircraft ahead in the stack holds from being given to the one behind it, which is where the closed-runway and change hours lost separation. On the hours it had not flown: the 48 practice hours as without it (no loss of separation, 1 go-around, 1 pair inside the spacing; 17.21 minutes per arrival against 17.08), an emergency the same, storms 1 loss against none. Over the eight busiest hours of all six kinds (48 hours): 4 losses of separation against 10, 17 go-arounds against 13, 11 pairs inside the spacing against 9, 21.14 minutes per arrival against 20.84; 11.6% of real holds out of turn against 16.1%, none from above against 4.1% (the real controllers 5.9% and 1.2%). The user's to decide.

**The user's decision of 11 December, and what still leaves out of turn** (12 December; `runs/pupil/held_stacks/traced_built`, `runs/pupil/stack_ahead`). `built` is standard (the user). Eight busiest hours with stacks, flown again under it with every position kept: 106 real holds, 12 left out of turn (11.3%), none from above. Every one of the 12 was a pair that reached the stack between 10 seconds and 3 minutes apart, most within 100 seconds, the second lower than the first: it had been given its level early, often at handover 45 NM out, before the first had been handed over or sent to the stack. It held below the first and left first. A second refusal, `--stack-rule ahead` (among aircraft still on their way to a stack, none given a level at or below one more than 2 NM nearer the fix), was flown on 18 of the 48 hours `built` was measured on before it was stopped: 4 losses of separation against 1, 8 go-arounds against 10, 2 pairs inside the spacing against 6, and 11 real holds out of turn in 92 against 11 in 98. It stays an option, off. A refusal at the time a level is given cannot see an aircraft not yet on its way; what would is levels given in the order aircraft will reach the stack, which is the network's job and what a round of its own flying might teach.

**Self-improvement round 1** (the user's direction of 11 December: keep improving every area, with recursive self-improvement where it helps; `runs/pupil/round1`). The standard flies 80 training-day hours with surprises (32 mixed, with an emergency, a landing rate or a closed runway each three times in ten; 16 with a change of runway; 16 with storms; 16 ordinary; days `train` and `train2`, 13 arrivals or more, never the practice or test hours), every look kept. Its flights with at most one loss of separation are made ready as flown (`pupil tried`), and the trial-world network learns on from them beside its own lessons, with every change tried and the answers held after trying counting 10 times (one fit, 4 passes). The new network then flies the 48 practice hours and the eight busiest hours of each surprise against the standard on the same hours. The two rounds of 3 December, 16 hours each, changed nothing that could be measured; this one is five times the size. A new network replaces the standard only by the user's decision.

**Round 1's result** (12 December; `runs/pupil/round1/README.md`). The standard flew the 80 hours with 12 losses of separation of every kind (8 between arrivals, 3 with departures, 1 with other traffic) and 19 go-arounds in 1,517 arrivals: 9 of the losses in the 16 hours with a change of runway, 3 in the 32 with mixed surprises, none in the hours with storms or with none. Four networks were taught from the round and flown on the eight busiest closed-runway hours, where the standard has no loss of separation. All four lost separation there. The first, the standard taught 4 more passes with the round added, held far more aircraft (56 against 32 over 5 hours) and was slower (26.70 minutes per arrival against 22.86). A control taught the same 4 more passes without the round did the same, so teaching a finished network on is itself the fault (its learning rate's warm-up runs again). The fair test repeats the standard's own fit, which is seeded and gave the standard again to the last bit, with the round added: that network had 18 losses of separation in the 8 hours against none, 12 in one hour. Learning from its own flying this way does not improve the network, as with the rounds of 3 December, and none of the four is kept as the standard.

Two things follow. A network's behaviour on a closed runway changes a great deal with small changes to its lessons, so one fit says little and a round would need several to be judged. And the eight busiest practice hours have now chosen between many networks and rules: the standard is the one that did best on them, so a new network will tend to look worse there than it is. The round's 80 training-day hours show the standard where it was not chosen: a change of runway is its weakest surprise (9 losses of separation in 16 hours), not a closed runway.

**Carry-over through a change of runway, on fresh hours** (12 December; `runs/pupil/change_carry_fresh`). Round 1's five change hours that lost separation, flown again with every position kept: 3 of the 9 losses came within two minutes of the change, when every aircraft is handed over afresh and the network plans them all again at once. `fly --change-carry` keeps each aircraft's instructions through the change. On the eight busiest practice change hours it had looked worse (8 losses against 4), but those hours favour the standard. On 48 fresh training-day hours with a change (round 1's 16 and 32 more), the standard had 27 losses of separation of every kind and carry-over 13, with 19 go-arounds against 16, 14 pairs inside the spacing against 11 and 20.02 minutes per arrival against 19.86; carry-over had fewer losses in 13 hours and more in 4 (a difference this size by chance about 2% of the time). It acts only at a change. **The user's decision of 12 December: carry-over is standard** (`fly` has it on unless told `--no-change-carry`).

With carry-over, the losses left in the change hours no longer come at the change; 7 of 12 traced involve aircraft at a stack, two of them pairs holding at the same level at the same fix. One level to one aircraft in a stack (`APPROACH_STACK_LEVELS=1`) on the same 32 fresh hours: 15 losses of separation against 11, fewer go-arounds (9 against 11) and pairs inside the spacing (2 against 9), 0.8 minutes an arrival slower. Not a gain; it stays off.

The surprise network flying through a change (`--surprise-for-changes`), the choice of 7 December made again on the same 32 fresh hours with carry-over: 27 losses of separation of every kind against 11, 3.3 minutes an arrival slower. The ordinary network stays the one that flies through a change.

**Stack order against the real controllers, like for like** (12 December; `scripts/real_stack_practice48.py`, `scripts/real_ooturn_gaps.py`). The real controllers' yardstick (5.9% of 7,213 real exits from a stack out of turn) is from ordinary days, while most of the network's out-of-turn exits counted since 11 December were in hours with a surprise that never happened in reality (a closed runway, a landing rate, a change of runway). On the same 48 practice hours, with nothing added, the real controllers took 116 aircraft off a stack, 7 out of turn (6.0%) and 1 from above; the network under `built` held only 26, 6 of them taken off out of turn (23%) and none from above. So per hour the network takes an aircraft off out of turn about as often as the real controllers did (6 against 7 in 48 hours); it holds far fewer aircraft, which makes its share look worse. And the real controllers' out-of-turn exits are of the same kind as the network's: over every real day, the one that left first had reached the stack a median 94 seconds after the one still holding (half within 100 seconds), and was lower than it in 82% of cases.

**The 120 test hours with the standard of 12 December** (the user's go; `runs/pupil/test120_44_standard_12_december.csv`, `runs/pupil/fly_test120_44.sh`, from `main` at b5f3cd6). The same network, pair and world as on 9 December, now with the stall guard, the `built` stack rule and the climb-out check (the cutoff and carry-over act only at a change of runway, and the test hours have none); flown once, to report only.

| 120 test sessions, 1,785 arrivals | Landed | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The trial-world network, 9 December | 1,784 | 2 | 0 | 0 | 2 | 3 | 17.08 |
| The standard of 12 December | 1,785 | 2 | 1 | 0 | 3 | 3 | 17.11 |
| The real controllers, the same hours scored by the same code | 1,785 | 4 | 5 | 0 | 14 | | 17.8 |

Every arrival landed (the stall guard brought in the two that would have been left holding). 1,910 departures went, waiting 1.39 minutes on average; the departure controller held 102 for 313 minutes. The losses were in sessions 43, 74 (between arrivals; 74 lost separation on 9 December too) and 59 (with a departure). The network held 31 aircraft in stacks, 3 taken off out of turn and none from above; the real controllers on the same hours held 305, 26 taken off out of turn and 15 from above (`scripts/real_stack_test120.py`).

**The 120 test hours with the standard of 15 December** (the user's go of 16 December; `runs/pupil/test120_45_standard_15_december.csv`, `runs/pupil/fly_test120_45.sh`, from `main` at b858f60). As on 12 December, with the hold area and the no-closer rule added; flown once, to report only.

| 120 test sessions, 1,785 arrivals | Landed | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The standard of 12 December (its three flights) | 1,785 | 2, 4, 0 | 1, 0, 0 | 0, 1, 1 | 3, 0, 2 | 3, 6, 12 | 17.11, 17.10, 17.16 |
| The standard of 15 December | 1,785 | 1 | 0 | 0 | 5 | 3 | 17.14 |
| The real controllers, the same hours scored by the same code | 1,785 | 4 | 5 | 0 | 14 | | 17.8 |

One loss of separation of every kind (session 34, between arrivals), against the real controllers' 9, and five go-arounds against their 14. That's within the spread of the 12 December standard's three flights, so the hold area and the no-closer rule neither help nor harm on ordinary traffic, as their fresh-hour checks found. 1,909 departures went, waiting 1.37 minutes on average; the departure controller held 98 for 295 minutes. The network held 34 aircraft in stacks, 3 taken off out of turn and none from above (the real controllers on the same hours held 305, 26 out of turn and 15 from above).

**The 120 test hours with the standard of 18 December** (the user's go of 19 December; `runs/pupil/test120_46_standard_18_december.csv`, `runs/pupil/fly_test120_46.sh`, from `main` at 425ce51). As on 15 December, with the closure hold, handover clear of storm cells (neither acts on these hours, which have no surprises), the level margin of 300 ft and the departure band added; flown once, to report only.

| 120 test sessions, 1,785 arrivals | Landed | Losses of separation between arrivals | with a departure | with other traffic | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- | --- |
| The standard of 12 December (its three flights) | 1,785 | 2, 4, 0 | 1, 0, 0 | 0, 1, 1 | 3, 0, 2 | 3, 6, 12 | 17.11, 17.10, 17.16 |
| The standard of 15 December | 1,785 | 1 | 0 | 0 | 5 | 3 | 17.14 |
| The standard of 18 December | 1,785 | 2 | 0 | 0 | 1 | 2 | 17.14 |
| The real controllers, the same hours scored by the same code | 1,785 | 4 | 5 | 0 | 14 | | 17.8 |

Two losses of separation (sessions 53 and 96, both between arrivals) against the real controllers' 9, and one go-around against their 14, at 17.14 minutes per arrival against their 17.8. That's within the spread of the earlier standards' flights (1 to 5 losses), as the margin's and the band's fresh-hour checks led one to expect on ordinary traffic. 1,910 departures went, waiting 1.35 minutes on average; the departure controller held 95 for 288 minutes. The network held 30 aircraft in stacks, none taken off out of turn or from above (the real controllers on the same hours held 305, 26 out of turn and 15 from above).

**Every surprise on fresh hours, with the standard of 12 December** (13 December; `runs/pupil/stocktake_fresh`, with round 1's and the change sets' records). Training-day hours never used to choose anything, so a fair baseline for each surprise (the eight busiest practice hours have chosen between many setups and favour the standard):

| Fresh training-day hours | Hours | Arrivals | Landed | Losses of separation, every kind (hours with one) | Go-arounds | Pairs inside the spacing | Minutes per arrival |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Ordinary (round 1) | 16 | 288 | 288 | 0 | 1 | 0 | 17.02 |
| Storms (round 1 and seed 9404) | 32 | 602 | 602 | 0 | 1 | 2 | 17.26 |
| A landing rate (seed 9402) | 16 | 304 | 304 | 0 | 0 | 3 | 19.40 |
| An emergency (seed 9403) | 16 | 318 | 318 | 1 (1) | 1 | 1 | 17.85 |
| Mixed surprises (round 1) | 32 | 647 | 645 | 3 (3) | 12 | 2 | 18.58 |
| A closed runway (seed 9401) | 16 | 363 | 355 | 6 (4) | 6 | 7 | 22.86 |
| A change of runway, with carry-over (seeds 9302, 9305) | 48 | 899 | 899 | 13 (9) | 16 | 11 | 19.86 |

A closed runway and a change of runway are where the losses are: about one loss of separation in every three or four such hours, against none in 64 hours of ordinary traffic, storms or a landing rate. The 8 aircraft not landed with a closed runway were all in one hour of 33 arrivals with the runway shut for 14 minutes, still holding when the hour ended.

**The hold area** (13 December; `runs/pupil/hold_area`; `APPROACH_HOLD_AREA_NM`, off). The fresh closed-runway hours' losses, traced, were mostly at stacks: an aircraft in a hold changing level onto one passing close to its stack, or onto another holding just below it. With the option, the safety check's look-ahead takes an aircraft holding at a fix and any other within 5 NM of that fix to be separated by height alone, wherever their predicted tracks put them, as a real hold's airspace is protected. Over 160 fresh hours (three sets of closed-runway hours, two of a change of runway, mixed surprises and ordinary traffic): 27 losses of separation of every kind against 39, a third fewer, with go-arounds (73 against 75) and pairs inside the spacing (35 against 39) a little fewer and the time about the same; six of the seven sets had as few or fewer, one had one more. A difference this size comes by chance about 20% of the time. The user's to decide.

**The user's decision of 13 December.** The hold area is standard: `fly` has it on at 5 NM (`--hold-area`, `pupil.HOLD_AREA_NM`; `--hold-area 0` turns it off, and an `APPROACH_HOLD_AREA_NM` set in the environment is kept). The safety check itself still has it off where nothing sets the variable, as with the stack rule, so the teacher and the tools that do not fly are unchanged.

**The level margin on fresh hours** (13 December; `runs/pupil/level_margin_fresh`). The safeguards of 6 December (`--level-margin 300 --catch-up 300`) flown in the standard of 12 December, hold area off, on the hold area's first fresh closed and change hours. Stopped after 24 of 48: one closed-runway hour jammed, with two thirds of the network's instructions kept back and 13 losses of separation (the standard 3, the hold area none). Over the 24 hours: 16 losses against 8 for the standard and 5 for the hold area; without that hour, level and slower. It stays off.

**What the hold area leaves** (13 December; `runs/pupil/safety_options`). The fresh hours that still lost separation with the hold area, flown again with every position kept: of 18 losses, 7 were an aircraft caught from above by one coming down faster (often after a speed change, which the check does not look at in `fly`), 5 an aircraft sent to a fix or a hold at a level taken there (such instructions are not checked), 3 a pair already inside the minima made closer (let through because their loss was already predicted), 1 an aircraft in one predicted loss given a level onto a third, and 1 a climb after a cancelled approach. Four options were built for these, all off. The first three together did harm on the loss hours (10 losses against 7 in five hours): the rule against a loss with a new aircraft kept aircraft from leaving a shared level, and it is dropped. The route check, the speed check and the rule against making a predicted loss closer are being measured one at a time on 48 fresh hours.

**How much a flight moves on chance** (14 December; `runs/pupil/noise_and_options`). A control was added, `APPROACH_TRY_RESEED`: trying's draws of crews from another seed, nothing else changed. The standard reseeded on the 48 fresh hours it was chosen on had 40 losses of separation and, reseeded again, 23, against 11 in its own flights of them. Most come in cascades: one closed-runway hour has been flown nine ways with 0 to 13. Traced, the cascade is the stacks overflowing while the runway is shut, full to FL150 with levels doubled for an hour. So differences of a few losses on 48 hours, or of a third on 160, cannot be told from chance, and the earlier choices made on them (the hold area among them) rest on less than they seemed. Of the options flown against it, the rule against making a predicted loss closer (`APPROACH_NO_DEEPER`) had 9 losses and, reseeded, 27 (the standard 11 and 40 on the same draws; 23 on a third): a mean of 18 against 25, fewer on the same draws both times, mostly smaller cascades, at some five more go-arounds in 48 hours. Not proven, with this noise. No harm on 48 more fresh hours with no surprise or mixed ones (3 losses against 2, go-arounds and time the same). Flow control (`APPROACH_FLOW_CAP`, an arrival held back while its stack is full) did not stop the cascades as built. On the user's go of 14 December the 120 test hours are being flown twice more, reseeded, to put a spread on the benchmark's numbers.

**The 120 test hours flown three ways** (14–15 December, the user's go; `runs/pupil/test120_reseeds`). The standard of 12 December flown twice more on the test hours, reseeded only, to show the spread on the benchmark's numbers. Losses of separation of every kind: 3, 5 and 1 (the real controllers 9); go-arounds 3, 0 and 2 (14); minutes per arrival 17.11, 17.10 and 17.16 (17.8); every arrival landed each time. No hour lost separation in more than one flight. On ordinary traffic the comparison with the real controllers holds on every flight; pairs landing inside the spacing moved most, from 3 to 12.

**The user's decision of 15 December.** The no-closer rule is standard: where the look-ahead already has a loss of separation between two aircraft, an instruction that brings them closer at their closest is blocked. `fly` has it on (`--no-closer`, `pupil.NO_CLOSER`; `--no-closer off` turns it off, and an `APPROACH_NO_DEEPER` set in the environment is kept). Chosen on 48 fresh surprise hours, each flown twice with the same draws as the standard: 36 losses of separation against 51, with a few more go-arounds; on 48 more fresh hours without surprises or mixed, 3 against 2, the same go-arounds and time. The safety check itself still has it off where nothing sets the variable, as with the stack rule and the hold area.

**The closed-runway cascade** (15–16 December; `runs/pupil/stack_levels_flow`). The worst closed hour flown with every position kept showed how it starts: an aircraft holding at FL120 was climbed onto FL130, where another held, and that one later onto FL140, where a third held. The safety check let each climb through because the aircraft was already in a predicted loss. Two pairs then held at one level for up to 50 minutes. Five ways were measured against today's standard on the same fresh hours and draws. Flow control alone and one level per aircraft alone both made things worse. Together they helped on the closed hours (12 losses of separation against 18 over two draws), but lost separation on ordinary and change hours where the standard didn't: flow control held arrivals back after every handover, even in quiet hours, and the one-level rule blocked 3 to 10 times as many instructions. Counting recent handovers fixed the first but let the cascade back. One level per holder only (`APPROACH_STACK_LEVELS=holders`) does no harm on 16 ordinary hours or 32 change hours, and had 15 losses against 18 on the closed hours, which is within chance. Everything stays off. A long closure fills both stacks whatever the rules do, so a fix big enough to see probably has to hold arrivals further back or divert them, as area control would. That's a change to the world, and the user's decision.

**The closure hold** (16–17 December, the user's go; `runs/pupil/closure_hold`). With the runway closed, area control stops sending arrivals in: `APPROACH_CLOSURE_HOLD` (off) holds back every arrival due from when a closure is told until the given minutes before it reopens, then hands them over in turn, one every 90 seconds, their minutes counted from when they were due. A change of runway isn't held for. On 32 fresh closed-runway hours (two draws) against today's standard on the same draws: held until five minutes before reopening, 7 losses of separation against 18, 16 go-arounds against 21, 9 pairs inside the spacing against 21, 721 of 726 landed against 710, at 22.90 minutes per arrival against 22.40. Held until it reopens, 8 losses but 24 go-arounds and 24.77 minutes. On 32 mixed hours both were level with the standard (2 losses against 3). The stacks no longer overflow: the worst closed hour had 0 and 2 losses against 0 and 9. Making it standard is a change to the world, so it's the user's decision.

**The user's decision of 17 December.** The closure hold is standard, five minutes before reopening: `fly` has it on (`--closure-hold`, `pupil.CLOSURE_HOLD_MIN`; `--closure-hold off` turns it off, and an `APPROACH_CLOSURE_HOLD` set in the environment is kept, empty being off). It changes the world only while the runway is closed: ordinary hours and changes of runway fly as before.

**Every surprise on fresh hours, with the standard of 17 December** (`runs/pupil/stocktake_17dec`). On new training-day seeds never used to choose anything, 16 hours of each surprise, 1,568 arrivals, every one landed. Losses of separation of every kind: a closed runway 3 (12 go-arounds), a landing rate 2 (6 pairs inside the spacing), an emergency 1, storms none, a change of runway 2. No aircraft flew into a storm cell, so stage 6's gate is met on these 16 hours. The aircraft in an emergency was brought in ahead of others in 15 of its 16 hours. Of 121 aircraft taken off a stack, 9 left out of turn (7.4%; the real controllers 6% on ordinary days) and none from above.

**Stage 6 on 100 fresh storm hours** (17 December; `runs/pupil/storms100`). The gate isn't met: on 100 storm hours never used to choose anything, 1,926 arrivals all landed, but aircraft went into a cell 9 times in 6 hours and there were 8 losses of separation in 7 hours (5 go-arounds, 17.72 minutes per arrival). The stocktake's 16 clean storm hours were partly luck. An entry counts a cell moving onto an aircraft as well as an aircraft flown into one. Traced, every entry was an arrival handed over less than two miles from a cell drifting towards it, inside it 11 to 32 seconds later and at most 1.1 NM deep, still on the heading it was handed over on. The AI flew none in. In reality the crew and the area controller would already be going round the cell.

**Arrivals handed over clear of storm cells** (17 December; `runs/pupil/storms100/handover_clear`). The user's decision: an arrival whose way ahead at handover runs into a cell is handed over already on the heading its crew would take round it. Cells stay as drawn. On the same 100 storm hours no aircraft went into a cell (against 9). The losses stayed at 8, in 6 hours rather than 7, with 3 go-arounds against 5 and 17.78 minutes per arrival against 17.72. 45 hours came out exactly as before. The user made it standard the same day (`fly --handover-clear`, on unless told `off`). Stage 6 now fails on its losses alone. Traced, none of the eight had anything to do with the storms (the nearest cell was 14 to 30 NM away each time). Five were an aircraft sent down where the height between it and another depended on how fast each came down, and one came down slower or faster than the look-ahead had it; the others were two arrivals turned onto final together at one level, an arrival sent down through a departure's level, and a pair just inside 3 NM (`runs/pupil/storms100/handover_clear/traces`).

**The same 100 hours with no storms** (17 December; `runs/pupil/storms100/calm`). As a control, the 100 storm hours flown again with no cells: 6 losses of separation in 5 hours (against 8 in 6 with the storms), 5 go-arounds (3), 17.53 minutes per arrival (17.78). Only one hour had a loss both ways. The storms cost a quarter of a minute per arrival and add no more losses than chance gives. What stops stage 6 passing is the losses the AI has in hours as busy as these whatever the weather, about one in 320 arrivals, which is also what stands between stage 3 and its gate. Next: the safety check's level margin (300 ft) on the same 100 storm hours, as it was built for the kind of loss that makes up five of the eight.

**The level margin on the 100 storm hours** (18 December; `runs/pupil/storms100/level_margin`). With `--level-margin 300` the losses between arrivals went from 7 to 3, but those with departures from 1 to 3, and go-arounds from 3 to 6: 6 losses in all against 8, level within chance. Traced, two of its new losses were an arrival sent down across a departure's climb-out that the look-ahead had climbing well above it, and that the departure controller stopped, as the arrival came, at the level the arrival was coming down through (the standard's loss with a departure in hour 58 was the same). The third was a catch-up from above after a speed reduction. The safety check now has an option for the departures (`APPROACH_DEP_BAND`, off): a climbing departure is taken to be anywhere between where it is and where its climb takes it. The margin and the band together are being flown on the same 100 hours.

**The level margin and the departure band on the 100 storm hours** (18 December; `runs/pupil/storms100/margin_band`). Together: 3 losses of separation in 2 hours (2 between arrivals, 1 with a departure), against 8 in 6 hours for the standard and 6 for the margin alone; 5 go-arounds (3), 11 pairs inside the spacing (6), 17.65 minutes per arrival (17.78). The band took away the two losses with departures the margin had brought. The two hours left (9 and 58) have a loss in every way they have been flown. Fewer losses, but more go-arounds and close pairs, and the hours change a lot by chance, so the two together are being flown on the same hours with no storms, against the control's 6 losses.

**The margin and the band with no storms** (18 December; `runs/pupil/storms100/margin_band_calm`). On the same 100 hours with no storms: 4 losses of separation against the control's 6, 2 go-arounds (5), 6 pairs inside the spacing (9), 17.57 minutes per arrival (17.53). Over the 200 hours with and without storms, 7 losses against 14 at the same time per arrival; seven hours had a loss with the standard and not with these two, and two the other way round. Before either is put to the user as standard, the two are being flown on the stocktake's 80 fresh surprise hours (closed runway, landing rate, emergency, storms, change of runway), since the margin jammed a closed-runway hour on 13 December.

**The margin and the band on the surprise hours** (18 December; `runs/pupil/stocktake_17dec/margin_band`). On the stocktake's 64 fresh surprise hours: 8 losses of separation against the standard's 8, 17 go-arounds (20), 12 pairs inside the spacing (10), 19.54 minutes per arrival (19.73). Better on the landing rate (0 against 2) and the emergency (0 against 1), level on the closed runway (3 and 3), worse on the change of runway (5 against 2). Three of 1,261 arrivals were not landed by the end of their hour, two of them in a closed-runway hour with 27 held back by area control. Traced, the change-hour losses were not the margin's own doing in any plain way (a first reading put one down to it; it was the ordinary test of the safety check that kept back the descent that would have parted that pair), but 16 new change hours (`runs/pupil/chg_new`) bore the result out: 3 against 1, so 8 against 3 over 32 change hours. Over all 264 hours flown both ways (100 storm, 100 without storms, 64 surprises): 15 losses against 22. The 48 practice hours were then flown both ways (`runs/pupil/margin_band_practice48`): 1 loss each, no go-arounds either way, 17.16 minutes per arrival against 17.18, departures waiting 0.1 minutes more. Over all 312 hours flown both ways, 16 losses against 23; twelve hours better and six worse, which chance alone would give about one time in eight. Put to the user, 18 December. With the 16 new change hours, 344 hours and 19 losses against 24.

**The margin paused around a change of runway** (18 December; `runs/pupil/chg_margin_paused`, option `APPROACH_MARGIN_CHANGE_MIN`, off). With the margin paused from the cutoff until 10 minutes after the change, the 32 change hours had 6 losses of separation, against 8 with the margin on throughout and 3 with the standard. It does not bring them back, and the hours with a loss were mostly different ones each way, so the change hours' difference may be chance as much as the margin. The option stays off.

**The level margin and the departure band made standard** (18 December). The user's decision, with the change hours put to them: `fly` has the margin at 300 ft and the band on unless told `--level-margin 0` or `--dep-band off`. The change of runway, where they did worse, is the next thing to work on.

**The change of runway with the new standard and `--stack-seen`** (18 December; `runs/pupil/chg_stack_seen`). The stack rule that would have stopped change hour 3's loss (an aircraft climbed to the level of a stack another had just left counts that one as still there) gave 6 losses on the 32 change hours, against 8 for the new standard and 3 for the old. No fix; it stays off. Two different changes both at 6 raise the question whether the old standard's 3 was partly luck; the change hours are being flown again with the trying seed changed, to see how far they move by chance.

**The change hours' gap was mostly chance** (18 December; `runs/pupil/chg_old_reseeded`). The old standard flown again on the 32 change hours with only trying's draws changed had 7 losses of separation (against its first 3), with the new standard at 8 and its two variants at 6. The old standard's 3 was luck; the margin and the band are not plainly worse on a change of runway. The change hours have about one loss in every four or five hours whichever way they are flown, against about one in fifty in ordinary busy hours: that is the thing to work on.

**Where the change hours' losses fall** (18 December; `runs/pupil/chg_traces`). Traced, every loss but a marginal one with other traffic falls in the first 17 minutes after the change, while the aircraft already in the air are turned round for the other runway; in four of the five both aircraft were carried over from before the change. They come from bunches of two or three arrivals within three miles and a thousand feet of each other, all re-sequenced at once and parted by climbs and descents through each other's levels.

**Trying's margin around the change** (19 December; `runs/pupil/chg_try_margin`, option `APPROACH_CHANGE_TRY_MARGIN`, off). With trying counting a pair within half a mile of a loss of separation as one in its copies, from the cutoff until 20 minutes after the change, the 32 change hours had 6 losses: the same as the margin paused and `--stack-seen`, and within the 3 to 8 that chance gives these hours. Not a fix; it stays off. Three rules aimed at the change have come out the same, so the change hours' losses are not reached by a rule in the safety check or the look-ahead.

**Teaching round 2** (the user's go of 19 December: teach the network; `runs/pupil/round2`). The standard flew 48 training-day hours with a change of runway, and two networks were taught from the minutes around each change: one from what trying found better among the changes it tried, one from that and the hours flown cleanly. Neither helped. On the 32 change hours (the standard 8 losses of separation), the first held aircraft far too readily (3 losses of separation in 5 hours, 33.6 minutes an arrival) and the second had 6 losses but 23 go-arounds against 9 and 23.4 minutes an arrival against 18.9. The fit's own seed matters more: fitted again from the same lessons with seeds 1, 2 and 3, the network had 1, 0 and 9 losses of separation on those hours (with 5, 12 and 8 go-arounds, 19.2 to 19.4 minutes an arrival), and the standard, seed 0, is one of the two that handle a change badly. A blend of seeds 0, 1 and 2 (`fly --blend`, their answers averaged) had 2. The good seeds were chosen on those hours, so they were flown again on 31 fresh change hours: the standard 8 losses of separation, seed 1 6, seed 2 5 and the blend 4 (with 4, 3, 9 and 8 go-arounds; 20.1, 19.2, 19.2 and 20.0 minutes an arrival). The gap mostly closes on fresh hours; most of it was the luck of choosing the best on the hours that judged them. Over all 63 change hours the standard had 16 and the others 5 to 7, so it looks a little weaker at a change than its siblings, by an amount these hours cannot pin down. On every other kind of hour the standard has records for (the 48 practice hours and 16 each with a closed runway, a landing rate, an emergency and storms; the user's go of 20 December), the blend had 7 losses of separation against the standard's 5, with the same time an arrival: level within chance. Over the 143 hours, fresh change hours included, 11 against 13. Neither a reseeded network nor the blend is clearly better than the standard, and none replaces it.

**The benchmark, packaged** (the user's choice of 20 December: package the benchmark; `approach/benchmark.py`, `runs/benchmark`). `python -m approach.benchmark fly --entrant <module:Class>` flies any controller on the 120 test hours in the world our AI is tested in (the trial world, Gatwick's departures and the departure controller, the other traffic, every arrival from its handover), with every instruction through the same safety check (the rules of the standard of 18 December), and scores it by the same code; `table` sets runs beside the real controllers and our AI on the hours all flew. The real controllers' rows on the test hours are kept (`runs/benchmark/real_controllers.csv`: 1,776 of 1,785 landed, 4 losses of separation between arrivals and 5 with departures, 14 go-arounds, 17.74 minutes an arrival). An entrant is a `Controller` taking the airport and the runway; the rules controller is the worked example and the first row after ours. The README's section "The benchmark: enter your own controller" says how to write one and put it in the table.

**A sharper yardstick: close calls** (the user's choice of 20 December; `runs/pupil/yardstick`). Losses of separation had become too rare to tell two good controllers apart in tens of hours, so every flight now also counts close calls: pairs of arrivals less than 1,000 ft apart that came within 10% of their horizontal minimum (3.3 NM, or 2.75 NM established on the final), away from the runway, each pair once a session (`close_calls`), with wider bands at 20%, a third and a half as extra columns. The band was chosen on the 32 change hours flown four ways. Without trying (a known large difference) it told the two apart as clearly as losses of every kind and more clearly than losses between arrivals (t 7.1, against 7.0 and 5.5), and of the four bands it goes with losses most closely hour by hour (0.80). It found no difference between today's network and seed 2 of its fit, where losses had (t 2.8) because seed 2 was picked on those hours' losses; the fresh hours had shown the two level. Flying the same network with trying's draws from another seed moved it by chance alone (40 against 52). The gain is modest: for a good controller close calls are about five times as common as losses, and a large difference shows in roughly 40% fewer hours than with losses between arrivals. Close calls add to losses of separation; they don't replace them. The real controllers' rows on the test hours and the benchmark's table carry them. On the 120 test hours the real controllers had 7 close calls and our AI 47, against 4 losses between arrivals and 2 (21 December; our AI's test hours flown again from the same code, every other figure as in its record). Traced on eight of its hours, 11 of our AI's 16 close calls were an aircraft turned onto the final about 3 NM from another at nearly the same height; the real controllers' were almost all pairs in line on the glide path at the 10 NM edge. So our AI runs the join of the final tighter than the real controllers do, and that is the next thing to work on.

**Trying's margin at the join of the final** (21 December; `runs/pupil/join_margin`, option `--margin 0.4`, off). With trying counting a pair within 3.3 NM of the other, closing, as a loss of separation in its copies, the AI flew 144 hours (the 48 practice hours, the 32 change hours and 16 each of the other four surprises) against the standard on the same hours. Close calls went from 110 to 36 (paired t −6.0); losses of separation (14 against 13), go-arounds (25 against 21) and pairs inside the spacing (14 against 16) were level within chance; every arrival landed; it cost about 8 seconds an arrival, and nothing on the practice hours. The standard's hours all came out exactly as in their records. Before this, trying's margin only around a change of runway (`APPROACH_CHANGE_TRY_MARGIN`) had come out level on losses; on close calls it was 23 against 40 on the change hours (t −2.1). The user's decision of 21 December: the margin is standard. `fly` has trying's margin at 0.4 NM unless told otherwise (`--margin 0`), so every flight from here on leaves that room.

**The 120 test hours with the standard of 21 December** (the user's go of 21 December; `runs/pupil/test120_47_standard_21_december.csv`, `runs/pupil/fly_test120_47.sh`, from a frozen copy of 3ab2292). With trying's margin of 0.4 NM: every one of the 1,785 arrivals landed; 1 loss of separation between arrivals and none with departures or the other traffic (the standard of 18 December: 2, 0 and 0; the real controllers: 4, 5 and 0); 9 close calls (47; the real controllers 7); 3 go-arounds (1; 14); 3 pairs inside the spacing (2); 17.11 minutes an arrival (17.14; 17.74) and departures waiting 1.27 minutes (1.35). The benchmark's "Our AI" row is now this run. Further out than 3.3 NM our AI still runs more pairs near the minimum than the real controllers (149 against 37 within 4 NM).

**Shadow mode brought up to today's standard** (the user's go of 21 December; `approach/live/shadow.py`, `runs/shadow/flown_again_2026-12-21.json`). `run` and `refly` now fly the standard by default: the standard's network with its pair, trying with its margin, the turns away from traffic and the emergency look, the stall guard, the safety check's rules of the standard and crews pressed down as real ones are (`--pupil planner`, `--pupil kept`, `--rules none` and the rest fly the earlier ways). The fifteen recorded live hours flown again offline with it: 250 arrivals, all landed, no loss of separation, no go-around, no pair inside the spacing, 2 close calls. On the 206 aircraft both landed in thirteen of the hours it took 16.96 minutes from handover to landing against the real controllers' 15.69. Not yet in it: live departures and the other traffic (the arrivals are flown alone), and a change of runway part-way through a live hour.

**Runway changes with the standard of 21 December** (`runs/pupil/change_options_21dec`). Three options flown on the 32 change hours on top of the new standard and judged by close calls: `--stack-seen` (15 close calls against the standard's 14, 5 losses against 6), four sets of crews in trying (13 and 3, twice the computing) and trying's margin at 0.6 NM (18 and 8). None takes away close calls at 3.3 NM or losses beyond chance; each trims pairs within 4 NM a little. All stay off. The change hours' losses come in the bunches re-sequenced after the change, which no rule or margin tried so far reaches.

**Live departures and other traffic in shadow mode, and a flaw in the recorded hours** (the user's go of 21 December; `approach/live/traffic.py`, `World.foresight`). The feed's aircraft are sorted as they are seen into Gatwick arrivals, Gatwick departures and other traffic; the last two fly in the simulator where they really are, known up to now and projected straight ahead from there. Two live hours of 6 December flown again with them, twice each: 74 of 74 arrivals landed, no loss of separation between arrivals or with a departure, one with other traffic in one of the four flights (the real controllers: none). Building it showed that in the recorded hours, the test hours among them, the safety check and the look-ahead's copies read that traffic's real future tracks (`World.other_positions` and `departed_positions` asked for a time still to come). Every figure with departures or other traffic since 8 December had that help. `APPROACH_FORESIGHT=0` flies without it: on 14 training days the straight-on projection is 0.3 to 0.5 NM out after a minute, 1.5 to 1.8 after two and about 10 after five. It is on by default so that every record still comes out the same. What it was worth is being measured; whether hours are flown without it from here on, and the test hours again, is the user's decision.

**Flying without foresight, and why the network kept meeting other traffic (22 December).** In every recorded hour the safety check and the look-ahead had read where departures and other traffic really went next. Without that, 36 judging hours went from 2 losses of separation to 7 (762 arrivals; [`runs/pupil/round3`](../runs/pupil/round3/README.md)), with the traffic seen as on radar and its next minutes guessed from what aircraft like it did on other days. A margin in the look-ahead (6 losses) and a rule for the simulated departure controller (6) made no difference beyond chance. Then the cause was found: the network had never been shown an aircraft it does not control. Its picture has a row for each arrival and, of the departures, only how many wait to go. A guide (`APPROACH_TRAFFIC_GUIDE=known`, off) that makes the smallest change of level or heading that keeps an arrival clear of traffic for three and a half minutes, and of other arrivals for two (`APPROACH_GUIDE_PAIRS_S=120`), took the network flying alone from 180 losses of separation to 64 over 80 hours, no slower ([`runs/pupil/round4`](../runs/pupil/round4/README.md)). With the look-ahead, on the 36 hours, the guide (leaving alone what the look-ahead has just told an aircraft, `APPROACH_GUIDE_YIELDS=1`) has 2 losses of separation, as many as with foresight, against 7 without it, and nobody left in the air; pairs landing inside their spacing went from none to 5 (2 with foresight). With the departure rule (`APPROACH_DEP_LEVELS=1`) on top, and with 30 fresh hours of the five surprises added, 66 hours and 1,327 arrivals: 3 losses of separation with foresight, 13 without it, 3 without it but with the guide and the rule, at 18.81, 18.99 and 18.85 minutes an arrival. The user made that the standard on 23 December. The network is being given eyes for the traffic, and lessons from the guided flights: the first network taught so drifted from its ordinary flying and was stopped; the eyes are now a part of their own that adds nothing where they show nothing.

Two other findings of the day. The network brings arrivals down early: a tenth of its vectoring is lower than real arrivals fly at that place (theirs, a hundredth), and 43 of its 70 losses with traffic were there; a floor from the real arrivals' heights (`APPROACH_REAL_FLOORS=6500`, off) took them from 70 to 53, and the guide does more. And the altitude other crews have selected, which aircraft broadcast, makes the guess of their next two minutes only a little better.

**Round 5: how high the other aircraft may be** (23 December; [`runs/pupil/round5`](../runs/pupil/round5/README.md), option `APPROACH_GUIDE_SPREAD_S`; the standard at 60 s from 25 December, the user's decision). In a live hour a departure level at 5,300 ft climbed faster than guessed and lost separation with an arrival. The guess is the middle of what 20 aircraft like it did, and a minute ahead it is more than 1,000 ft out 14% of the time for a departure flying level; the band between their lowest and highest tenth misses by that much 1.8% of the time. With the guide allowing for that band for the next minute, the four flights of the recorded live hours had no loss of separation (one without it), and 36 judging hours and 80 quick ones came out level. A fault in shadow mode was found and put right on the way: an arrival judged a second time flew as other traffic beside the AI's copy of it.

**Not built yet.** Time-based spacing behind heavy aircraft on days from March 2025: the wake distances are kept as distances, which is the safer side; the reference wind it needs is a question for a Gatwick controller.

### The safety check flying holding aircraft round their racetracks (27 November)

In the safety check's look-ahead (the response model) a holding aircraft stayed where it was, though a hold reaches up to about 8 NM from its fix. With the option `--check model+holds` (branch `holders-fly`; `ResponseModel(holders="fly")`) each holding aircraft near a published hold flies it as the simulated pilots do: in to the fix, a turn the published way, a one-minute leg out (a minute and a half above FL140), a turn back. Its leg is told from its heading and its distance from the fix. One given a heading flies that heading. The same 48 training sessions as `train48_sim5_ga` ([`runs/lookahead/train48_sim5_holds.json`](../runs/lookahead/train48_sim5_holds.json)):

| | Minutes per arrival (08R / 26L) | Landed | Losses of separation | Go-arounds | Gaps inside the minimum |
| --- | --- | --- | --- | --- | --- |
| Look-ahead, holders flying their racetracks | 18.35 (20.67 / 17.62) | 753 | 2 | 3 | 0 |
| Look-ahead, as `train48_sim5_ga` | 18.29 (20.44 / 17.61) | 753 | 2 | 3 | 1 |
| Competitor, holders flying their racetracks | 19.0 (21.1 / 18.4) | 751 | 81 (12 at the stacks) | 30 | 57 |
| Competitor, as `train48_sim5_ga` | 19.0 (21.2 / 18.3) | 751 | 81 (15 at the stacks) | 29 | 59 |

**The same losses of separation, so not merged.** With the look-ahead, the same 2 losses and 3 go-arounds, and session 9's close landing gap gone; 0.07 minutes per arrival slower, within chance (the 95% range is 0.15), the most on 08R. With the planner alone, 3 fewer losses at the stacks but the same 81 in all. On these sessions the look-ahead's copies, which fly the holds, already catch most of what the check now sees. It stays on its branch, for when the stacks are busier.

### Session 28, and the planner's losses away from the stacks (21 November)

**Seen descent rates.** Session 28's loss of separation (a Dash 8 and an A320neo converging while descending at different rates) suggested the safety check should start each aircraft from the rate it is seen descending at, not the typical rate for its height. On the real tracks of 6 training days (24,485 points in descents), predicting height 60 and 120 seconds ahead, the typical rate was out by 294 and 475 ft on average; starting from the seen rate and easing back towards the typical one over about 2 minutes, by 209 and 388 ft (keeping the seen rate throughout was worse, 240 and 561). With the planner alone on 96 training sessions (seed 2027), the safety check with seen rates made no difference: 151 losses of separation either way, 22.56 minutes per arrival against 22.57, and only 11 sessions came out differently. The check blocks only instructions that would bring a conflict sooner than without them, and these convergences start from clearances that were safe when given. It stays on its own branch.

**The planner's 40 losses away from the stacks** on the same sessions, sorted by how they happened:

| How | Losses |
| --- | --- |
| On the downwind or base at similar heights, converging sideways | 19 |
| Close sideways, losing their height difference (session 28's kind) | 7 |
| Both ways at once | 5 |
| Both on final | 7 |
| One on the localiser, one not | 2 |

The first kind were mostly 5 to 9 NM apart a minute before, and most came only just inside the 3 NM minimum (2.84 to 2.90 NM). In nearly all, both aircraft were cleared to 3,000 ft. A planner rule for them (stepping one of the two down to a different level) was considered but not built: with the look-ahead on top of the planner, the 48 training sessions (753 arrivals) had only one loss of separation away from the stacks, session 28's, and the time gap to the real controllers is the bigger problem.

## Tools and data

Everything needed is free and open source, so the project runs on a laptop with no paid data or licences.

| Piece | Tool | What it gives us |
| --- | --- | --- |
| Simulator | [BlueSky](https://github.com/TUDelft-CNS-ATM/bluesky) 1.1.1 (TU Delft), MIT licence | Aircraft physics and autopilot, navigation data, wind, and a built-in radar display |
| Starter environments | [BlueSky-Gym](https://pypi.org/project/bluesky-gym/) 0.2.0, MIT licence | Ready-made training worlds: MergeEnv (arrivals merging, a head start on stage 1), StaticObstacleEnv (routing around no-go areas, a head start on storms), DescentEnv |
| Training | Stable-Baselines3 and PyTorch | A tested PPO implementation, so we write the world and scoring, not the learning algorithm |
| Model-based learning (later) | A learned prediction model in PyTorch, then an open-source implementation of a method such as DreamerV3 | Prediction of how each aircraft moves after an instruction, to plan with. May need a GPU |
| Conflict detection | Our own look-ahead, from the safety check, with BlueSky's built-in conflict detection as a cross-check | The single "if this aircraft did X" prediction behind STCA, the traffic probe and the other controller tools |
| Radar display | BlueSky's radar first, then our own browser radar scope | BlueSky's display is enough for stages 0–2. The demo gets a custom scope with data blocks, trails, the instruction transcript and storm overlays, plus a mode where a person gives the instructions instead of the AI. OpenScope, the open-source browser simulator Auto-ATC used, is worth checking as a ready-made scope |
| Procedures | Gatwick's published procedures from the UK AIP (NATS) | Arrivals, the WILLO and TIMBA holds, and approaches to 26L and 08R |
| Airspace data | [VATSIM UK sector file](https://github.com/VATSIM-UK/UK-Sector-File), GPL-3 | Fix coordinates, vectoring-area and minimum-altitude shapes, arrival routes and runways, already in coordinates. Downloaded by script, not committed |
| Controller procedures | VATSIM UK controller guides and forums | How Gatwick traffic is vectored in practice: speed control, when holds are used. Written for the simulation network, so check details against the UK AIP |
| Real traffic | [adsb.lol](https://www.adsb.lol)'s open ADS-B data (ODbL 1.0), with [FlightPathAnalysis](https://github.com/SNaveenMathew/FlightPathAnalysis) for cleaning if needed | Every Gatwick arrival every day since late December 2023, with tracks every few seconds: real arrival streams for the simulator, and the real-controller baseline. Its live feed could drive a live demo |
| Weather | Wind from [NOAA's GFS weather model](https://registry.opendata.aws/noaa-gfs-bdp-pds/) (public domain, free on NOAA's open data store). Simulated storm cells first | Real winds at every height for any hour since 2021, downloaded once and kept locally. Storms start as moving no-go shapes that grow and drift; real storm data is a later option |

## Relationship to atc_app

This project lives in its own repo and contributes fixes back to [atc_app](https://github.com/SNaveenMathew/atc_app), whose author invites collaborators. Building on it directly would mean rewriting its core first, because of one thing found when reading its code:

- **Turns and speed changes have no effect in training.** The training world replays recorded tracks, so a heading or speed instruction changes the number on the aircraft but not where it goes next. Only altitude instructions have any effect.

The simulated world built in stage 0, where aircraft actually respond to instructions, fixes this. Offering it upstream as a pull request is a real contribution and costs little extra work. Open an issue with the author first, so the change fits their plans.

Neither atc_app nor FlightPathAnalysis has a licence file yet, so their code is not copied into this repo until the author adds one or gives permission.

The project also stays separate from CitadelAero for now, as an independent research project. Both BlueSky and BlueSky-Gym are MIT licensed, so nothing stops the work moving closer later if it proves useful.

## Risks

The biggest risk is that one AI can't learn the whole job at once. The two-layer design and stage-by-stage plan exist to contain it.

| Risk | Why it matters | Fallback |
| --- | --- | --- |
| The AI can't learn the full job end to end | Holds, sequencing and vectoring together is research-level hard | Keep the planner and vectoring layers separate. Either can stay rules-based while the other is learned |
| The AI games the score | It may find tricks such as holding everyone to avoid conflicts, or sending aircraft out of the sector | Time costs and landing rewards in the score. Track each measure on its own, compare the traffic flow with the real controllers', and watch replays of every new model, not just its numbers |
| The AI learns one scenario, not the job | It looks good on the traffic it practised and fails on new days | Never the same session twice, held-back test days, and a rolling test set of the most recent weeks |
| The simulator is too perfect | Simulated pilots that never lag or overshoot make the AI look better than it is | Response delays, speed drift and real descent rates, then pilot mistakes and readback errors at realistic rates. Check against real ADS-B arrivals |
| Training is too slow on a laptop | Later stages need far more practice sessions, and model-based methods more computing power | Keep the model small and run many simulations in parallel. Rent a cloud machine once a training run takes longer than a night, or a method needs a GPU |
| It runs out of steam as a side project | Months of evenings with nothing to show | Every stage ends in something watchable. Stopping after any stage still leaves a demo |
| Controllers can't take part in live sessions | Live sessions need their employer's agreement and their own time | Compare against recorded ADS-B traffic instead, or invite volunteer controllers from VATSIM, the online flight-simulation network |

## Team

The work splits into four workstreams that one person each can own, so a team of three or four can work in parallel. Possible fits so far:

| Workstream | What it covers | Possible fit |
| --- | --- | --- |
| Simulated world | Gatwick airspace and procedures, scripted pilots, wind and storms | James, using the UK AIP and VATSIM material |
| AI training | Scoring, the model, training runs | Open |
| Data and baselines | Open ADS-B data for Gatwick, the real-controller baseline, the metrics | Open |
| Radar screen | The scope, the instruction transcript, the controller tools, the AI's plan on screen, and the modes for human controllers, including taking over from the AI | Open |

**People to contact.** [Project Bluebird](https://www.projectbluebird.ai/) (NATS, the Alan Turing Institute and the University of Exeter) builds AI controllers for en-route airspace, with a shadow trial against human controllers. An open approach-control benchmark on real traffic complements that work rather than competing with it, so it is a natural contact once stage 2's vectoring works: to compare methods, and possibly to compare their agents and ours on the same tests.

A controller is the biggest gap. [Questions for a Gatwick controller](questions-for-a-gatwick-controller.md) lists what the simulator, safety check and scoring currently guess at, starting with whether arrivals can ever be vectored outside the RMA. VATSIM UK's Gatwick controllers and mentors are the first people to ask; a real controller later, to check realism before the benchmark is published.

## Publications

Each stage produces a result worth publishing, so the project can put out papers as it goes rather than one at the end. Preprints go on arXiv first, with the code and environment open so others can reproduce the results.

| Paper | Comes from | Lead workstream | Possible venue |
| --- | --- | --- | --- |
| How well do real controllers do? Scoring Gatwick approach control from open ADS-B data: spacing at the threshold, track miles and holding, for every arrival | Data side, from the start | Data and baselines | OpenSky Symposium (proceedings in the Journal of Open Aviation Science) |
| An open Gatwick approach benchmark: real procedures, replayed real arrivals, standard scenarios and scoring, and rules and real-controller baselines | Stages 0–2 | Simulated world | SESAR Innovation Days, or the Journal of Open Aviation Science |
| Learning to vector arrivals onto final at Gatwick: RL against a rules controller and real controllers on identical traffic | Stages 1–3 | AI training | SESAR Innovation Days, or ICRAT (International Conference on Research in Air Transportation) |
| A two-layer AI approach controller handling holds, go-arounds, runway changes and storms | Stages 4–6 | AI training and simulated world | ICRAT, the USA/Europe ATM R&D Seminar, or a journal such as Transportation Research Part C |
| AI and human controllers on the same traffic: a live comparison with VATSIM controllers, and possibly NATS | Live baseline | Whole team | ICRAT or the ATM R&D Seminar |
| Does an approach controller trained at Gatwick work at another airport? | Stage 7 | AI training | Journal paper |

- **Authorship follows the workstreams.** Whoever leads a paper is first author, and everyone who contributed is a co-author.
- **Data and acknowledgements.** adsb.lol's data is under the ODbL, so any dataset we publish from it credits adsb.lol and stays under the same licence. VATSIM UK material and the sector file need acknowledging, and live sessions need each controller's consent.
- **Deadlines change each year,** so check the calls for papers once a result is close.
- **Not papers on their own.** The atc_app fix is a contribution to Naveen's repo and a blog post. Gatwick holding prediction is already well studied at other airports, so holding is measured inside the real-controller scoring paper instead.
- **Rigour decides the AI papers.** Many training runs, test days kept apart from practice days, and the same scoring for every controller. Without these they read as another reinforcement-learning air traffic control paper, and they must be positioned against Han Lu's paper and Auto-ATC.

## Decisions

| Question | Decision |
| --- | --- |
| Airport | London Gatwick only for now: one of the busiest single-runway airports, with daily holding at WILLO and TIMBA and runway changes between 26L and 08R. A second airport is left open for stage 7; Geneva and Jersey are candidates. The AI's inputs stay relative so a move remains possible |
| Repo | A personal GitHub repo, `jameslecuirot/ai-approach-controller`, public from November 2026 |
| Licence | MIT for the code. The real traffic data in `data/real/` stays under adsb.lol's ODbL. The VATSIM UK sector file (GPL-3) is fetched by script, not bundled |
| Synthetic voice | Not now. A possible nice-to-have later |
| Arrival traffic | Real Gatwick arrivals from adsb.lol's open ADS-B data (ODbL), every day since late December 2023. The AI takes over each aircraft the first time it is within 40 NM and at or below FL150, wherever it is: heading for a hold, on a direct or on a heading from the previous controller. OpenSky's full data is only for research institutions, and the EUROCONTROL PRC 2024 dataset covers only a few percent of Gatwick's flights |
| Live page | Built after stage 6, and run ten minutes behind the real traffic (decided by the user on 6 December 2026; the design is under [The live page](#the-live-page-design-built-after-stage-6)). A radar screen with the METAR, the tactical list, the instruction feed and, for a clicked aircraft, the AI's copy and the real aircraft with both tracks and its instructions, from adsb.lol's live feed. Shadow mode already flies the real arrivals in real time; until stage 6 is done the work is the controller, not the page |
| The AI model | A small neural network trained locally with reinforcement learning. No paid APIs. Model-free (PPO) first; model-based learning is the long-term direction, starting with a learned prediction model in stage 2 |
| One controller or many | One AI controller for all the traffic, as approach control works today. A team of agents is a later comparison |
| Role of real data | Realistic traffic and the yardstick, not the main teacher. The AI learns mainly by practice in the simulator; copying real controllers is an optional head start |
| Target | Match, and ideally beat, real controllers on the same traffic |
| Session logs | Written only by the simulated world and the safety check, never the AI, with a checksum saved alongside the scores |
| Controller tools | The same tools for people and the AI (STCA, traffic probe, sector conflict tool, vertical assistance window, vector lines, halos), with the option of running the benchmark without them |
| Decision interval | 10 seconds in stage 1, with "do nothing" always valid; shorter intervals tried once training works |
| Wake turbulence scheme | Each real day uses the scheme in force at Gatwick that day: the UK categories and final-approach minima (CAP 493) before 26 March 2025, and RECAT-EU from then, when NATS moved Gatwick to time-based separation. Made-up scenarios use the UK scheme. Types are categorised from the CAA's UK list, which covers every type in our data. Spacing is checked on final only From 29 December 2026 (the user) the RECAT-EU categories are EASA's (Datasheet TE.GEN.00400-006, issue 2021-12); the provisional list used before spaced 334 of 21,646 arrivals like an A320 because their type was missing, 54 of them wide-bodies, and the look-ahead's copies used the UK minima whatever the day. On the 120 test hours the real controllers landed no pair inside its wake minimum by either list. `APPROACH_WAKE_OFFICIAL=0` flies and scores as before |
| Project framing | Benchmark first: an open Gatwick benchmark with real traffic and real-controller scores, with our AI as its first entrant. Adds real-controller scoring as the first result, a safety check, and an imitation baseline. Decided after reviewing OpenSky's publication list |
| The simulator's world | From 1 December 2026, tests and live hours are flown where the simulated crews come down and slow down as real ones do: descent rates that follow the airspeed, and slowing on the final approach as hard as it takes, both measured from real flights (decided by the user on 1 December 2026, on the evidence in [the plan's sections of that day](#the-realistic-world-is-the-standard-1-december-evening)). Results before then were flown in the old world (descent rates by height alone, a slowing rate drawn for each crew) and stay on record as such; the 120 test sessions are flown again once in the new one |
| The trained network's level holds | From 2 December 2026 the trained network, trying before it speaks, may also stop an aircraft's descent at a level for two minutes when a copy shows it in a loss of separation (decided by the user on the practice results: over the two networks, 4 losses of separation against 10, for 2 more go-arounds and 1 more close gap with today's network, within chance). The second change at a look stays off |
| The trained network kept | From 4 December 2026 the network kept is the first hard-hours pass, `pupil_32_hard_hours.pt` (decided by the user on its results alone on 240 practice sessions, 209 losses of separation against 300, and with trying on twelve hard hours, 1 loss of separation against 16 with every arrival landed). Before that, from 2 December 2026, it was the one taught in the standard world from the planner with the direct routes (decided by the user on the practice results with level holds on: 2 losses of separation each, 3 go-arounds against the first network's 6, 1 gap inside the minimum against 7, 16.73 minutes per arrival against 17.13). The first network and its results stay on record. |
| Airspace the AI may use | Where real controllers bring arrivals in directly, the AI may too, including outside the radar manoeuvring area as the sector file draws it (decided 28 November 2026, after the fifth live hour). Real traffic is the evidence for where that is. A caution kept with it: the benchmark doesn't simulate every other aircraft, so there will be conditions in which real controllers keep arrivals inside the vectoring area that the AI can't see |
| Surprises: the emergency look and the pair | From 7 December 2026 the network kept is flown with trying's look for an emergency and with the fifth taught network (`pupil_54_surprises_no_weather.pt`) answering while a landing rate or a closure is told, not through an emergency or a change of runway (decided by the user on the eight busiest practice hours: an emergency landed 16.0 minutes after declaring against 16.9; with a landing rate, no loss of separation against one and 2 pairs inside the spacing against 8; with the runway closed, 1 aircraft went around at the closed runway against 19 on four hours, with one loss of separation against none there). `fly --model kept` and shadow mode fly it; ordinary hours are flown exactly as before |
| The safeguards | Off (decided by the user on 7 December 2026: on hard hours they traded losses of separation for go-arounds and time, and in a crowded hour they made things worse) |
| Stacks | Stacks built and emptied in order (stage 4): the safety check's `built` rule is standard from 11 December 2026 (the user): no aircraft taken out of its hold while another holds more than 300 ft below it, and none of a stack given a level at or below one ahead of it there (`fly --stack-rule`); over 48 hours 4 losses of separation against 10. The order is still short of the real controllers' (11.6% of real holds out of turn against their 5.9%) |
| The safety check's rules | Standard in `fly`: the `built` stack rule (11 December 2026), the hold area of 5 NM (13 December) and the no-closer rule (15 December), each the user's decision and each with an option to turn it off. The safety check alone, as the teacher and the tools use it, has them off |
| Closures of the runway | From 17 December 2026 (the user), area control stops sending arrivals in while the runway is closed: those due are held back and handed over in turn, one every 90 seconds, from five minutes before it reopens (`fly --closure-hold`). On 32 fresh closed-runway hours, 7 losses of separation against 18 |
| Storm cells at handover | From 17 December 2026 (the user), an arrival whose way ahead at handover runs into a storm cell is handed over already on the heading its crew would take round it, as if it had been deviating before the boundary (`fly --handover-clear`). On 100 fresh storm hours, no aircraft into a cell against 9, and losses of separation level at 8 |
| The safety check's level margin and departure band | From 18 December 2026 (the user), a level is kept back where it would leave two aircraft changing height less than 1,300 ft apart, aircraft at or bound for one stack are kept apart by height, and a climbing departure is taken to be anywhere between where it is and where its climb takes it (`fly --level-margin 300 --dep-band on`). Over 344 hours flown both ways, 19 losses of separation against 24; worse on changes of runway (8 against 3 on 32 change hours), which is the next thing to work on |
| What is known of other traffic, and what is done about it | From 23 December 2026 (the user), our AI, the benchmark and shadow mode fly without foresight: departures and other traffic are known as on radar, and their next minutes are guessed from other days (`fly --foresight`). The traffic guide makes the smallest change of level or heading that keeps an arrival clear of them, and of other arrivals two minutes ahead (`--guide`), trying counts a near miss with them as a loss (`--traffic-margin`), and the simulated departure controller stops a departure 1,000 ft clear of an arrival (`--departure-levels`). On 66 judging hours, 1,327 arrivals: 3 losses of separation with foresight, 13 without it, 3 as it flies now, at 18.81, 18.99 and 18.85 minutes an arrival ([`runs/pupil/round4`](../runs/pupil/round4/README.md)). The last two were flattered for other traffic: until 25 December it was known up to two minutes before it entered the area kept, from its true place of entry ([`runs/pupil/round6`](../runs/pupil/round6/README.md)). Not yet flown on the test hours. The guide allows for the traffic's spread of heights for a minute ahead from 25 December (the user). In the wider world, 90 hours and 1,796 arrivals: no loss between arrivals, 4 with departures, 7 with other traffic, 18.85 minutes an arrival. Three more options for the guide (it steps in over the look-ahead, sticks to its answer, keeps more room) looked perfect on the hours they were made from and level on 54 others, counted by losses of separation. Counted by how close our AI passes to that traffic, two of them help, and they are standard from 27 December 2026 (the user): the guide keeps 1 NM more room from it a minute ahead and further, and steps in over the look-ahead where a loss with it is foreseen within two minutes. With them, trying counts a pair landing too close for more the further inside its spacing it is (`--gap-cost`). On 78 hours, 1,437 arrivals: 52 passes within 4 NM against 126, 6 losses with that traffic against 8 and 1 between arrivals either way, 7 go-arounds against 5, 5 pairs landing too close against 4, 18.06 minutes an arrival against 18.13 ([`runs/pupil/round7`](../runs/pupil/round7/README.md)). On the two recorded live hours, eight flights each way, it also halves the close passes (9 against 18) but has 2 losses of separation against none, 8 go-arounds against 2 and 19.58 minutes against 18.64. Much of that was the wake spacing, wrong on RECAT-EU days (types missing from the list, and the look-ahead spaced by the UK minima): put right, the second live hour has no loss, 1 go-around and 19.25 minutes against 18.70, and the 78 hours 55 passes within 4 NM against 126, 6 losses against 10 and 18.06 minutes against 18.12. Not on `main` yet |
| Which other traffic there is | From 25 December 2026 (the user), airliners within 45 NM of Gatwick and up to 17,000 ft, in the recorded days and in shadow mode; before, only within 10 NM of the RMAs, though arrivals are handed over 40 NM out. All 106 days were fetched from adsb.lol again and cut anew (`approach.data.other_traffic`); Gatwick's departures and private aircraft are as they were. A flight whose reported position jumps about (satellite navigation jammed or spoofed) is left out. Results from before are not on the same terms: the world is harder |
| A change of runway | The change is to have a cutoff: the last aircraft to land on the old runway, decided while the aircraft are still being vectored, not on the final; everything after it goes to the other end (the user, 7 December 2026). Built as `fly --change-cutoff`; standard from 11 December 2026 (the user), with the departures' climb-out check (`fly --departures-clear`): over 16 change hours 5 losses of separation against 8, none with a departure against 1, 4 go-arounds against 16. And every aircraft flies on through the change as it was, its crew, its time and what it had been told carried over (`fly --change-carry`), standard from 12 December 2026 (the user): on 48 fresh training-day hours with a change, 13 losses of separation of every kind against 27 |
| The stacks | Taught as a ladder, as the teacher runs them (the user's choice on 7 December 2026, over laying a ladder over the network or leaving the stacks as they are). The lesson is `fit --stack-weight`; the first fit is `runs/pupil/ladder/fit.sh` |
| The trial world | The 48 practice sessions are flown in it (crews short of distance coming down as their distance asks, `--pressed needed`) before the world is changed (the user, 7 December 2026) |
| The project's posts and commits | Post 4 keeps its date of 5 December; post 3 stays as it is; commits stay in the user's name, with Claude as co-author (the user, 7 December 2026) |

## Open questions

- [ ] **Who joins the team, and with how much time?** This sets the timeline. Candidates and workstreams are listed in Team.
- [ ] **Laptop or cloud?** Start on laptops. A cloud machine becomes worth it once a training run takes longer than a night, a method needs a GPU, or several people are training models.
- [ ] **The learned prediction model and model-based learning:** what the prediction model predicts and how far ahead (stage 2), and which model-based method to compare with PPO afterwards.
- [ ] **A team of agents:** how they would coordinate, for the later comparison with the single controller.
- [ ] **Where does Gatwick take arrivals over?** We assume within 40 NM and at or below FL150, but it depends on what the previous sector has arranged. A question for a Gatwick controller.
- [ ] **STCA settings at Gatwick:** look-ahead and thresholds, before STCA alerts become a score. A question for a Gatwick controller; James is gathering details of how STCA and the vertical assistance window work.
- [ ] **Pilot mistakes:** realistic rates of wrong-way turns, level busts and readback errors, from published studies, and how readbacks are shown to the AI.
- [ ] **A storm day for the test set:** both storm days are training days.
- [ ] **Read the closest papers in full:** Han Lu (2026), ApproachNet (2026), Auto-ATC (2025), the Applied Sciences framework (2025), and NTU's arrival-sequencing work.
- [ ] **OpenScope as the radar screen?** Check its licence, whether it has Gatwick, and how it would connect to BlueSky.
- [ ] **Does Gatwick use 2.5 NM on final?** UK and EASA rules (AMC1 ATS.TR.210(c)(2)) allow 2.5 NM between aircraft established on the same final within 10 NM, where approved, and real Gatwick pairs at 2.5–3 NM appear in the data. The scoring allows it for every controller; confirm with a Gatwick controller.
- [ ] **Wake turbulence at Gatwick:** the exact date it moved from the UK scheme to RECAT-EU with time-based separation (we use 26 March 2025, the day NATS announced it), and whether wake minima matter anywhere but on final. Under the UK scheme the real controllers' spacing falls short ten times as often after that date as before, which supports the switch.
- [ ] **Time-based spacing behind heavy and super aircraft, for stage 3.** Checked against the real data with `scripts/time_based_check.py`, using the reported headwind along the runway. Behind a heavy or super, with no departure in between, the distance used to stay fixed as the headwind grew; since March 2025 it shrinks by about 1 NM for every 10 kt of headwind while the time stays level (86 pairs, so the range is wide: 0.1 to 1.9 NM). Lower medium behind lower medium, most of the traffic, behaves the same in both periods, as expected: its minimum is the 3 NM radar minimum, which is a distance, and its closest pairs sit just above 3 NM in any wind. So stage 1a keeps distances, and stage 3 adds time-based spacing for wake pairs on days from March 2025, its reference conditions set from this data.
- [ ] **The safeguards on the trained network** (6 December): on thirteen live hours they cost nothing and remove both go-arounds; on twenty-four hard hours they have one loss of separation against four, seven go-arounds against four, three aircraft unlanded and 0.44 minutes per arrival more. Off until the user decides; the stack rule is to be tightened first (a level on what is seen, not what is predicted).
- [ ] **Crews short of distance in the standard world** (6 December): real crews come down as fast as their distance asks (measured on the 46 training days); the simulated ones cannot slow down and get down at once, which is why no arrival is brought straight in on 08R. A trial world on a branch has them do so once cleared for the approach or told to expedite. The user's to decide, after the practice sessions and the hard hours are flown in it.
- [x] **Where real aircraft join final:** our downwinds join at 11–14 NM; a guide says 8–12 NM. Checked against the ADS-B data on 5 December: over 106 days the real controllers' aircraft join 10.6 NM out in the middle on 08R and 10.7 NM on 26L, a quarter of them inside 9.6 and 9.7 NM, where the network's join 12.1 and 12.5 NM out (see "Where the real controllers turn in").

## Sources

- [Building an ATC RL agent](https://snaveenmathew.github.io/tech_non_tech_blog/2026/09/12/Building-an-ATC-RL-agent.html), Naveen Mathew, Sep 2026
- [Flight Path Templates](https://snaveenmathew.github.io/tech_non_tech_blog/2026/10/31/Flight-Path-Templates.html), Naveen Mathew, Oct 2026
- [atc_app](https://github.com/SNaveenMathew/atc_app) repo (code read at its latest commit, Sep 11 2026)
- [FlightPathAnalysis](https://github.com/SNaveenMathew/FlightPathAnalysis) repo
- [BlueSky](https://github.com/TUDelft-CNS-ATM/bluesky): package 1.1.1 inspected for function names, licence and its built-in conflict detection
- [Mastering Diverse Domains through World Models](https://arxiv.org/abs/2301.04104) (DreamerV3), Hafner et al., arXiv, 2023
- [UK wake turbulence categories](https://www.caa.co.uk/commercial-industry/airspace/air-traffic-management-and-air-navigational-services/air-navigation-services/uk-wake-turbulence-categories/), UK CAA, and its UK Wake Turbulence Categorisation list (V7, August 2025)
- [RA 3277 Wake Turbulence](https://assets.publishing.service.gov.uk/media/65770b32455822000d6e0d39/RA3277_Issue_3.pdf), Military Aviation Authority, Issue 3: reproduces CAP 493's UK categories and final-approach minima
- [NATS introduces world-first aircraft separation system at Gatwick](https://www.nats.aero/news/nats-introduces-world-first-aircraft-separation-system-at-gatwick-cutting-carbon-emissions-and-boosting-on-time-performance/), NATS, 26 March 2025, and [London Gatwick implementing time-based separation](https://flightglobal.com/air-transport/london-gatwick-implementing-time-based-separation-on-single-mixed-mode-runway/162383.article), FlightGlobal, 28 March 2025 (Eurocontrol's recategorised minima)
- [BlueSky-Gym](https://pypi.org/project/bluesky-gym/): package 0.2.0 inspected for its environments and licence
- [Jiang et al., Direct-to Initial Approach Fix](https://www.sesarju.eu/sites/default/files/documents/sid/2024/papers/SIDs_2024_paper_072%20final.pdf), SESAR Innovation Days 2024
- [Project Bluebird](https://www.nats.aero/about-us/research/n/project-bluebird/), NATS
- [A Future Capabilities Agent for Tactical Air Traffic Control](https://arxiv.org/abs/2601.04285), arXiv, Jan 2026
- [Online Action-Stacking Improves Reinforcement Learning Performance for Air Traffic Control](https://arxiv.org/abs/2601.04287), arXiv, Jan 2026
- [Priority-driven reinforcement learning under dynamic weather hazards](https://research.polyu.edu.hk/en/publications/priority-driven-reinforcement-learning-for-multi-aircraft-traject/), Hong Kong PolyU, 2026
- [Data-Driven Prediction of Aircraft Holding Times Using OpenSky Data](https://journals.open.tudelft.nl/joas/article/view/7890), J. Open Aviation Science, 2025
- [The Hybrid AI-Human Air Traffic Management](https://www.eurocontrol.int/sites/default/files/2021-03/fly-ai-webinar-2-ntu.pdf), Sameer Alam, EUROCONTROL FLY AI webinar, 2021
- [adsb.lol open historical data](https://www.adsb.lol/docs/open-data/historical/) (ODbL 1.0)
- [OpenSky Network: publications using OpenSky data](https://opensky-network.org/about/publications) and [scientific datasets](https://opensky-network.org/data/scientific)
- [Auto-ATC: A Diffusion-Transformer-Based Automatic Air Traffic Control System](https://tdr.lib.ntu.edu.tw/jspui/handle/123456789/98584), master's thesis, National Taiwan University, 2025
- [NOAA Global Forecast System on AWS open data](https://registry.opendata.aws/noaa-gfs-bdp-pds/): 0.25 degree winds, checked against Gatwick's METARs
- [Iowa State University METAR archive](https://mesonet.agron.iastate.edu/request/download.phtml): Gatwick's reported surface wind since mid-2023
