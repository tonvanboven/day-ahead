"""_bar(): planned EV charging (car not home or not plugged in) is drawn hatched."""

from __future__ import annotations

import datetime as dt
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
matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TIJD = [dt.datetime(2026, 12, 20, 23, 0) + dt.timedelta(minutes=15 * i) for i in range(4)]


def test_plain_bar_is_filled():
    fig, ax = plt.subplots()
    coll = day_ahead._bar(ax, TIJD, [-1, -1, 0, 0], width=0.01, label="EV laden", color="yellow")
    assert coll.get_hatch() is None
    assert coll.get_facecolor()[0][3] == pytest.approx(1.0)
    plt.close(fig)


def test_hatched_bar_has_hatch_and_no_fill():
    fig, ax = plt.subplots()
    coll = day_ahead._bar(
        ax, TIJD, [-1, -1, 0, 0], width=0.01, label="EV laden (gepland)", color="yellow", hatch="////"
    )
    assert coll.get_hatch() == "////"
    face = coll.get_facecolor()
    assert len(face) == 0 or face[0][3] == pytest.approx(0.0)  # geen vulling
    assert tuple(coll.get_edgecolor()[0][:3]) == pytest.approx((1.0, 1.0, 0.0))  # arcering geel
    assert coll.get_label() == "EV laden (gepland)"
    plt.close(fig)
