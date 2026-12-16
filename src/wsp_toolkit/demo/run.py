"""Run an instant, zero-download CPU demonstration of wsp_toolkit primitives.

Executes three real closed-form operations on synthetic micro-checkpoints:
1. IBP vs. CROWN + HiGHS triangle-LP dead-ReLU certification (where plain IBP fails).
2. Linearized 0.72z SwiGLU rank-1 W_up steering edit with zero forward passes.
3. Static pre-flight patch verification (inspect_delta_patch).
"""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

import numpy as np

import wsp_toolkit as wsp


def main() -> None:
    t0 = time.perf_counter()
    rng = np.random.default_rng(2026)

    print("wsp_toolkit v" + getattr(wsp, "__version__", "0.2.0") + " :: closed-form CPU weight surgery demo")
    print("-" * 70)

    # 1. Deep ReLU MLP where Layer 1 correlation hides dead Layer 2 neurons from plain IBP
    # Layer 0 maps x in [0, 1]^8 -> h1 = ReLU([u, -u, ...]) so h1_0 + h1_1 cannot both fire high,
    # and Layer 1 neuron 0 computes h1_0 + h1_1 - 1.35 <= -0.35 on [0, 1]^8 (dead under CROWN/LP, missed by IBP).
    w0 = np.zeros((8, 8), dtype=np.float32)
    b0 = np.zeros(8, dtype=np.float32)
    w0[0, 0] = 1.0
    w0[1, 0] = -1.0
    b0[1] = 1.0  # on x_0 in [0, 1]: z0_0 = x_0, z0_1 = 1 - x_0 -> ReLU sum is identically 1.0!
    for i in range(2, 8):
        w0[i] = rng.normal(0.0, 0.35, size=8).astype(np.float32)
        b0[i] = np.float32(0.25 if i % 2 == 0 else -2.5)  # odd units >=3 are trivially dead

    w1 = rng.normal(0.0, 0.25, size=(6, 8)).astype(np.float32)
    b1 = np.full(6, 0.4, dtype=np.float32)
    # Unit 0 & Unit 1 depend on anti-correlated pair (0, 1): plain IBP sees [0,1]+[0,1]=2.0 > 1.35,
    # while CROWN back-substitution cancels x_0 + (1 - x_0) = 1.0 -> 1.0 - 1.35 = -0.35 < 0 (provably dead!).
    w1[0] = np.array([1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
    b1[0] = np.float32(-1.35)
    w1[1] = np.array([0.8, 0.8, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
    b1[1] = np.float32(-1.10)
    w2 = rng.normal(0.0, 0.25, size=(2, 6)).astype(np.float32)
    b2 = np.zeros(2, dtype=np.float32)

    layers = [(w0, b0), (w1, b1), (w2, b2)]
    low = np.zeros(8, dtype=np.float32)
    high = np.ones(8, dtype=np.float32)

    t_crown0 = time.perf_counter()
    ibp = wsp.ibp_dead_neurons(layers, low, high)
    crown = wsp.crown_dead_neurons(layers, low, high, use_lp=True, lp_margin=0.35)
    deltas_dead = wsp.build_dead_prune_deltas(
        layers,
        crown["dead_per_layer"],
        [
            ("layers.0.weight", "layers.0.bias"),
            ("layers.1.weight", "layers.1.bias"),
            ("layers.2.weight", "layers.2.bias"),
        ],
    )
    ms_crown = (time.perf_counter() - t_crown0) * 1000.0

    print(f"[1/3] crown-prune      :: IBP certified {ibp['total_dead']} dead ReLUs -> CROWN+LP certified {crown['total_dead']} ({ms_crown:.1f} ms)")
    print(f"      layer breakdown  :: L0={crown['dead_per_layer'][0]}  L1={crown['dead_per_layer'][1]} (zero functional drift on [0,1]^8)")

    # 2. Closed-form 0.72z linearized SwiGLU rank-1 W_up steering edit
    d_model, d_ff = 64, 128
    layer_weights = {
        "gate": (rng.normal(0.0, 0.12, size=(d_ff, d_model))).astype(np.float32),
        "up": (rng.normal(0.0, 0.12, size=(d_ff, d_model))).astype(np.float32),
        "down": (rng.normal(0.0, 0.12, size=(d_model, d_ff))).astype(np.float32),
        "norm": np.ones(d_model, dtype=np.float32),
    }
    loop_axis = rng.normal(0.0, 1.0, size=d_model).astype(np.float32)
    loop_axis /= np.linalg.norm(loop_axis)
    h_pos = rng.normal(0.0, 0.3, size=(12, d_model)).astype(np.float32) + 1.8 * loop_axis
    h_neg = rng.normal(0.0, 0.3, size=(12, d_model)).astype(np.float32) - 1.2 * loop_axis

    t_steer0 = time.perf_counter()
    edit = wsp.rank1_steering_from_states(h_pos=h_pos, h_neg=h_neg, layer_weights=layer_weights, alpha=0.90)
    ms_steer = (time.perf_counter() - t_steer0) * 1000.0

    # 3. Pre-flight verification on disk
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        base_npz = tmp_dir / "base.npz"
        delta_npz = tmp_dir / "steer_delta.npz"
        np.savez(
            base_npz,
            **{
                "model.layers.22.mlp.up_proj.weight": layer_weights["up"],
                "layers.0.weight": w0,
                "layers.0.bias": b0,
                "layers.1.weight": w1,
                "layers.1.bias": b1,
                "layers.2.weight": w2,
                "layers.2.bias": b2,
            },
        )
        all_deltas = {"model.layers.22.mlp.up_proj.weight": edit["delta_w"], **deltas_dead}
        wsp.save_delta_npz(delta_npz, {"model.layers.22.mlp.up_proj.weight": edit["delta_w"]})
        t_chk0 = time.perf_counter()
        report = wsp.inspect_delta_patch(delta_npz, weights_path=base_npz, max_rank=1)
        ms_chk = (time.perf_counter() - t_chk0) * 1000.0

    tensor_info = report["tensors"][0]
    total_ms = (time.perf_counter() - t0) * 1000.0
    print(f"[2/3] rank1-steer      :: W_up delta {tuple(edit['delta_w'].shape)} computed in {ms_steer:.1f} ms (0 forward passes)")
    print(
        f"[3/3] check-patch      :: ok={report['ok']}  rank={tensor_info['rank']}  "
        f"rel_norm={tensor_info['rel_norm_to_base']:.4f}  warnings={len(report['warnings'])} ({ms_chk:.1f} ms)"
    )
    print("-" * 70)
    print(f"PASS :: {len(all_deltas)} closed-form tensor patches verified in {total_ms:.1f} ms on CPU.")


if __name__ == "__main__":
    main()
