"""Every neuron `crown_dead_neurons` certifies must really be dead. Checked by trying every Boolean input."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from wsp_toolkit.hardware_ops import build_dead_prune_deltas, crown_dead_neurons, ibp_dead_neurons
from wsp_toolkit.tool_ops import tool_crown_dead_prune


def _wrong(layers, use_lp: bool) -> list[tuple[int, int]]:
    n = layers[0][0].shape[1]
    x = ((np.arange(2**n)[:, None] >> np.arange(n)) & 1).astype(np.float64)
    dead = crown_dead_neurons(layers, np.zeros(n), np.ones(n), use_lp=use_lp)["dead_per_layer"]
    wrong = []
    for k, (w, b) in enumerate(layers[:-1]):
        z = x @ w.T + b
        wrong += [(k, u) for u in dead[k] if z[:, u].max() > 0]
        x = np.maximum(z, 0.0)
    return wrong


def _tiny_scale_net(s: float):
    # second neuron's input is relu(s(2x-1))/s - 0.5, which is +0.5 at x = 1: it fires at every scale s
    return [(np.array([[2 * s]]), np.array([-s])), (np.array([[1 / s]]), np.array([-0.5])), (np.eye(1), np.zeros(1))]


def test_firing_neuron_is_never_certified_at_any_scale() -> None:
    for e in np.arange(-3.0, -16.0, -0.25):
        for use_lp in (False, True):
            assert not _wrong(_tiny_scale_net(10.0**e), use_lp), f"scale 1e{e}, use_lp={use_lp}"


def test_random_nets_with_barely_firing_neurons() -> None:
    rng = np.random.default_rng(0)
    x0 = ((np.arange(256)[:, None] >> np.arange(8)) & 1).astype(np.float64)
    for _ in range(25):
        layers, d, h = [], 8, x0
        for _ in range(3):
            w, b = rng.normal(size=(10, d)), rng.normal(size=10) - 1.5
            b[0] = -(h @ w.T)[:, 0].max() + 10.0 ** rng.uniform(-10, -5)
            layers.append((w, b))
            h, d = np.maximum(h @ w.T + b, 0.0), 10
        layers.append((rng.normal(size=(1, d)), np.zeros(1)))
        for use_lp in (False, True):
            assert not _wrong(layers, use_lp)


def test_still_at_least_as_strong_as_plain_intervals() -> None:
    rng = np.random.default_rng(1)
    more = 0
    for _ in range(25):
        layers, d = [], 8
        for _ in range(3):
            layers.append((rng.normal(size=(10, d)), rng.normal(size=10) - 2.5))
            d = 10
        layers.append((rng.normal(size=(1, d)), np.zeros(1)))
        lo, hi = np.zeros(8), np.ones(8)
        plain = ibp_dead_neurons(layers, lo, hi, tol=-1e-9)["dead_per_layer"]
        tight = crown_dead_neurons(layers, lo, hi, use_lp=True)["dead_per_layer"]
        assert all(set(p) <= set(t) for p, t in zip(plain, tight))
        more += sum(len(t) - len(p) for p, t in zip(plain, tight))
    assert more > 0  # the relaxations must still prove neurons that intervals cannot


def _layer(w, b):
    return np.atleast_2d(np.array(w, dtype=np.float32)), np.atleast_1d(np.array(b, dtype=np.float32))


def _all_methods(layers, n: int):
    lo, hi = np.zeros(n), np.ones(n)
    yield ibp_dead_neurons(layers, lo, hi)["dead_per_layer"]
    yield crown_dead_neurons(layers, lo, hi, use_lp=False)["dead_per_layer"]
    yield crown_dead_neurons(layers, lo, hi, use_lp=True)["dead_per_layer"]


def test_contribution_lost_to_cancellation_is_not_certified() -> None:
    # exact input of the last hidden unit: 2^54 - 2^54 + 1 - 0.25 = 0.75, but float64 can lose the 1
    layers = [_layer([[0], [0], [0]], [2.0**54, 2.0**54, 1]), _layer([1, -1, 1], -0.25), _layer(1, 0)]
    for dead in _all_methods(layers, 1):
        assert dead[1] == []


def test_certified_neurons_stay_silent_in_float32_in_any_summation_order() -> None:
    rng = np.random.default_rng(2)
    x0 = ((np.arange(64)[:, None] >> np.arange(6)) & 1).astype(np.float32)
    certified = 0
    for _ in range(40):
        big = 10.0 ** rng.uniform(0, 7)
        w1 = rng.normal(size=(8, 6)); b1 = rng.normal(size=8)
        w2 = rng.normal(size=(12, 8)); w2[:, 1] = -w2[:, 0] ; w1[1] = w1[0]; b1[1] = b1[0]   # large terms that cancel exactly
        w1[:2] *= big; b1[:2] *= big
        b2 = -np.abs(rng.normal(size=12)) * 10.0 ** rng.uniform(-6, 1, size=12)
        layers = [_layer(w1, b1), _layer(w2, b2), _layer(np.ones((1, 12)), 0)]
        found = list(_all_methods(layers, 6))
        certified += sum(len(d) for dead in found for d in dead)
        for _ in range(4):
            h, order_hits = x0, []
            for w, b in layers[:-1]:
                terms = np.concatenate([h[:, None, :] * w[None], np.broadcast_to(b[None, :, None], (len(h), len(b), 1))], axis=2)
                z = np.zeros(terms.shape[:2], dtype=np.float32)
                for j in rng.permutation(terms.shape[2]):
                    z = z + terms[:, :, j]
                order_hits.append(set(np.nonzero(z.max(axis=0) > 0)[0].tolist())); h = np.maximum(z, 0)
            for dead in found:
                assert not any(set(d) & hit for d, hit in zip(dead, order_hits))
    assert certified > 0


@pytest.mark.parametrize("tol", [0.25, float("nan")])
def test_positive_tolerance_is_refused(tol: float) -> None:
    layers = [_layer(0, 0.25), _layer(1, 0)]
    for f in (ibp_dead_neurons, crown_dead_neurons):
        with pytest.raises(ValueError, match="tol"):
            f(layers, np.zeros(1), np.ones(1), tol=tol)


def test_shared_weights_are_refused() -> None:
    w = np.array([[0, -1], [0, 1]], dtype=np.float32)
    layers = [(w, np.array([-1, 0], dtype=np.float32)), (w, np.zeros(2, dtype=np.float32))]
    with pytest.raises(ValueError, match="share"):
        build_dead_prune_deltas(layers, [[0]], [("w", "a"), ("w", "b")])


def test_layer_without_bias_is_not_skipped(tmp_path: Path) -> None:
    f = tmp_path / "mlp.npz"
    np.savez(f, W1=np.float32([[2]]), W2=np.float32([[1]]), b2=np.float32([-1.5]), W3=np.float32([[1]]), b3=np.float32([0]))
    with pytest.raises(ValueError, match="no bias"):
        tool_crown_dead_prune(str(f), str(tmp_path / "out.npz"))


def test_layer_without_a_number_is_not_skipped(tmp_path: Path) -> None:
    # fc2 fires (2x - 1.5 > 0 at x = 1), but without the middle layer it would look dead.
    f = tmp_path / "mlp.npz"
    one = np.float32([[1]])
    np.savez(f, **{"fc1.weight": one, "fc1.bias": np.float32([0]), "middle.weight": 2 * one, "middle.bias": np.float32([0]),
                   "fc2.weight": one, "fc2.bias": np.float32([-1.5]), "fc3.weight": one, "fc3.bias": np.float32([0])})
    with pytest.raises(ValueError, match="middle.weight"):
        tool_crown_dead_prune(str(f), str(tmp_path / "out.npz"))


@pytest.mark.parametrize("bad", [np.nan, np.inf])
def test_weights_that_are_not_numbers_are_refused(bad) -> None:
    layers = [(np.array([[bad], [1.0]]), np.array([-2.0, 0.0])), (np.ones((1, 2)), np.zeros(1))]
    for fn in (ibp_dead_neurons, crown_dead_neurons):
        with pytest.raises(ValueError, match="layer 1"):
            fn(layers, np.zeros(1), np.ones(1))


def test_bias_stored_as_a_column_is_refused() -> None:
    # NumPy would broadcast it into one bias per pair of neurons and certify a neuron that fires.
    w = np.array([[1.0], [1.0]])
    layers = [(w, np.array([[-2.0], [1.0]])), (np.ones((1, 2)), np.zeros(1))]
    for fn in (ibp_dead_neurons, crown_dead_neurons):
        with pytest.raises(ValueError, match="layer 1"):
            fn(layers, np.zeros(1), np.ones(1))


def test_layers_that_do_not_fit_together_are_refused() -> None:
    layers = [(np.ones((3, 2)), np.zeros(3)), (np.ones((2, 1)), np.zeros(2)), (np.ones((1, 2)), np.zeros(1))]
    with pytest.raises(ValueError, match="layer 2"):
        crown_dead_neurons(layers, np.zeros(2), np.ones(2))
    with pytest.raises(ValueError, match="input_low"):
        crown_dead_neurons([(np.ones((1, 2)), np.zeros(1))] * 1, np.ones(2), np.zeros(2))


@pytest.mark.parametrize("roundoff", [2.0**-53, 0.0, -1.0, float("nan")])
def test_rounding_allowance_below_float32_is_refused(roundoff: float) -> None:
    for fn in (ibp_dead_neurons, crown_dead_neurons):
        with pytest.raises(ValueError, match="roundoff"):
            fn([(np.eye(2), np.zeros(2)), (np.ones((1, 2)), np.zeros(1))], np.zeros(2), np.ones(2), roundoff=roundoff)
