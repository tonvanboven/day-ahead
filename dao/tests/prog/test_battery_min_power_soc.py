"""SoC check for the minimum-power pulse in the battery control helper.

``_calculate_battery_control_for_interval`` (in ``DaCalc.calc_optimum``) only
pulses a battery at minimum power with a stop time when the SoC lies outside
the reduce-power ranges. The steps are ``SocPowerLimit`` objects; reading them
as dicts (``step["soc"]``) raised ``TypeError`` during the dispatch of every
calculation that reached this branch (minimum power > 0, stop-inverter entity
set, power below the minimum, reduce-power steps configured).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_THIS = Path(__file__).resolve()
_REPO_ROOT = _THIS.parents[3]
_PROG_DIR = _REPO_ROOT / "dao" / "prog"
for _p in (str(_REPO_ROOT), str(_PROG_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

day_ahead = pytest.importorskip("dao.prog.day_ahead")

from dao.prog.config.models.devices.battery import SocPowerLimit  # noqa: E402

check = day_ahead._soc_outside_reduce_power_ranges


def _steps(*socs: int) -> list[SocPowerLimit]:
    return [SocPowerLimit(soc=s, power=1000) for s in socs]


LOW = _steps(5, 10)  # sorted by soc, like calc_optimum builds them
HIGH = _steps(90, 95)


def test_no_steps_is_no_limit():
    assert check(50.0, [], []) is True


@pytest.mark.parametrize(
    "soc, expected",
    [
        (50.0, True),  # between the ranges
        (10.0, False),  # at the highest low step: not above it
        (7.0, False),  # inside the low range
        (90.0, False),  # at the lowest high step: not below it
        (93.0, False),  # inside the high range
    ],
)
def test_soc_against_reduce_power_steps(soc, expected):
    assert check(soc, LOW, HIGH) is expected


def test_uses_highest_low_and_lowest_high_step():
    assert check(11.0, LOW, []) is True  # above 10 (highest low), not only above 5
    assert check(89.0, [], HIGH) is True  # below 90 (lowest high)
    assert check(91.0, [], HIGH) is False


def test_helper_reads_steps_as_objects():
    """Regression: the old inline check indexed the steps with ["soc"]."""
    import inspect

    source = inspect.getsource(day_ahead.DaCalc.calc_optimum)
    assert "_soc_outside_reduce_power_ranges(" in source
    assert (
        '["soc"]'
        not in source.split("def _calculate_battery_control_for_interval")[1].split(
            "return netto_vermogen_bat, new_state, stop_omvormer"
        )[0]
    )
