# The closed-runway cascade: flow control and one level per holder (15–16 December 2026)

Everything here is measured against today's standard (`main` at b858f60: the `built` stack rule, the 5 NM hold area
and the no-closer rule) on the same fresh hours and the same draws: `../noise_and_options/flown/deeper_*` is the
standard on its own draws, `deeperr_*` the standard on the first reseed's. Seeds: closed runway 9401 (16 hours),
change of runway 9305 (32 hours), ordinary 9304 (16 hours). The flights are in `flown/`, and `levels_tally.py`
totals them (`SC=. python3 levels_tally.py`). The fly scripts are kept as they were run.

## What sets off the cascade

The worst closed-runway hour (9401, hour 1) flown with flow control and every position kept (`trace_flowjam.sh`;
the scores are in `traces/`):

- **Reseeded draws: 3 losses of separation, all in the TIMBA stack.** An aircraft holding at FL120 was climbed to
  FL130, where another held. Later that one was climbed to FL140, where a third held. The safety check let each climb
  through because the aircraft was already in a predicted loss and the climb didn't bring it sooner. Two pairs then
  held at one level for up to 50 minutes. Neither could come down, because the `built` rule doesn't let an aircraft
  go below one ahead of it in the stack.
- **Standard's draws: 6 losses.** Two were in the TIMBA stack (a descent onto a holder's level, and two holders
  300 ft apart). Two were two aircraft released from the stacks descending together. Two were one aircraft descending
  past the WILLO stack, near a holder at the far end of its racetrack, outside the 5 NM hold area.

## What was tried

| Arm | What it does | Closed, own draws (16 h) | Closed, reseeded (16 h) | Change (32 h) | Ordinary (16 h) |
| --- | --- | --- | --- | --- | --- |
| The standard | | 3 | 15 | 6 | 0 |
| `flowlev` | Flow control (cap 8) and one level per aircraft in a stack (`APPROACH_STACK_LEVELS=free`) | 2 | 10 | 2 in 6 h (standard 0) | 2 in 9 h (standard 0) |
| `flowc` | Flow control alone | 11 in 9 h (standard 2) | | | |
| `lev` | One level per aircraft alone | 10 in 2 h (standard 1) | | | |
| `flowlev2` | As `flowlev`, with recent handovers counted towards the cap (`APPROACH_FLOW_RECENT=count`) | 9 in 2 h (standard 1) | 1 in 1 h (standard 9) | 1 in 8 h (standard 0) | 2 (standard 0) |
| `holders` | One level per holder only (`APPROACH_STACK_LEVELS=holders`) | 6 | 9 | 7 | 0 |

Losses of separation of every kind. Arms stopped early are shown with their hours.

- **Flow control alone made things worse.** Holding arrivals back while a stack is full didn't stop the cascade, and
  cost time.
- **One level per aircraft alone made things worse.** With the runway shut the stacks overflow, there's no free level
  to give, and it blocked far more instructions than the standard.
- **The two together helped on the closed hours** (12 losses against 18 over both draws, 9 pairs inside the spacing
  against 21, half a minute to two minutes slower per arrival). But they lost separation on ordinary and change hours
  where the standard didn't. As built, flow control held back the next arrival for a stack for a minute after every
  handover, however empty the stack was, so it acted in quiet hours too.
- **Counting recent handovers instead** stopped flow control acting in quiet hours, but the one-level rule still lost
  separation there. It blocked 3 to 10 times as many instructions as the standard, refusing arrivals' directs and
  holds as well as level changes. The one-minute gate had also been working as a rate limit in the closures, and
  without it the cascade hour went from none to 8 losses. Stopped.
- **One level per holder only** refuses just the move the trace found: an aircraft already holding at a fix moved
  onto a level another holder there has, or hasn't yet left. It does no harm on ordinary hours (identical to the
  standard on all 16) or change hours (7 against 6, the same go-arounds and time). On the closed hours it had 15
  against 18 over both draws. That's within what chance gives here: the cascade hour alone has been flown nine ways
  with 0 to 13 losses.

## Where this leaves it

Nothing here is a clear gain, so everything stays off. The options are on `wip/stack-order`, with tests:
`APPROACH_FLOW_CAP` and `APPROACH_FLOW_RECENT=count` (flow control, a change to the simulated world, so the user's
decision) and `APPROACH_STACK_LEVELS=holders`.

The closed-runway hours are too noisy to tell small gains from chance on 16 hours. A long closure fills both stacks
whatever the rules do. A fix big enough to see probably has to stop the overflow itself, by holding arrivals further
back or diverting them as real area control would. That's a change to the world, and the user's decision.
