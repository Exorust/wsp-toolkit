"""`rank1-steer` must refuse inputs it cannot build an edit for, never return an enormous or useless one."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from wsp_toolkit.rank1_steer import residual_rank1_edit


def _block(seed: int = 0, d: int = 16, m: int = 48):
    rng = np.random.default_rng(seed)
    return rng, {"w_gate": rng.normal(size=(m, d)), "w_up": rng.normal(size=(m, d)), "w_down": rng.normal(size=(d, m)) / m}


def _achieved(res, h_pos, h_neg):
    """How much more the edit reads the positive states than the negative ones (built to be exactly 1)."""
    return float(np.mean(h_pos @ res["v"]) - np.mean(h_neg @ res["v"]))


def test_separable_states_give_the_requested_edit() -> None:
    rng, w = _block()
    h_neg = rng.normal(size=(8, 16)); h_pos = rng.normal(size=(8, 16)) + 2.0
    res = residual_rank1_edit(h_pos, h_neg, **w)
    assert np.isfinite(res["delta_w"]).all()
    assert abs(_achieved(res, h_pos, h_neg) - 1.0) < 1e-3


def test_identical_states_are_refused() -> None:
    rng, w = _block()
    h = rng.normal(size=(6, 16))
    with pytest.raises(ValueError, match="separate"):
        residual_rank1_edit(h, h.copy(), target_dir=rng.normal(size=16), **w)


def test_background_that_hides_the_difference_is_refused_or_solved() -> None:
    # The background sits far past the positive states, so no direction found by the solver reads positive above negative.
    rng, w = _block()
    base = rng.normal(size=16); step = rng.normal(size=16)
    h_neg, h_pos, h_bg = base[None], (base + 1e-3 * step)[None], (base + 50.0 * step)[None]
    try:
        res = residual_rank1_edit(h_pos, h_neg, h_bg=h_bg, target_dir=rng.normal(size=16), **w)
    except ValueError:
        return
    assert abs(_achieved(res, h_pos, h_neg) - 1.0) < 1e-2


def test_unreachable_target_direction_is_refused() -> None:
    rng, w = _block()
    w["w_down"][0] = 0.0                       # this MLP cannot write to residual channel 0 ...
    target = np.zeros(16); target[0] = 1.0     # ... and that is the only channel asked for
    h_neg = rng.normal(size=(8, 16)); h_pos = rng.normal(size=(8, 16)) + 2.0
    with pytest.raises(ValueError, match="target_dir"):
        residual_rank1_edit(h_pos, h_neg, target_dir=target, **w)


@pytest.mark.parametrize("scale", [1e-6, 1e-4, 1.0, 1e4])
def test_size_of_the_states_does_not_decide_whether_they_are_refused(scale) -> None:
    rng, w = _block()
    h_neg = rng.normal(size=(8, 16)); h_pos = rng.normal(size=(8, 16)) + 2.0
    res = residual_rank1_edit(scale * h_pos, scale * h_neg, target_dir=rng.normal(size=16), **w)
    assert np.isfinite(res["delta_w"]).all()
    assert abs(_achieved(res, scale * h_pos, scale * h_neg) - 1.0) < 1e-3


def test_small_states_with_a_large_background_still_work() -> None:
    res = residual_rank1_edit([1e-4, 0.0], [0.0, 0.0], h_bg=[[0.0, 10.0], [0.0, -10.0]], w_gate=[[1e4, 0.0]], w_up=[[1.0, 0.0]],
                              w_down=[[1.0], [0.0]], target_dir=[1.0, 0.0])
    assert np.allclose(res["delta_w"], [[1.25, 0.0]], atol=1e-3)


def test_background_far_past_the_positive_states_never_gives_a_huge_edit() -> None:
    rng, w = _block()
    h = rng.normal(size=16)
    with pytest.raises(ValueError, match="separate"):
        residual_rank1_edit(h, h * (1 + 1e-12), target_dir=rng.normal(size=16), **w)
