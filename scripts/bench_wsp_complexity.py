"""Local time and peak Python memory complexity microbenchmark for wsp_toolkit.

Benchmarks all five audit-safe primitive families across synthetic Transformer
dimensions d in {256, 512, 1024, 2048} (SwiGLU width m = 3*d, n_heads = 8,
N = 16 residual probes) and ReLU MLP widths w in {64, 128, 256, 512} (3-layer
MLP with input dim 16 and output dim 4).

Reports median wall-clock time (ms) across 3 runs and peak traced Python memory
(tracemalloc, MB), writing results to results/wsp_complexity_bench.json.
"""
from __future__ import annotations

import gc
import json
import platform
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path
from typing import Any, Callable

import numpy as np
from scipy.optimize import linprog as _preload_linprog  # noqa: F401

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from wsp_toolkit import (  # noqa: E402
    analytical_scale_migrate,
    block_2_4_obs_prune,
    contrast_residual_profile,
    crown_dead_neurons,
    gram_spectral_profile,
    inspect_delta_patch,
    residual_rank1_edit,
    rope_positional_kernel,
)

OUT_PATH = REPO_ROOT / "results" / "wsp_complexity_bench.json"

D_SIZES = [256, 512, 1024, 2048]
W_SIZES = [64, 128, 256, 512]
N_REPEATS = 3
N_HEADS = 8
N_PROBES = 16


def measure_fn(fn: Callable[[], Any], repeats: int = N_REPEATS) -> dict[str, Any]:
    """Measure median wall-clock time (ms) and peak traced Python memory (MB)."""
    times_ms: list[float] = []
    peaks_mb: list[float] = []
    last_summary: Any = None

    # One tiny warmup is avoided for large LP runs to keep total runtime short;
    # instead record all `repeats` runs cleanly and report median.
    for _ in range(repeats):
        gc.collect()
        tracemalloc.start()
        t0 = time.perf_counter()
        last_summary = fn()
        dt_ms = (time.perf_counter() - t0) * 1000.0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        times_ms.append(dt_ms)
        peaks_mb.append(peak_bytes / (1024.0 * 1024.0))
        gc.collect()

    return {
        "median_ms": round(statistics.median(times_ms), 3),
        "min_ms": round(min(times_ms), 3),
        "max_ms": round(max(times_ms), 3),
        "all_ms": [round(x, 3) for x in times_ms],
        "peak_mem_mb": round(statistics.median(peaks_mb), 3),
        "max_peak_mem_mb": round(max(peaks_mb), 3),
        "meta": last_summary if isinstance(last_summary, dict) else {},
    }


def bench_transformer_families() -> dict[str, dict[str, Any]]:
    """Benchmark Families 1, 2, 3, 4 (scale migrate + OBS), and 5 across d."""
    results: dict[str, dict[str, Any]] = {
        "contrast_residual_profile": {},
        "rope_positional_kernel": {},
        "gram_spectral_profile": {},
        "residual_rank1_edit": {},
        "analytical_scale_migrate": {},
        "block_2_4_obs_prune": {},
        "inspect_delta_patch": {},
    }

    with tempfile.TemporaryDirectory(prefix="wsp_bench_") as tmpdir:
        tmp = Path(tmpdir)
        for d in D_SIZES:
            m = 3 * d
            dh = d // N_HEADS
            rng = np.random.default_rng(1000 + d)

            # Synthetic float32 checkpoint tensors (matches real safetensors/npz loads)
            h_pos = rng.standard_normal((N_PROBES, d)).astype(np.float32) + 0.25
            h_neg = rng.standard_normal((N_PROBES, d)).astype(np.float32)
            h_bg = rng.standard_normal((N_PROBES, d)).astype(np.float32)
            w_gate = (rng.standard_normal((m, d)) * (1.0 / np.sqrt(d))).astype(np.float32)
            w_up = (rng.standard_normal((m, d)) * (1.0 / np.sqrt(d))).astype(np.float32)
            w_down = (rng.standard_normal((d, m)) * (1.0 / np.sqrt(m))).astype(np.float32)
            norm_w = np.ones((d,), dtype=np.float32)

            w_q = (rng.standard_normal((N_HEADS, dh, d)) * (1.0 / np.sqrt(d))).astype(np.float32)
            w_k = (rng.standard_normal((N_HEADS, dh, d)) * (1.0 / np.sqrt(d))).astype(np.float32)
            w_sq = w_q.reshape(d, d)

            # Positive-definite synthetic Hessian for OBS (diagonal-dominant block-4 or full d x d)
            a_cov = (rng.standard_normal((d, min(64, d))) * (1.0 / np.sqrt(d))).astype(np.float32)
            h_cov = (a_cov @ a_cov.T + 0.1 * np.eye(d, dtype=np.float32)).astype(np.float32)
            act_proxy = (np.abs(rng.standard_normal(d)) + 0.5).astype(np.float32)
            act_proxy[: max(4, d // 64)] *= 8.0

            # Pre-create synthetic rank-1 delta .npz for Family 5
            u_syn = rng.standard_normal((m,)).astype(np.float32) * 1e-2
            v_syn = rng.standard_normal((d,)).astype(np.float32) * 1e-2
            delta_npz = tmp / f"delta_d{d}.npz"
            np.savez(delta_npz, **{"layers.0.mlp.up_proj.weight": np.outer(u_syn, v_syn).astype(np.float32)})

            d_key = str(d)

            # Family 1: Saliency & Contrast
            results["contrast_residual_profile"][d_key] = measure_fn(
                lambda: {
                    "sep": round(
                        float(
                            contrast_residual_profile(
                                h_pos, h_neg, h_bg=h_bg,
                                w_gate=w_gate, w_up=w_up, w_down=w_down,
                                post_attn_norm=norm_w,
                            )["residual_separation"]
                        ),
                        4,
                    )
                }
            )

            # Family 2a: RoPE positional kernel
            results["rope_positional_kernel"][d_key] = measure_fn(
                lambda: {
                    "n_heads": int(
                        len(rope_positional_kernel(w_q, w_k, max_delta=16)["peak_lag"])
                    )
                }
            )

            # Family 2b: Gram spectral profile on (d, d)
            results["gram_spectral_profile"][d_key] = measure_fn(
                lambda: {
                    "pr": round(float(gram_spectral_profile(w_sq, mode="input")["participation_ratio"]), 2)
                }
            )

            # Family 3: Surgical Patching (residual_rank1_edit)
            results["residual_rank1_edit"][d_key] = measure_fn(
                lambda: {
                    "frob": round(
                        float(
                            residual_rank1_edit(
                                h_pos, h_neg, h_bg=h_bg,
                                w_gate=w_gate, w_up=w_up, w_down=w_down,
                                post_attn_norm=norm_w,
                            )["diagnostics"]["delta_frobenius_norm"]
                        ),
                        4,
                    )
                }
            )

            # Family 4b: SmoothQuant analytical scale migration on (norm, [W_gate, W_up])
            results["analytical_scale_migrate"][d_key] = measure_fn(
                lambda: {
                    "max_scale": round(
                        float(
                            np.max(
                                analytical_scale_migrate(
                                    norm_w, [w_gate, w_up], act_proxy,
                                    alpha=0.8, producer_is_norm=True,
                                    only_shrink_outliers=True, outlier_threshold=1.4,
                                )["scales"]
                            )
                        ),
                        4,
                    )
                }
            )

            # Family 4c: Block-4 OBS 2:4 pruning on (d, d) projection
            results["block_2_4_obs_prune"][d_key] = measure_fn(
                lambda: {
                    "quad_loss": round(
                        float(block_2_4_obs_prune(w_sq, h_cov)["quad_loss"]),
                        4,
                    )
                }
            )

            # Family 5: I/O & Preflight (inspect_delta_patch on (m, d) rank-1 .npz)
            results["inspect_delta_patch"][d_key] = measure_fn(
                lambda: {
                    "max_rank": int(inspect_delta_patch(delta_npz)["max_rank"])
                }
            )

            # Free per-d arrays before next size
            del h_pos, h_neg, h_bg, w_gate, w_up, w_down, norm_w, w_q, w_k, w_sq, a_cov, h_cov, act_proxy
            gc.collect()

    return results


def bench_crown_family() -> dict[str, dict[str, Any]]:
    """Benchmark Family 4a: crown_dead_neurons (use_lp=False and use_lp=True) across MLP width w."""
    results: dict[str, dict[str, Any]] = {
        "crown_dead_neurons_no_lp": {},
        "crown_dead_neurons_lp": {},
    }
    d_in = 16
    d_out = 4
    in_lo = np.full(d_in, -1.0, dtype=np.float64)
    in_hi = np.full(d_in, 1.0, dtype=np.float64)

    for w in W_SIZES:
        rng = np.random.default_rng(2000 + w)
        # 3-layer ReLU MLP (2 hidden layers of width w + linear head):
        # L1-normalized fan-in keeps pre-activation scale O(1) across widths w,
        # yielding a consistent fraction of dead, crossing, and LP-tightenable units.
        w0 = (rng.standard_normal((w, d_in)) * (0.45 / np.sqrt(d_in))).astype(np.float64)
        b0 = (rng.standard_normal(w) * 0.4 - 0.3).astype(np.float64)
        w1 = (rng.standard_normal((w, w)) * (2.0 / w)).astype(np.float64)
        b1 = (rng.standard_normal(w) * 0.35 - 0.45).astype(np.float64)
        w2 = (rng.standard_normal((d_out, w)) * (1.0 / np.sqrt(w))).astype(np.float64)
        b2 = np.zeros(d_out, dtype=np.float64)
        layers = [(w0, b0), (w1, b1), (w2, b2)]

        w_key = str(w)
        lp_margin = 0.35
        r_probe = crown_dead_neurons(layers, in_lo, in_hi, use_lp=False)
        z1_hi = r_probe["pre_bounds"][1][1]
        n_lp_cand = int(np.sum((z1_hi > -1e-9) & (z1_hi <= lp_margin)))

        results["crown_dead_neurons_no_lp"][w_key] = measure_fn(
            lambda: {
                "total_dead": int(
                    crown_dead_neurons(layers, in_lo, in_hi, use_lp=False)["total_dead"]
                )
            }
        )
        results["crown_dead_neurons_lp"][w_key] = measure_fn(
            lambda: {
                "total_dead": int(
                    crown_dead_neurons(layers, in_lo, in_hi, use_lp=True, lp_margin=lp_margin)["total_dead"]
                ),
                "n_lp_candidates": n_lp_cand,
            }
        )
        del layers, w0, b0, w1, b1, w2, b2, r_probe, z1_hi
        gc.collect()

    return results


def main() -> None:
    t_start = time.perf_counter()
    # Tiny BLAS warmup so first measured size excludes one-time library init
    _a = np.ones((64, 64), dtype=np.float64)
    _ = np.linalg.eigvalsh(_a @ _a.T)
    tf_res = bench_transformer_families()
    crown_res = bench_crown_family()
    total_s = time.perf_counter() - t_start

    payload = {
        "meta": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
            "machine": platform.machine(),
            "repeats": N_REPEATS,
            "d_sizes": D_SIZES,
            "swiglu_m_ratio": 3,
            "n_heads": N_HEADS,
            "n_probes": N_PROBES,
            "relu_w_sizes": W_SIZES,
            "relu_layers": 3,
            "relu_d_in": 16,
            "crown_lp_margin": 0.35,
            "total_bench_wall_s": round(total_s, 3),
        },
        "transformer_families": tf_res,
        "crown_family": crown_res,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n")

    print(f"=== wsp_toolkit Complexity Microbenchmark (total wall={total_s:.2f}s) ===")
    print("\n--- Transformer Primitives (median ms | peak tracemalloc MB) ---")
    hdr = f"{'Primitive':28s} " + " ".join(f"{'d=' + str(d):>16s}" for d in D_SIZES)
    print(hdr)
    for name, by_d in tf_res.items():
        cells = []
        for d in D_SIZES:
            r = by_d[str(d)]
            cells.append(f"{r['median_ms']:7.1f}ms/{r['peak_mem_mb']:5.1f}M")
        print(f"{name:28s} " + " ".join(f"{c:>16s}" for c in cells))

    print("\n--- ReLU IBP/CROWN Primitives (median ms | peak tracemalloc MB) ---")
    hdr2 = f"{'Primitive':28s} " + " ".join(f"{'w=' + str(w):>16s}" for w in W_SIZES)
    print(hdr2)
    for name, by_w in crown_res.items():
        cells = []
        for w in W_SIZES:
            r = by_w[str(w)]
            cells.append(f"{r['median_ms']:7.1f}ms/{r['peak_mem_mb']:5.1f}M")
        print(f"{name:28s} " + " ".join(f"{c:>16s}" for c in cells))

    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    main()
