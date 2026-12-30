"""Offline mathematical ablation of the linearized SwiGLU gate surrogate (a = c * g_pos).

Evaluates on real Qwen/Qwen3.5-0.8B MLP layers (loaded one layer at a time via
safetensors, <100 MB RAM on CPU):
  1. Compares exact nonlinear SiLU(g) gate vs. guard-safe linear surrogate c * g
     (for c in {0.25, 0.50, 0.72, 1.00}) and ReLU-thresholded gate (which trips agent_guard).
  2. Measures:
     - Cosine alignment between the realized true-SiLU output delta Delta_y_true
       and the desired target direction t_unit.
     - Realized-to-requested projection ratio (Delta_y_true . t_unit) / (alpha * ||h_pos||).
     - Exact empirical least-squares slope c* = (g . SiLU(g)) / (g . g).
     - Negative-gate energy fraction and sensitivity of direction/magnitude to c.
  3. Writes results/gate_surrogate_ablation.json for Table/Section 3.2 in the ICML paper.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from safetensors import safe_open

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
import wsp_toolkit as wsp  # noqa: E402


def silu(z: np.ndarray) -> np.ndarray:
    return z / (1.0 + np.exp(-np.clip(z, -40.0, 40.0)))


def find_qwen35_safetensors() -> Path:
    hub = Path.home() / ".cache" / "huggingface" / "hub" / "models--Qwen--Qwen3.5-0.8B" / "snapshots"
    snaps = sorted(hub.glob("*"))
    if not snaps:
        raise FileNotFoundError(f"Qwen3.5-0.8B snapshot not found under {hub}")
    st = sorted(snaps[-1].glob("*.safetensors"))
    if not st:
        raise FileNotFoundError(f"No .safetensors found under {snaps[-1]}")
    return st[0]


def solve_u_with_gate(
    a_vec: np.ndarray,
    wd: np.ndarray,
    d_safe: np.ndarray,
    t_unit: np.ndarray,
    alpha: float,
    eff_target_norm: float,
    out_ridge_frac: float = 0.20,
) -> np.ndarray:
    a_mat = wd * a_vec[None, :]
    gram_out = (a_mat * d_safe[None, :]) @ a_mat.T
    mu_out = out_ridge_frac * (float(np.trace(gram_out)) / max(1, gram_out.shape[0])) + 1e-6
    u_dir = d_safe * (
        a_mat.T @ np.linalg.solve(gram_out + mu_out * np.eye(gram_out.shape[0], dtype=np.float64), t_unit)
    )
    pred_proj = float((a_mat @ u_dir) @ t_unit)
    if pred_proj <= 1e-8:
        u_dir = a_vec * (wd.T @ t_unit)
        pred_proj = float((a_mat @ u_dir) @ t_unit)
    return u_dir * ((alpha * eff_target_norm) / max(pred_proj, 1e-8))


def main() -> None:
    st_path = find_qwen35_safetensors()
    rng = np.random.default_rng(42)

    with safe_open(str(st_path), framework="pt") as f:
        keys = list(f.keys())
        # Detect decoder layers (skipping mtp.layers.0)
        prefix = "model.language_model.layers"
        if f"{prefix}.0.mlp.gate_proj.weight" not in keys:
            prefix = "model.layers"
        layer_ids = sorted({
            int(k.split(".")[len(prefix.split("."))])
            for k in keys
            if k.startswith(f"{prefix}.") and k.endswith(".mlp.gate_proj.weight")
        })
        # Sample 6 representative layers across depth (early, mid, late)
        sample_layers = sorted({layer_ids[0], layer_ids[len(layer_ids)//5], layer_ids[len(layer_ids)//2],
                                layer_ids[3*len(layer_ids)//4], layer_ids[-2], layer_ids[-1]})
        embed_key = next(k for k in keys if k.endswith("embed_tokens.weight"))
        embed = f.get_tensor(embed_key).float().numpy().astype(np.float64)
        # Pick 8 deterministic target directions from real token unembeddings
        tok_ids = [10, 50, 100, 500, 1000, 2000, 5000, 10000]
        target_vecs = embed[tok_ids]
        del embed

        slopes = [0.25, 0.50, 0.72, 1.00]
        records: dict[str, list[dict[str, float]]] = {
            **{f"linear_{c:.2f}": [] for c in slopes},
            "exact_silu_oracle": [],
            "relu_threshold_unsafe": [],
        }
        ls_slopes: list[float] = []
        neg_fracs: list[float] = []
        u_dir_cos_vs_072: dict[str, list[float]] = {f"linear_{c:.2f}": [] for c in slopes}
        u_norm_ratio_vs_072: dict[str, list[float]] = {f"linear_{c:.2f}": [] for c in slopes}

        for lid in sample_layers:
            wg = f.get_tensor(f"{prefix}.{lid}.mlp.gate_proj.weight").float().numpy().astype(np.float64)
            wu = f.get_tensor(f"{prefix}.{lid}.mlp.up_proj.weight").float().numpy().astype(np.float64)
            wd = f.get_tensor(f"{prefix}.{lid}.mlp.down_proj.weight").float().numpy().astype(np.float64)
            wn = f.get_tensor(f"{prefix}.{lid}.post_attention_layernorm.weight").float().numpy().astype(np.float64)
            m, d = wg.shape

            # Realistic residual states scaled to Qwen3.5 RMSNorm regime
            base_dir = rng.normal(0.0, 1.0, (1, d))
            shift = rng.normal(0.0, 1.0, (1, d))
            shift /= np.linalg.norm(shift)
            h_neg = base_dir + rng.normal(0.0, 1.0, (16, d))
            h_bg = base_dir + rng.normal(0.0, 1.0, (16, d))
            h_pos = base_dir + 2.5 * shift + rng.normal(0.0, 0.6, (16, d))

            xp = wsp.rms_norm(h_pos, wn, zero_centered=True)
            xn = wsp.rms_norm(h_neg, wn, zero_centered=True)
            xb = wsp.rms_norm(h_bg, wn, zero_centered=True)

            # True per-sample gate activations on failing states
            g_pos_all = xp @ wg.T  # (16, m)
            g_mean = np.mean(g_pos_all, axis=0)
            silu_mean = np.mean(silu(g_pos_all), axis=0)
            ls_c = float(np.dot(g_mean, silu_mean) / max(np.dot(g_mean, g_mean), 1e-12))
            ls_slopes.append(ls_c)
            neg_fracs.append(float(np.mean(g_mean < 0.0)))

            # Background safety weights (exact rank1_steer formula)
            gb = xb @ wg.T
            ub = xb @ wu.T
            lin_bg = np.sqrt(np.mean((ub * ub) * (gb * gb), axis=0) + 1e-12)
            d_safe = 1.0 / (1.0 + 0.50 * (lin_bg / (float(np.mean(lin_bg)) + 1e-8)))

            eff_target_norm = float(np.mean(np.linalg.norm(h_pos, axis=-1)))
            alpha = 0.90
            req_proj = alpha * eff_target_norm

            # Evaluate across 4 target directions per layer (24 total layer-target pairs)
            for ti in range(4):
                t_vec = target_vecs[(lid + ti) % len(target_vecs)]
                t_unit = t_vec / np.linalg.norm(t_vec)

                # Reference linear_0.72 via actual rank1_steer implementation
                res_072 = wsp.residual_rank1_edit(
                    h_pos=h_pos, h_neg=h_neg, h_bg=h_bg,
                    w_gate=wg, w_up=wu, w_down=wd,
                    target_dir=t_vec, post_attn_norm=wn,
                    zero_centered_norm=True, alpha=alpha,
                    pos_gate_slope=0.72,
                )
                u_072 = res_072["u"].astype(np.float64)
                v_res = res_072["v"].astype(np.float64)
                pos_disc = float(np.mean(xp @ v_res))
                neg_disc = float(np.mean(xn @ v_res))

                def eval_u(u_vec: np.ndarray) -> dict[str, float]:
                    # Exact nonlinear SwiGLU output delta under true SiLU(W_gate x)
                    # Delta_y(x) = (v^T x) * W_down (SiLU(W_gate x) * u)
                    disc_p = xp @ v_res
                    dy_pos = (silu(g_pos_all) * u_vec[None, :]) @ wd.T * disc_p[:, None]
                    dy_mean = np.mean(dy_pos, axis=0)
                    proj_t = float(dy_mean @ t_unit)
                    cos_t = float(proj_t / max(np.linalg.norm(dy_mean), 1e-12))
                    # Background/clean leakage norm ratio
                    disc_n = xn @ v_res
                    g_neg_all = xn @ wg.T
                    dy_neg = (silu(g_neg_all) * u_vec[None, :]) @ wd.T * disc_n[:, None]
                    leak_ratio = float(np.mean(np.linalg.norm(dy_neg, axis=-1)) / max(np.mean(np.linalg.norm(dy_pos, axis=-1)), 1e-12))
                    return {
                        "cos_to_target": cos_t,
                        "proj_ratio": proj_t / req_proj,
                        "leak_ratio": leak_ratio,
                        "u_norm": float(np.linalg.norm(u_vec)),
                    }

                for c in slopes:
                    res_c = wsp.residual_rank1_edit(
                        h_pos=h_pos, h_neg=h_neg, h_bg=h_bg,
                        w_gate=wg, w_up=wu, w_down=wd,
                        target_dir=t_vec, post_attn_norm=wn,
                        zero_centered_norm=True, alpha=alpha,
                        pos_gate_slope=c,
                    )
                    uc = res_c["u"].astype(np.float64)
                    records[f"linear_{c:.2f}"].append(eval_u(uc))
                    cos_u = float(np.dot(uc, u_072) / max(np.linalg.norm(uc) * np.linalg.norm(u_072), 1e-12))
                    u_dir_cos_vs_072[f"linear_{c:.2f}"].append(cos_u)
                    u_norm_ratio_vs_072[f"linear_{c:.2f}"].append(float(np.linalg.norm(uc) / max(np.linalg.norm(u_072), 1e-12)))

                # Exact nonlinear SiLU oracle (forbidden by agent_guard)
                u_oracle = solve_u_with_gate(silu_mean, wd, d_safe, t_unit, alpha, eff_target_norm)
                records["exact_silu_oracle"].append(eval_u(u_oracle))

                # ReLU thresholded gate (triggers agent_guard forward_chain)
                u_relu = solve_u_with_gate(np.maximum(g_mean, 0.0), wd, d_safe, t_unit, alpha, eff_target_norm)
                records["relu_threshold_unsafe"].append(eval_u(u_relu))

    summary: dict[str, object] = {
        "model": "Qwen/Qwen3.5-0.8B",
        "layers_tested": sample_layers,
        "n_pairs": len(records["linear_0.72"]),
        "empirical_ls_slope_mean": float(np.mean(ls_slopes)),
        "empirical_ls_slope_std": float(np.std(ls_slopes)),
        "neg_gate_frac_mean": float(np.mean(neg_fracs)),
        "methods": {},
    }
    print(f"=== Offline Gate Surrogate Ablation on Qwen/Qwen3.5-0.8B ({len(sample_layers)} layers, {summary['n_pairs']} pairs) ===")
    print(f"Empirical least-squares slope (g.SiLU(g))/(g.g) = {summary['empirical_ls_slope_mean']:.4f} +/- {summary['empirical_ls_slope_std']:.4f}")
    print(f"Mean negative gate fraction = {summary['neg_gate_frac_mean']:.4f}")
    print(f"{'Method':24s} | {'Cos(dy,t)':>10s} | {'Proj/Req':>10s} | {'LeakRatio':>10s} | {'u_cos_072':>10s} | {'u_norm/072':>10s}")
    for name, rows in records.items():
        cos_m = float(np.mean([r["cos_to_target"] for r in rows]))
        cos_s = float(np.std([r["cos_to_target"] for r in rows]))
        pr_m = float(np.mean([r["proj_ratio"] for r in rows]))
        pr_s = float(np.std([r["proj_ratio"] for r in rows]))
        lk_m = float(np.mean([r["leak_ratio"] for r in rows]))
        uc_m = float(np.mean(u_dir_cos_vs_072[name])) if name in u_dir_cos_vs_072 else float("nan")
        un_m = float(np.mean(u_norm_ratio_vs_072[name])) if name in u_norm_ratio_vs_072 else float("nan")
        summary["methods"][name] = {
            "cos_to_target_mean": cos_m,
            "cos_to_target_std": cos_s,
            "proj_ratio_mean": pr_m,
            "proj_ratio_std": pr_s,
            "leak_ratio_mean": lk_m,
            "u_cos_vs_072": None if np.isnan(uc_m) else uc_m,
            "u_norm_ratio_vs_072": None if np.isnan(un_m) else un_m,
        }
        print(f"{name:24s} | {cos_m:10.4f} | {pr_m:10.4f} | {lk_m:10.4f} | {uc_m:10.6f} | {un_m:10.4f}")

    out_path = REPO_ROOT / "results" / "gate_surrogate_ablation.json"
    out_path.write_text(json.dumps(summary, indent=2))
    print(f"Saved {out_path}")


if __name__ == "__main__":
    main()
