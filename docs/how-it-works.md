# How the AI approach controller works

A plain-English guide to what has been built, how it learnt, what it can do and how it gets better. It is written for readers who know nothing about machine learning, with notes along the way for those who do. Figures are as of 7 December 2026; the [project plan](project-plan.md) is the full record, day by day.

## In one paragraph

The controller is a small neural network that gives the instructions an approach controller gives (headings, levels, speeds, holds and approach clearances) to every arrival into London Gatwick, in a simulator fed with real traffic and real weather. The network learnt by watching a controller written by hand, not by watching people. Every 30 seconds it plays the next five minutes forward in a copy of the simulator and changes anything that leads to trouble, and a fixed safety check refuses anything that breaks a hard rule. The network gives it quick instincts; most of its safety comes from looking ahead.

```mermaid
flowchart LR
    W["Simulated world<br/>(real traffic, winds, crews)"] -- traffic picture --> N["Network<br/>(instinct)"]
    N -- proposed instructions --> T["Trying before it speaks<br/>(copies of the next 5 minutes)"]
    T -- instructions --> S["Safety check<br/>(hard rules)"]
    S -- instructions --> W
```

## 1. The world it learns in

The simulator is built on [BlueSky](https://github.com/TUDelft-CNS-ATM/bluesky), an open-source air-traffic simulator, and fed with real data:

- **Traffic:** every Gatwick arrival seen by [adsb.lol](https://www.adsb.lol)'s volunteer receivers on 106 days (37,086 arrivals), each starting exactly where the real aircraft was when it was handed to the approach controller.
- **Weather:** that hour's real winds at every height, from NOAA's GFS weather model.
- **Crews:** simulated pilots who turn, descend and slow down as real Gatwick arrivals do, measured from the real tracks. A crew's descent rate wanders during the flight the way real crews' rates do (fitted to 5,965 real descents).

A session is one hour of arrivals. The hours are split as in any careful experiment: practice hours to try ideas on, and 120 test hours kept apart and flown only to report.

> **For ML readers:** this is the environment, and it is not learnt. It is a physics simulator calibrated to data, and it is stochastic: each run draws its crews afresh. That matters for the look-ahead below, which samples from it.

## 2. The network

The network has about **440,000 adjustable numbers** (weights), small enough to run on an ordinary processor with no graphics card.

- **What it sees:** every aircraft in the airspace at once, each described by about 60 numbers: where it is, its height, speed and heading, the wind, what it was last told, and any surprise of the day (an emergency, a runway closed, a lower landing rate, storms).
- **What it decides:** for every aircraft, a choice from fixed menus: what the aircraft should be doing (carry on, fly a heading, go direct to a holding point, hold, or join the approach), which heading in 5° steps, which level in thousands of feet, which speed, and whether to expedite its descent.
- **How it reads the picture:** it uses *attention*, which lets it weigh every aircraft against every other. It is looking at the whole traffic picture rather than one aircraft at a time.

> **For ML readers:** a set transformer: pre-norm encoder, 3 layers, width 128, 4 heads, no positional encoding (it doesn't care in what order the aircraft are listed). Seventeen hand-made features (landing order, gaps, stack positions) are computed inside the forward pass. Five classification heads (7 / 73 / 15 / 11 classes, plus a binary expedite), and auxiliary heads used only in training: the teacher's stage for each aircraft, the time to its landing slot, and trouble in the next five minutes. The code is [`approach/ai/pupil.py`](../approach/ai/pupil.py).

## 3. How it was taught

**It learnt by watching.** A controller was first written by hand as rules (the *planner*), and the network learnt to copy it over a few hundred simulated hours. It has never been trained on human controllers' decisions: real controllers are only the yardstick.

The first copy was poor. Flying alone on 48 practice hours (753 arrivals) it had 248 losses of separation. That is the classic weakness of learning by watching: one small mistake takes the pupil somewhere the teacher never went, and it has no idea what to do there. Most of the teaching since has gone into curing that:

| What was done | In plain terms | In ML terms |
| --- | --- | --- |
| Disturbed lessons | The teacher's aircraft are nudged off course, so the pupil sees how to recover | Noise injection (DART) |
| The pupil at the controls | The pupil flies and the teacher's answers are recorded beside its own | DAgger-style data aggregation |
| The teacher takes over | The pupil flies until it is in a mess, then the teacher sorts it out and the pupil learns the rescue | Intervention-based imitation |
| The moments that count | Most of the time the right answer is "carry on", so the moments the teacher changes its mind count ten times | Loss re-weighting against the copycat problem |
| Practice rounds | It flew each hour four times and learnt from its best flight | Filtered behaviour cloning (self-imitation), a simple form of reinforcement learning |
| Harder than real hours | It was taught on hours busier than any real one (two real hours laid over each other) | Curriculum and stress training |

Flying alone, that brought it from 248 losses of separation to 44 on the same 48 hours. The network in use was chosen on 4 December 2026.

**What was tried and didn't help:**
- **Learning from its own look-ahead.** Training it on the improvements its look-ahead found, as AlphaZero does, didn't make it better alone.
- **Reinforcement learning by trial and error (PPO).** Used early, for speed control only. It ended level with a good rule, not above it.
- **A weather lesson.** Teaching it about storms made it worse; crews steer round storm cells themselves.

**For the surprises** (emergencies, closures, landing rates, a change of runway, storms) further networks were taught. The best arrangement so far is a pair: the network in use answers in ordinary traffic, and a specialist answers while a surprise is on.

> **For ML readers:** that is a two-expert mixture with a hand-written gate (is any surprise flag set?), not a learnt router.

## 4. Trying before it speaks

Every 30 seconds the controller copies the simulator and flies the next five minutes forward. If that copy shows trouble, it tries small changes for the aircraft involved (another heading, a level held, a different speed, an aircraft taken off a holding stack), each flown with two different sets of crews. Each copy is scored:

- a loss of separation costs 5 points;
- a go-around, or a landing gap inside the minimum, costs 3;
- every minute an aircraft is still in the air costs 0.1.

A change goes out only if it comes out better than leaving things as they are, across both sets of crews.

This is where most of the safety comes from. The same network that had 44 losses of separation flying alone had **none** on the same 48 hours when it tried before it spoke.

> **For ML readers:** decision-time planning with Monte Carlo rollouts, with the network as the rollout policy and the simulator as the model. It is a one-step search over a small set of alternatives, closer to model predictive control than to full tree search, with uncertainty handled by sampling crews.

## 5. The safety check

A fixed set of rules vets every instruction before it reaches an aircraft. It refuses anything that would bring two aircraft too close within the next two minutes, take one below the minimum safe height or outside Gatwick's radar manoeuvring area, or break a speed rule. It is not learnt and cannot be talked round.

> **For ML readers:** a hard filter on the action space, a "shield" in the language of safe reinforcement learning. The code is [`approach/controllers/safety.py`](../approach/controllers/safety.py).

## What it can do (in simulation)

| | Arrivals | Landed | Losses of separation | Go-arounds | Minutes per arrival |
| --- | --- | --- | --- | --- | --- |
| The network alone, 48 practice hours | 753 | 753 | 44 | 19 | 16.97 |
| Trying before it speaks, same hours | 753 | 753 | 0 | 7 | 16.71 |
| Trying before it speaks, 120 test hours it never learnt from | 1,785 | 1,784 | 1 | 9 | 16.84 |
| The real controllers on the same 120 hours, scored by the same code | 1,785 | – | 4 | 14 | 17.8 |

The comparison with the real controllers needs care. Theirs are real hours with real crews and things the simulation does not have, such as departures to fit in; a loss of separation counted there is the scoring's count, not a finding that a rule was broken. The network's lead in minutes is in the average only: it comes from the slowest real hours, and in an ordinary hour the real controllers are still quicker.

**On live traffic:** the network has flown more than a dozen hours of real Gatwick arrivals picked out of the live ADS-B feed, some as they happened and the rest again from the recording, with no loss of separation. On the eleven recorded live hours flown again it took 16.3 minutes per arrival against the real controllers' 15.3 for the same aircraft. They bring more aircraft straight in; it holds more.

**With surprises**, on eight of the busiest practice hours each:

- **An emergency:** with the look for an emergency on, the aircraft that declares lands about a minute sooner (16.0 minutes from declaring, against 16.9), with no loss of separation.
- **A lower landing rate** (6 NM between every pair for half an hour): kept with no loss of separation in all eight.
- **A runway closed for ten minutes:** 1 loss of separation in eight hours; two aircraft went around at the closed runway.
- **A change of runway:** 3 losses of separation in eight hours, two of them in one hour whose reshuffle after the change had six go-arounds; about 12 minutes with no landing while the traffic is turned round.
- **Storm cells:** no aircraft flew into one; 2 losses of separation in eight hours, neither near the weather.

So none of stages 4 to 6 is passed yet: each asks for no loss of separation at all. The losses that are left are of a few kinds seen before, mostly levels at the holding stacks and an aircraft cleared down onto a slower one below ([the plan has them traced](project-plan.md#the-arrangement-on-the-eight-busiest-hours-and-where-stages-4-to-6-stand-7-december)).

## What it can't do yet

- **The fullest hours aren't clean.** On hours harder than any real one there is about one loss of separation in six hours. In the very fullest real hours with a surprise on top, about one in two.
- **Holding stacks aren't always emptied in order.** Stage 4 of the [roadmap](project-plan.md#roadmap) asks for it. Rules bolted on afterwards have not fixed it; see [Stacks in order](project-plan.md#stacks-in-order-three-rules-tried-in-the-safety-check-and-why-none-of-them-makes-it-so-7-december).
- **It's slow.** One simulated hour with the look-ahead takes 20 to 45 minutes on a four-core machine. Live traffic, at a few aircraft at a time, keeps up.
- **It knows only Gatwick,** and only arrivals.
- **It's research,** nowhere near certified, and it talks to simulated crews only.

## How it gets better

In order of promise:

1. **Teach it to run a stack as a ladder.** Real controllers stack holding aircraft as a ladder of levels and release the lowest first. Taught that way from the start, the network would build its stacks in order instead of having rules refuse its instructions afterwards.
2. **Make the look-ahead's lessons stick.** Train the network on the changes its look-ahead makes, so it needs less searching and runs faster.
   > **For ML readers:** expert iteration. The first attempt failed, probably because the changes are a tiny fraction of the decisions in an hour.
3. **Practise against the score.** Reinforcement learning on top of what it learnt by watching, held close to it so it cannot wander off into nonsense.
   > **For ML readers:** PPO with a penalty for moving away from the imitation policy; the anchored version from stage 1 is in the code.
4. **One network for everything.** One network taught all the surprises together, in place of the pair.
5. **A more faithful world.** Every hour of live traffic flown checks the simulator against reality, and every difference found makes the training more honest.
6. **More testing.** Telling one loss of separation in 120 hours from four needs hundreds of hours, and more computing to fly them.

## Read more

- [Project plan](project-plan.md): the vision, the roadmap and every experiment, day by day.
- [The trained network's records](../runs/pupil/README.md): every network and every flight, with the files.
- [Project diary](../diary/README.md): one entry per milestone, with radar replays and videos.
- [Posts about the project](https://www.lecuirot.je/projects/approach-controller/).
