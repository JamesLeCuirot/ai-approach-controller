"""The benchmark (approach.benchmark): entrants load, a session is flown with the entrant in charge, totals add up."""

import pytest

from approach import benchmark as B
from approach.controllers.base import Controller
from approach.controllers.rules import RulesController


def test_an_entrant_is_named_or_given_as_module_and_class():
    assert B.load_entrant("rules") is RulesController
    assert B.load_entrant("approach.controllers.base:Controller") is Controller
    with pytest.raises(SystemExit):
        B.load_entrant("approach.controllers.base")


def test_totals_add_up_and_weigh_minutes_by_arrivals_and_waits_by_departures():
    rows = [{"arrivals": "10", "landed": "10", "separation_losses": "1", "losses_with_departures": "0",
             "losses_with_others": "0", "go_arounds": "2", "gaps_inside_minimum": "", "minutes_per_arrival_all": "20",
             "departure_wait_min": "1.0", "departures_gone": "4"},
            {"arrivals": "30", "landed": "29", "separation_losses": "0", "losses_with_departures": "1",
             "losses_with_others": "0", "go_arounds": "0", "gaps_inside_minimum": "", "minutes_per_arrival_all": "16",
             "departure_wait_min": "2.0", "departures_gone": "12"}]
    t = B.totals(rows)
    assert t["sessions"] == 2 and t["arrivals"] == 40 and t["landed"] == 39
    assert t["separation_losses"] == 1 and t["losses_with_departures"] == 1 and t["go_arounds"] == 2
    assert t["gaps_inside_minimum"] is None  # (blank for the real controllers: not counted)
    assert t["minutes_per_arrival"] == 17.0  # (10 x 20 + 30 x 16) / 40
    assert t["departure_wait_min"] == 1.75  # (4 x 1 + 12 x 2) / 16


class Counting(RulesController):
    """The rules controller, counting how often it is asked."""

    asked = 0

    def decide(self, t, views):
        Counting.asked += 1
        return super().decide(t, views)


def test_an_entrant_flies_a_test_hour_in_charge_of_every_arrival_and_is_scored():
    """The first test session, flown with the entrant in charge from every arrival's handover: it is asked every few
    seconds, what it says is given, and the session is scored with the departures flown."""
    session = B.test_sessions()[0]
    Counting.asked = 0
    row = B.fly_session(Counting, session)
    assert Counting.asked > 100  # (every 5 s of the hour and more)
    assert row["session"] == session["id"] and row["arrivals"] > 0 and 0 <= row["landed"] <= row["arrivals"]
    assert row["instructions"] > 0
    for k in ("separation_losses", "losses_with_departures", "losses_with_others", "go_arounds"):
        assert row[k] >= 0
    assert row["departures_due"] != ""  # (Gatwick's departures are flown)


def test_no_two_runs_write_to_one_file(tmp_path):
    """A run takes <out>.lock: refused while the process in a lock is alive, a lock left by a dead one taken over."""
    import os

    path = tmp_path / "mine.csv"
    lock = B.take_lock(path)
    assert lock.read_text() == str(os.getpid())
    with pytest.raises(SystemExit):
        B.take_lock(path)  # (this process is alive)
    lock.write_text("999999999")  # (no such process)
    assert B.take_lock(path).read_text() == str(os.getpid())


def test_the_real_controllers_are_scored_with_their_close_calls(tmp_path, monkeypatch):
    """benchmark.real on the first two test sessions: a row each, from the real tracks, with the close calls."""
    monkeypatch.setattr(B, "test_sessions", lambda: B.__dict__["_all_test_sessions"]()[:2])
    out = tmp_path / "real.csv"
    rows = B.real(out, log=lambda *a: None)
    assert len(rows) == 2 and out.exists()
    for r in rows:
        assert r["landed"] >= 0 and r["close_calls"] >= r["separation_losses"] >= 0 and r["go_arounds"] >= 0
