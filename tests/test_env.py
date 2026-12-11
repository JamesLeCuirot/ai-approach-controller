"""Stage 1a's training world: it runs, and what the AI sees and does is well formed."""

import importlib.util
import math

import numpy as np
import pytest

from tests.test_weather import needs_bluesky, needs_sector_file

needs_gym = pytest.mark.skipif(importlib.util.find_spec("gymnasium") is None, reason="gymnasium not installed")


@needs_gym
@needs_sector_file
@needs_bluesky
def test_speed_env_runs_a_real_window():
    from approach.ai.env import N_FEATURES, N_MAX, SpeedEnv

    env = SpeedEnv(window_s=900, seed=3, hours=[("2024-12-07", 14)])
    obs, info = env.reset(options={"hour": ("2024-12-07", 14), "offset_s": 0})
    assert obs.shape == (N_MAX, N_FEATURES) and np.isfinite(obs).all()
    assert env.slots, "an aircraft should be in the sequence once the first decision comes"
    total, steps, done = 0.0, 0, False
    while not done and steps < 400:
        obs, r, done, _, info = env.step(env.action_space.sample())
        assert np.isfinite(obs).all() and np.isfinite(r)
        total += r
        steps += 1
    assert done, "the window should be finished within 400 decisions"
    assert info["counts"]["landed"] >= 1 and "scores" in info
    # Only aircraft in the sequence are listed, in landing order, and the rest of the slots are empty.
    assert (obs[len(env.slots):] == 0).all()


@needs_gym
def test_speeds_stay_in_the_band():
    from approach.controllers import speed

    assert speed.SPEEDS_KT[0] == 160 and speed.SPEEDS_KT[-1] == 250
    assert speed.in_band(250, (160, 180)) == 180  # entering base faster than its band
    assert speed.in_band(160, (180, 250)) == 180
    assert speed.in_band(214, (180, 250)) == 210  # on a 10 kt value
    assert speed.SPEEDS_KT[speed.nearest_choice(222)] == 220
    assert speed.band("cleared", 6.0) is None  # inside 7 NM the pilot flies the approach speeds


needs_sb3 = pytest.mark.skipif(importlib.util.find_spec("stable_baselines3") is None, reason="stable-baselines3 not installed")


@needs_gym
@needs_sb3
def test_only_controlled_aircraft_count_and_the_anchor_holds(tmp_path):
    """SpeedPolicy ignores choices for places the AI doesn't control; AnchoredPPO starts at zero divergence and
    its saved AIs load like any other."""
    import torch
    from gymnasium import spaces

    from approach.ai.env import FEATURES, N_FEATURES, N_MAX, load_policy
    from approach.ai.policy import POLICY_KWARGS
    from approach.ai.ppo import AnchoredPPO, SpeedPolicy, controlled, divergence
    from approach.controllers import speed

    import gymnasium as gym
    from stable_baselines3.common.vec_env import DummyVecEnv

    class Env(gym.Env):  # just enough of an environment to build the model
        observation_space = spaces.Box(-10, 10, (N_MAX, N_FEATURES), np.float32)
        action_space = spaces.MultiDiscrete([len(speed.SPEEDS_KT)] * N_MAX)

        def reset(self, seed=None, options=None):
            return np.zeros((N_MAX, N_FEATURES), np.float32), {}

        def step(self, action):
            return np.zeros((N_MAX, N_FEATURES), np.float32), 0.0, True, False, {}

    model = AnchoredPPO(SpeedPolicy, DummyVecEnv([Env]), policy_kwargs=POLICY_KWARGS, n_steps=64, batch_size=32,
                        device="cpu")
    model.set_anchor(model.policy)
    obs = torch.zeros((1, N_MAX, N_FEATURES))
    obs[0, :3, FEATURES.index("present")] = 1.0
    obs[0, :2, FEATURES.index("controllable")] = 1.0  # places 0 and 1 controlled, place 2 holding
    a = torch.zeros((1, N_MAX), dtype=torch.long)
    b = a.clone()
    b[0, 2:] = 5  # different choices only where they do nothing
    _, lp_a, ent = model.policy.evaluate_actions(obs, a)
    _, lp_b, _ = model.policy.evaluate_actions(obs, b)
    assert torch.allclose(lp_a, lp_b)
    assert float(ent.detach()) <= 2 * np.log(len(speed.SPEEDS_KT)) + 1e-5  # two places' worth of uncertainty at most
    d = model.policy.get_distribution(obs)
    assert float(divergence(d, model.anchor.get_distribution(obs), controlled(obs)).detach()) == pytest.approx(0.0, abs=1e-6)
    model.learn(64)
    model.save(tmp_path / "m.zip")
    act = load_policy(str(tmp_path / "m.zip"))(obs[0].numpy())
    assert act.shape == (N_MAX,)


@needs_gym
@needs_bluesky
@needs_sector_file
def test_stage_1b_turns_aircraft_onto_base_when_told():
    """Stage 1b: the AI's 'turn now' turns an aircraft on the downwind onto base; without it, it flies on."""
    from approach.ai.env import FEATURES_1B, N_MAX, SpeedEnv

    env = SpeedEnv(window_s=1800, seed=3, hours=[("2026-05-30", 12)], base_turns=True)
    obs, _ = env.reset(options={"hour": ("2026-05-30", 12), "offset_s": 0, "pilot_seed": 1})
    assert obs.shape == (N_MAX, len(FEATURES_1B)) and len(env.action_space.nvec) == 2 * N_MAX
    ct = FEATURES_1B.index("can_turn")
    for _ in range(400):
        chance = [i for i in range(len(env.slots)) if obs[i, ct] > 0.5]
        if chance:
            break
        obs, _, done, _, _ = env.step(np.full(2 * N_MAX, 0, dtype=np.int64) + np.r_[[6] * N_MAX, [0] * N_MAX])
        assert not done
    assert chance, "no aircraft reached the point where it could turn base"
    cs = env.slots[chance[0]]
    act = np.r_[[6] * N_MAX, [0] * N_MAX].astype(np.int64)
    act[N_MAX + chance[0]] = 1
    env.step(act)
    env.step(np.r_[[6] * N_MAX, [0] * N_MAX].astype(np.int64))
    assert env.controller.plans[cs].stage != "downwind"
    assert env.counts["base_turns"] == 1


@needs_bluesky
def test_a_harder_session_whose_second_hour_landed_on_the_other_runway_flies_the_first_alone():
    """The runway of a session's hour is told from the hour it starts in; a window that runs on past a runway change
    lands on the other one. Such a session (found recording hard hours on 2 December) flies its first hour as it is."""
    from approach.ai.env import SpeedEnv

    env = SpeedEnv(seed=3, hours=[("2026-07-11", 7)])
    env.reset(options={"hour": ("2026-07-11", 7), "offset_s": 2940.0})
    alone = [a.callsign for a in env.session.scenario.arrivals]
    env.reset(options={"hour": ("2026-07-11", 7), "offset_s": 2940.0,
                       "extra": {"hour": ("2025-08-24", 10), "offset_s": 2700.0}})
    assert env.session.scenario.runway == "08R" and [a.callsign for a in env.session.scenario.arrivals] == alone


@needs_gym
def test_a_sessions_landing_rate_is_told_before_it_is_in_force_and_counts_at_a_landing():
    """A spell of a lower landing rate: the controllers work to it from when they are told, and a landing is set
    against it only while it is in force."""
    from types import SimpleNamespace

    from approach.ai.env import TARGET_BUFFER_NM, SpeedEnv

    env = object.__new__(SpeedEnv)
    env.rate = [{"from_s": 900.0, "to_s": 2700.0, "nm": 6.0, "told_s": 300.0}]
    env.session = SimpleNamespace(t=0.0)
    assert env.rate_told() == 0.0 and env.rate_in_force() == 0.0
    env.session.t = 600.0  # told of, not yet in force
    assert env.rate_told() == 6.0 and env.rate_in_force() == 0.0
    env.session.t = 1200.0
    assert env.rate_told() == 6.0 and env.rate_in_force() == 6.0
    env.session.t = 2700.0  # over
    assert env.rate_told() == 0.0 and env.rate_in_force() == 0.0
    env.gaps, env.reward_w = [], {"gap_too_close_per_nm": 1.0, "gap_too_far_per_nm": 0.0}
    views = {"AAA1": SimpleNamespace(cs="AAA1", actype="A320", loc=True, along=0.0),
             "BBB2": SimpleNamespace(cs="BBB2", actype="A320", loc=True, along=4.2)}
    env.session.t = 600.0
    env._gap_at_landing("AAA1", views)
    env.session.t = 1200.0
    env._gap_at_landing("AAA1", views)
    assert env.gaps == [(4.2, 3.0 + TARGET_BUFFER_NM), (4.2, 6.0 + TARGET_BUFFER_NM)]
    del env.rate  # a session that was never given one (shadow mode's)
    assert env.rate_told() == 0.0 and env.rate_in_force() == 0.0


@needs_gym
def test_an_emergency_is_declared_when_due_and_how_it_was_handled_is_kept():
    """A session's emergency: declared by the aircraft picked from those far enough out and not yet on the final
    approach; kept with it are its minutes to landing, the least it could have taken, and how many aircraft that
    were not on the final approach when it declared landed ahead of it."""
    from types import SimpleNamespace

    from approach.ai.env import SpeedEnv

    said = []
    world = SimpleNamespace(declare_emergency=lambda cs: {"kind": "emergency", "cs": cs, "text": f"{cs} squawking 7700"})
    log = SimpleNamespace(add_event=lambda t, kind, cs, text: said.append((t, kind, cs)))
    env = object.__new__(SpeedEnv)
    env.session = SimpleNamespace(t=1190.0, world=world, log=log)
    env.emergency_plan, env.emergencies = [{"at_s": 1200.0, "pick": 0.9}], {}
    ac = lambda cs, along, lateral, loc=False, phase="vectoring": SimpleNamespace(  # noqa: E731
        cs=cs, along=along, lateral=lateral, loc=loc, phase=phase, alt_ft=9000.0)
    views = {v.cs: v for v in (ac("AAA1", 6.0, 0.0, loc=True, phase="established"), ac("BBB2", 4.0, 9.0),
                               ac("CCC3", 20.0, 10.0), ac("DDD4", 8.0, -30.0, phase="holding"), ac("EEE5", 25.0, 5.0))}
    env._emergencies([], views)
    assert not env.emergencies and not said  # not due yet
    env.session.t = 1200.0
    env._emergencies([], views)
    # of CCC3, EEE5 and DDD4 (AAA1 is on the final approach, BBB2 inside 12 NM; least to fly first), the last: DDD4
    assert list(env.emergencies) == ["DDD4"] and said == [(1200.0, "emergency", "DDD4")] and not env.emergency_plan
    em = env.emergencies["DDD4"]
    assert em["holding"] and em["on_final"] == ["AAA1"] and em["nm_out"] == 31.0
    # abeam the final approach, nearer in than a base leg can be flown from: by way of a base leg 11 NM out,
    # 4 NM off the final on its own side (26.2 NM to it, 5 NM along it), and down an 8 NM final
    assert abs(em["least_min"] - ((math.hypot(3.0, 26.0) + 5.0) / 220.0 * 60.0 + 8.0 / 150.0 * 60.0)) < 0.06
    env.session.t = 1300.0
    env._emergencies([{"kind": "landed", "cs": "AAA1"}], views)  # it was on the final approach already: not counted
    env.session.t = 1500.0
    env._emergencies([{"kind": "landed", "cs": "BBB2"}], views)  # this one was not
    env.session.t = 2100.0
    env._emergencies([{"kind": "landed", "cs": "DDD4"}], views)
    env.session.t = 2200.0
    env._emergencies([{"kind": "landed", "cs": "CCC3"}], views)  # after it: not counted
    assert em["landed_s"] == 2100.0 and em["minutes"] == 15.0 and em["overtaken"] == 1
    # BBB2 (4 NM out, 9 beside the line) had less to fly than DDD4 (in a hold 30 NM beside it): no aircraft passed it
    assert em["nearer"] == ["AAA1", "BBB2", "CCC3", "EEE5"] and em["passed_by"] == 0


@needs_gym
def test_a_closed_runways_go_arounds_are_counted_apart():
    from types import SimpleNamespace

    from approach.ai.env import SpeedEnv

    env = object.__new__(SpeedEnv)
    env.counts = {"landed": 0, "go_arounds": 0}
    env.reward_w = {"landing": 0.0, "go_around": 0.0, "per_aircraft_minute": 0.0}
    ticks = iter([[{"kind": "go_around", "cs": "AAA1", "reason": "runway closed"}],
                  [{"kind": "go_around", "cs": "BBB2", "reason": "unstable at 1,000 ft"}]])
    env.session = SimpleNamespace(done=False, t=1.0, views=[], world=SimpleNamespace(pilots={}),
                                  tick=lambda: next(ticks))
    env.rate = []
    env._advance(2)
    assert env.counts["go_arounds"] == 2 and env.counts["closed_go_arounds"] == 1


def test_an_aircraft_that_leaves_a_stack_before_one_that_was_in_it_first_is_counted_out_of_turn():
    """Stage 4's gate asks for stacks emptied in order: the session counts every aircraft that stops holding at a
    fix, and those that do while one that began to hold there before them is still holding; an aircraft in an
    emergency leaves in turn whenever it leaves, and the other stack's order is its own."""
    from types import SimpleNamespace

    from approach.ai.env import SpeedEnv

    env = object.__new__(SpeedEnv)
    env.holders, env.session = {}, SimpleNamespace(t=0)
    env.stacks = {"exits": 0, "out_of_turn": 0, "from_above": 0, "who": []}
    levels = {"A": 7000.0, "B": 8000.0, "C": 9000.0, "D": 8000.0, "E": 9000.0, "T": 7000.0}

    def at(t, **phases):  # callsign -> (phase, fix[, emergency])
        env.session.t = t
        env.stack_order({cs: SimpleNamespace(cs=cs, phase=p[0], fix=p[1], emergency=len(p) > 2 and p[2],
                                             alt_ft=levels[cs]) for cs, p in phases.items()})

    hold = lambda fix, *more: ("holding", fix, *more)  # noqa: E731
    at(10, A=hold("WILLO"), B=("vectoring", "WILLO"), T=hold("TIMBA"))
    at(20, A=hold("WILLO"), B=hold("WILLO"), T=hold("TIMBA"))
    at(30, A=hold("WILLO"), B=hold("WILLO"), C=hold("WILLO"), T=hold("TIMBA"))
    at(40, A=hold("WILLO"), B=("vectoring", None), C=hold("WILLO"), T=hold("TIMBA"))  # B before A: out of turn
    assert env.stacks == {"exits": 1, "out_of_turn": 1, "from_above": 1, "who": [("B", "WILLO", 40)]}  # and from above A
    at(50, A=("vectoring", None), C=hold("WILLO"), T=("vectoring", None))  # A (first in) and T (alone): in turn
    assert (env.stacks["exits"], env.stacks["out_of_turn"]) == (3, 1)
    at(60, C=hold("WILLO"), D=hold("WILLO"), E=hold("WILLO", True))
    at(70, C=hold("WILLO"), D=hold("WILLO"), E=("vectoring", None, True))  # the emergency: priority, in turn
    assert env.stacks["from_above"] == 2  # ... though it left from above D, and that is counted
    at(80, C=hold("WILLO"))  # D has landed or gone: it left before C, out of turn
    assert (env.stacks["exits"], env.stacks["out_of_turn"]) == (5, 2) and env.stacks["who"][-1][0] == "D"
    assert env.stacks["from_above"] == 2  # (D was the lowest left in the stack: not from above)


def test_stack_exits_are_also_counted_as_the_real_holds_are_found():
    """The real controllers' yardstick counts an aircraft as having held only once it has turned 300 degrees or more
    near the fix (scripts/real_stack_order.py): an aircraft told to hold and taken out seconds later is counted in
    exits but not in held_exits; one that has gone round its hold is counted in both, out of turn and from above
    alike."""
    from types import SimpleNamespace

    from approach.ai.env import SpeedEnv

    env = object.__new__(SpeedEnv)
    env.holders, env.session = {}, SimpleNamespace(t=0)
    env.stacks = {"exits": 0, "out_of_turn": 0, "from_above": 0, "who": [],
                  "held_exits": 0, "held_out_of_turn": 0, "held_from_above": 0}
    env.hold_turned, env.hold_hdg = {}, {}
    alt = {"A": 9000.0, "B": 7000.0, "Q": 6000.0}

    def at(t, **ac):  # callsign -> (phase, fix, heading)
        env.session.t = t
        env.stack_order({cs: SimpleNamespace(cs=cs, phase=p, fix=f, hdg=h, alt_ft=alt[cs], emergency=False)
                         for cs, (p, f, h) in ac.items()})

    for t in range(0, 140):  # A holds at WILLO from 0, turning 3 degrees a second: 417 degrees by the end
        a = ("holding", "WILLO", (3.0 * t) % 360.0)
        if t < 20:
            at(t, A=a)
        elif t < 30:  # Q holds for ten seconds, below A, and is taken out: out of turn, not a real hold
            at(t, A=a, Q=("holding", "WILLO", 90.0))
        elif t < 40:
            at(t, A=a, Q=("vectoring", None, 90.0))
        else:  # B begins to hold below A at 40 and goes round its hold
            at(t, A=a, B=("holding", "WILLO", (4.0 * (t - 40)) % 360.0))  # (396 degrees by 139)
    for t in range(140, 150):
        at(t, A=("holding", "WILLO", 0.0), B=("vectoring", None, 0.0))  # B leaves first: out of turn, from below
    assert (env.stacks["exits"], env.stacks["out_of_turn"]) == (2, 2)
    assert (env.stacks["held_exits"], env.stacks["held_out_of_turn"], env.stacks["held_from_above"]) == (1, 1, 0)
    at(150, A=("vectoring", None, 0.0))  # A, alone: in turn, and it had held
    assert (env.stacks["held_exits"], env.stacks["held_out_of_turn"]) == (2, 1)
