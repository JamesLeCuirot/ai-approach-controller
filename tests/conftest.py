"""Shared test setup."""
import os

import pytest


@pytest.fixture(autouse=True)
def _environment_put_back():
    """Every test leaves the environment as it found it. `pupil.main` sets the options it reads from the
    environment (APPROACH_LEVEL_MARGIN_FT and the rest) for the flights it starts, and a test that runs it would
    otherwise hand them on to the tests after it: the safety check reads its level margin from there when given
    none."""
    saved = dict(os.environ)
    yield
    os.environ.clear()
    os.environ.update(saved)
