"""Every neuron `crown_dead_neurons` certifies must really be dead. Checked by trying every Boolean input."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from wsp_toolkit.hardware_ops import crown_dead_neurons, ibp_dead_neurons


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
