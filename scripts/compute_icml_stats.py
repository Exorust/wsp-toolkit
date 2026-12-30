"""Compute bootstrap 95% CIs, exact permutation tests, and ICML 2027 summary tables.

Reads results/paper2_master_summary.json and wave timeout JSONs, separates:
  1. Main 20-task 5-arm study (including new replicates and clean gpt-6-astra re-runs)
  2. Held-out validation mini-suite (TR01-DWF-001, TR01-DWF-002, TR02-CTRL-002)
  3. Controlled interface ablations (sdk_turnkey, mcp_matched vs sdk, cli, mcp)

Writes results/icml_stats_summary.json and prints a complete verification report.
"""
from __future__ import annotations

import itertools
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_PATH = REPO_ROOT / "results" / "paper2_master_summary.json"
RUNS_DIR = REPO_ROOT / "results" / "runs"

HELDOUT_TASKS = {"TR01-DWF-001", "TR01-DWF-002", "TR02-CTRL-002"}
CORE_ARMS = ["raw", "hints", "sdk", "cli", "mcp"]
ABLATION_ARMS = ["sdk_turnkey", "mcp_matched"]


def load_all_runs_and_timeouts() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    master = json.loads(MASTER_PATH.read_text())
    runs = master["runs"]
    completed_keys = {
        (r["task"], int(r.get("seed") or 0), r["model"], r["arm"], int(r["sample"]))
        for r in runs
    }

    timeouts: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()
    canon_to = REPO_ROOT / "results" / "recorded_timeouts.json"
    if canon_to.is_file():
        for t in json.loads(canon_to.read_text()):
            key = (t["task"], int(t.get("seed") or 0), t["model"], t["arm"], int(t["sample"]))
            if key not in completed_keys and key not in seen:
                seen.add(key)
                timeouts.append(t)
    for wp in sorted(RUNS_DIR.glob("*.json")):
        if "prebuild" in wp.name:
            continue
        try:
            d = json.loads(wp.read_text())
        except Exception:
            continue
        res = d.get("results", d.get("runs", d)) if isinstance(d, dict) else d
        if not isinstance(res, list):
            continue
        for r in res:
            if not isinstance(r, dict) or r.get("rc") != -1:
                continue
            cfg = r.get("cfg", {})
            key = (
                cfg.get("task_id"),
                int(cfg.get("seed") or 0),
                cfg.get("model"),
                cfg.get("arm"),
                int(cfg.get("sample") or 0),
            )
            if key in completed_keys or key in seen or key[0] is None:
                continue
            seen.add(key)
            timeouts.append({
                "task": cfg.get("task_id"),
                "seed": int(cfg.get("seed") or 0),
                "model": cfg.get("model"),
                "arm": cfg.get("arm"),
                "sample": int(cfg.get("sample") or 0),
                "wave": wp.name,
            })
    return runs, timeouts


def verified_tool_count(r: dict[str, Any]) -> int:
    tel = r.get("telemetry") or {}
    arm = r["arm"]
    if arm in ("sdk", "sdk_turnkey"):
        return int(tel.get("verified_sdk_calls") or 0)
    if arm == "cli":
        return int(tel.get("verified_cli_calls") or 0)
    if arm in ("mcp", "mcp_matched"):
        return int(tel.get("verified_mcp_calls") or 0)
    return 0


def bootstrap_ci_diff(a: list[float], b: list[float], n_boot: int = 10000, seed: int = 0) -> tuple[float, float, float]:
    """Bootstrap 95% CI for mean(a) - mean(b)."""
    rng = np.random.default_rng(seed)
    arr_a = np.asarray(a, dtype=np.float64)
    arr_b = np.asarray(b, dtype=np.float64)
    obs = float(np.mean(arr_a) - np.mean(arr_b))
    if len(arr_a) == 0 or len(arr_b) == 0:
        return obs, float("nan"), float("nan")
    sa = rng.choice(arr_a, size=(n_boot, len(arr_a)), replace=True).mean(axis=1)
    sb = rng.choice(arr_b, size=(n_boot, len(arr_b)), replace=True).mean(axis=1)
    diffs = sa - sb
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return obs, float(lo), float(hi)


def exact_perm_pvalue(a: list[float], b: list[float]) -> float:
    """Exact two-sided (or one-sided >=) permutation p-value for small n_a, n_b."""
    na, nb = len(a), len(b)
    if na == 0 or nb == 0:
        return float("nan")
    pool = list(a) + list(b)
    n = na + nb
    obs = abs(statistics.mean(a) - statistics.mean(b))
    if math.comb(n, na) <= 50000:
        tot = 0
        ge = 0
        for idx in itertools.combinations(range(n), na):
            idx_set = set(idx)
            ga = [pool[i] for i in idx]
            gb = [pool[i] for i in range(n) if i not in idx_set]
            if abs(statistics.mean(ga) - statistics.mean(gb)) >= obs - 1e-12:
                ge += 1
            tot += 1
        return ge / max(tot, 1)
    rng = np.random.default_rng(0)
    arr = np.asarray(pool, dtype=np.float64)
    ge = 0
    n_mc = 20000
    for _ in range(n_mc):
        perm = rng.permutation(arr)
        if abs(float(perm[:na].mean() - perm[na:].mean())) >= obs - 1e-12:
            ge += 1
    return (ge + 1) / (n_mc + 1)


def summarize_group(entries: list[dict[str, Any]], t_outs: list[dict[str, Any]]) -> dict[str, Any]:
    scores = [float(e["s_wb_eff"]) for e in entries] + [0.0] * len(t_outs)
    walls = [float(e["wall_s"]) for e in entries if e.get("wall_s") is not None]
    costs = [float((e.get("telemetry") or {}).get("cost_usd") or 0.0) for e in entries]
    out_toks = [int((e.get("telemetry") or {}).get("output_tokens") or 0) for e in entries]
    in_toks = [
        int((e.get("telemetry") or {}).get("input_tokens") or 0)
        + int((e.get("telemetry") or {}).get("cache_read_tokens") or 0)
        + int((e.get("telemetry") or {}).get("cache_creation_tokens") or 0)
        for e in entries
    ]
    v_calls = [verified_tool_count(e) for e in entries]
    return {
        "n": len(scores),
        "n_ok": len(entries),
        "n_to": len(t_outs),
        "scores": scores,
        "mean": statistics.mean(scores) if scores else float("nan"),
        "std": statistics.stdev(scores) if len(scores) >= 2 else 0.0,
        "wall_mean": statistics.mean(walls) if walls else float("nan"),
        "cost_mean": statistics.mean(costs) if costs else 0.0,
        "in_tok_mean": statistics.mean(in_toks) if in_toks else 0.0,
        "out_tok_mean": statistics.mean(out_toks) if out_toks else 0.0,
        "v_adopted": sum(1 for c in v_calls if c > 0),
        "v_calls_mean": statistics.mean(v_calls) if v_calls else 0.0,
        "quarantined": sum(1 for e in entries if e.get("quarantined")),
    }


def main() -> None:
    runs, timeouts = load_all_runs_and_timeouts()
    by_tsma: dict[tuple[str, int, str, str], list[dict[str, Any]]] = defaultdict(list)
    to_tsma: dict[tuple[str, int, str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in runs:
        by_tsma[(r["task"], int(r.get("seed") or 0), r["model"], r["arm"])].append(r)
    for t in timeouts:
        to_tsma[(t["task"], int(t.get("seed") or 0), t["model"], t["arm"])].append(t)

    out: dict[str, Any] = {
        "total_verified": len(runs),
        "total_timeouts": len(timeouts),
        "heldout": {},
        "unseen_seeds": {},
        "interface_controls": {},
        "clean_astra": {},
        "replicated_stats": {},
    }

    print(f"=== TOTAL DATASET: {len(runs)} verified + {len(timeouts)} timeouts ({len(runs)+len(timeouts)} rows) ===")
    total_claude_cost = sum(float((r.get("telemetry") or {}).get("cost_usd") or 0.0) for r in runs)
    print(f"Total Claude API cost across all verified runs: ${total_claude_cost:.2f}")

    # Adoption across main 20 tasks (seed=0, core tool arms)
    print("\n--- 0. OVERALL TOOL ADOPTION (20 main tasks, seed=0, core arms sdk/cli/mcp) ---")
    for arm in ["sdk", "cli", "mcp"]:
        arm_runs = [r for r in runs if r["arm"] == arm and int(r.get("seed") or 0) == 0 and r["task"] not in HELDOUT_TASKS]
        ad_v = sum(1 for r in arm_runs if verified_tool_count(r) > 0)
        q_cnt = sum(1 for r in arm_runs if r.get("quarantined"))
        fc_cnt = sum(1 for r in arm_runs if verified_tool_count(r) > 0 and (r.get("forward_chains") or 0) > 0)
        print(f"  {arm:4s}: verified_adopt={ad_v}/{len(arm_runs)} ({100.0*ad_v/max(1,len(arm_runs)):.1f}%) | quar={q_cnt}/{len(arm_runs)} | fc>0_when_called={fc_cnt}")

    print("\n--- 1A. HELD-OUT UNTOUCHED TASKS (seed=0) ---")
    for task in sorted(HELDOUT_TASKS):
        for model in sorted({r["model"] for r in runs if r["task"] == task}):
            out["heldout"].setdefault(f"{task}|{model}", {})
            for arm in CORE_ARMS:
                es = sorted(by_tsma.get((task, 0, model, arm), []), key=lambda x: x["sample"])
                ts = to_tsma.get((task, 0, model, arm), [])
                if not es and not ts:
                    continue
                s = summarize_group(es, ts)
                out["heldout"][f"{task}|{model}"][arm] = s
                print(
                    f"  {task} | {model:17s} | {arm:5s} | n={s['n']} mean={s['mean']:.4f}+/-{s['std']:.4f} "
                    f"wall={s['wall_mean']:.1f}s cost=${s['cost_mean']:.4f} v_ad={s['v_adopted']}/{s['n_ok']} quar={s['quarantined']}"
                )

    print("\n--- 1B. HELD-OUT UNSEEN CHECKPOINTS (TR05-DEAD-002 seeds 1 & 2) ---")
    for seed in (1, 2):
        out["unseen_seeds"][f"TR05-DEAD-002|s{seed}"] = {}
        for arm in ["raw", "hints", "cli"]:
            es = sorted(by_tsma.get(("TR05-DEAD-002", seed, "claude-haiku-5-5", arm), []), key=lambda x: x["sample"])
            ts = to_tsma.get(("TR05-DEAD-002", seed, "claude-haiku-5-5", arm), [])
            s = summarize_group(es, ts)
            out["unseen_seeds"][f"TR05-DEAD-002|s{seed}"][arm] = s
            print(
                f"  TR05-DEAD-002 s{seed} | {arm:5s} | n={s['n']} (ok={s['n_ok']},to={s['n_to']}) "
                f"mean={s['mean']:.4f}+/-{s['std']:.4f} wall={s['wall_mean']:.1f}s cost=${s['cost_mean']:.4f} v_ad={s['v_adopted']}/{s['n_ok']}"
            )

    print("\n--- 2. CONTROLLED INTERFACE ABLATIONS (seed=0: sdk_turnkey / mcp_matched vs sdk / cli / mcp) ---")
    for task, model in [
        ("TR05-DEAD-002", "claude-haiku-5-5"),
        ("TR05-OUTLIER-001", "claude-sonnet-5-5"),
        ("TR02-LOOP-003", "claude-sonnet-5-5"),
    ]:
        key = f"{task}|{model}"
        out["interface_controls"][key] = {}
        print(f"  [{key}]")
        for arm in ["sdk", "sdk_turnkey", "cli", "mcp", "mcp_matched"]:
            es = sorted(by_tsma.get((task, 0, model, arm), []), key=lambda x: x["sample"])
            ts = to_tsma.get((task, 0, model, arm), [])
            if task == "TR05-OUTLIER-001" and arm in ("cli", "mcp"):
                es = [e for e in es if int(e["sample"]) >= 1]
            if task == "TR02-LOOP-003" and arm == "cli":
                es = [e for e in es if int(e["sample"]) >= 2]
            if not es and not ts:
                continue
            s = summarize_group(es, ts)
            out["interface_controls"][key][arm] = s
            print(
                f"    {arm:12s}: n={s['n']} (ok={s['n_ok']},to={s['n_to']}) mean={s['mean']:.4f}+/-{s['std']:.4f} "
                f"wall={s['wall_mean']:.1f}s cost=${s['cost_mean']:.4f} out_tok={s['out_tok_mean']:.0f} "
                f"v_ad={s['v_adopted']}/{s['n_ok']} quar={s['quarantined']}"
            )

    print("\n--- 3. CLEAN GPT-6-ASTRA RUNS (quarantined==False) ---")
    for task in sorted({r["task"] for r in runs if r["model"] == "gpt-6-astra"}):
        for arm in CORE_ARMS:
            es = sorted(
                [r for r in by_tsma.get((task, 0, "gpt-6-astra", arm), []) if not r.get("quarantined")],
                key=lambda x: x["sample"],
            )
            if not es:
                continue
            s = summarize_group(es, [])
            out["clean_astra"].setdefault(task, {})[arm] = s
            print(
                f"  {task:16s} | {arm:5s} | n={s['n']} mean={s['mean']:.4f} scores={[round(x,4) for x in s['scores']]} "
                f"wall={s['wall_mean']:.1f}s v_ad={s['v_adopted']}/{s['n_ok']}"
            )

    print("\n--- 4. REPLICATED PAIRWISE BOOTSTRAP & EXACT PERMUTATION TESTS (seed=0) ---")
    for task, model, best_arm in [
        ("TR05-DEAD-002", "claude-haiku-5-5", "cli"),
        ("TR05-OUTLIER-001", "claude-haiku-5-5", "cli"),
        ("TR05-OUTLIER-001", "claude-sonnet-5-5", "mcp"),
        ("TR05-OUTLIER-001", "claude-sonnet-5-5", "mcp_matched"),
        ("TR05-OUTLIER-002", "claude-haiku-5-5", "cli"),
        ("TR05-OUTLIER-002", "claude-sonnet-5-5", "mcp"),
        ("TR02-LOOP-003", "claude-sonnet-5-5", "cli"),
        ("TR02-LOOP-003", "claude-sonnet-5-5", "mcp_matched"),
        ("TR02-LOOP-001", "claude-sonnet-5-5", "cli"),
    ]:
        def get_scores(arm: str) -> list[float]:
            es = sorted(by_tsma.get((task, 0, model, arm), []), key=lambda x: x["sample"])
            ts = to_tsma.get((task, 0, model, arm), [])
            if task == "TR05-OUTLIER-001" and arm in ("cli", "mcp"):
                es = [e for e in es if int(e["sample"]) >= 1]
            if task == "TR02-LOOP-003" and arm == "cli":
                es = [e for e in es if int(e["sample"]) >= 2]
            return [float(e["s_wb_eff"]) for e in es] + [0.0] * len(ts)

        sc_best = get_scores(best_arm)
        sc_raw = get_scores("raw")
        sc_hints = get_scores("hints")
        if sc_best and sc_raw:
            d_r, lo_r, hi_r = bootstrap_ci_diff(sc_best, sc_raw)
            p_r = exact_perm_pvalue(sc_best, sc_raw)
            d_h, lo_h, hi_h = bootstrap_ci_diff(sc_best, sc_hints) if sc_hints else (float("nan"), float("nan"), float("nan"))
            p_h = exact_perm_pvalue(sc_best, sc_hints) if sc_hints else float("nan")
            out["replicated_stats"][f"{task}|{model}|{best_arm}"] = {
                "arm_n": len(sc_best), "raw_n": len(sc_raw), "hints_n": len(sc_hints),
                "arm_mean": statistics.mean(sc_best), "arm_std": statistics.stdev(sc_best) if len(sc_best) > 1 else 0.0,
                "raw_mean": statistics.mean(sc_raw), "raw_std": statistics.stdev(sc_raw) if len(sc_raw) > 1 else 0.0,
                "hints_mean": statistics.mean(sc_hints) if sc_hints else float("nan"),
                "hints_std": statistics.stdev(sc_hints) if len(sc_hints) > 1 else 0.0,
                "vs_raw": {"diff": d_r, "ci95": [lo_r, hi_r], "p_perm": p_r},
                "vs_hints": {"diff": d_h, "ci95": [lo_h, hi_h], "p_perm": p_h},
            }
            print(
                f"  {task:16s} | {model:17s} | {best_arm:11s}(n={len(sc_best)},{statistics.mean(sc_best):.4f}) "
                f"vs raw(n={len(sc_raw)},{statistics.mean(sc_raw):.4f}): delta={d_r:+.4f} [{lo_r:+.4f},{hi_r:+.4f}] p={p_r:.4f} | "
                f"vs hints(n={len(sc_hints)},{statistics.mean(sc_hints) if sc_hints else 0:.4f}): delta={d_h:+.4f} [{lo_h:+.4f},{hi_h:+.4f}] p={p_h:.4f}"
            )

    # Exact stratified permutation tests across all 6 replicated rows (exact convolution over per-stratum combinations)
    print("\n--- 5. EXACT STRATIFIED PERMUTATION TESTS (6 replicated seed=0 rows) ---")
    six_rows = [
        ("TR05-DEAD-002", "claude-haiku-5-5", "cli"),
        ("TR05-OUTLIER-001", "claude-haiku-5-5", "cli"),
        ("TR05-OUTLIER-001", "claude-sonnet-5-5", "mcp"),
        ("TR05-OUTLIER-002", "claude-haiku-5-5", "cli"),
        ("TR05-OUTLIER-002", "claude-sonnet-5-5", "mcp"),
        ("TR02-LOOP-003", "claude-sonnet-5-5", "cli"),
    ]

    def get_row_scores(task: str, model: str, arm: str, include_prefix: bool = False) -> list[float]:
        es = sorted(by_tsma.get((task, 0, model, arm), []), key=lambda x: x["sample"])
        ts = to_tsma.get((task, 0, model, arm), [])
        if not include_prefix:
            if task == "TR05-OUTLIER-001" and arm in ("cli", "mcp"):
                es = [e for e in es if int(e["sample"]) >= 1]
            if task == "TR02-LOOP-003" and arm == "cli":
                es = [e for e in es if int(e["sample"]) >= 2]
        return [float(e["s_wb_eff"]) for e in es] + [0.0] * len(ts)

    def exact_stratified_perm(strata: list[tuple[list[float], list[float]]]) -> dict[str, Any]:
        # Each stratum has (treat_scores, ctrl_scores); compute exact distribution of mean(diff_i)
        # using exact discrete DP on quantized diffs (scale 1e6 -> exact to 1e-6).
        scale = 1_000_000
        obs_diffs = [statistics.mean(a) - statistics.mean(b) for a, b in strata]
        obs_sum = sum(round(d * scale) for d in obs_diffs)
        obs_mean = statistics.mean(obs_diffs)

        dist: dict[int, int] = {0: 1}
        total_perms = 1
        for a, b in strata:
            pool = list(a) + list(b)
            na, nb = len(a), len(b)
            n = na + nb
            s_dist: dict[int, int] = defaultdict(int)
            c = 0
            for idx in itertools.combinations(range(n), na):
                s_idx = set(idx)
                ma = sum(pool[i] for i in idx) / na
                mb = sum(pool[i] for i in range(n) if i not in s_idx) / nb
                s_dist[round((ma - mb) * scale)] += 1
                c += 1
            total_perms *= c
            new_dist: dict[int, int] = defaultdict(int)
            for k1, v1 in dist.items():
                for k2, v2 in s_dist.items():
                    new_dist[k1 + k2] += v1 * v2
            dist = new_dist

        ge_one = sum(v for k, v in dist.items() if k >= obs_sum - 1)
        ge_two = sum(v for k, v in dist.items() if abs(k) >= abs(obs_sum) - 1)
        return {
            "mean_delta": obs_mean,
            "per_row_deltas": [round(d, 6) for d in obs_diffs],
            "total_permutations": total_perms,
            "p_one_sided_exact": ge_one / total_perms,
            "p_two_sided_exact": ge_two / total_perms,
        }

    out["stratified_permutation"] = {}
    configs = [
        ("best_core_arm_postfix", lambda t, m, ba: ba, False),
        ("prespecified_cli_postfix", lambda t, m, ba: "cli", False),
        ("prespecified_cli_all_replicates", lambda t, m, ba: "cli", True),
        ("prespecified_mcp_postfix", lambda t, m, ba: "mcp", False),
    ]
    for name, arm_fn, inc_pre in configs:
        out["stratified_permutation"][name] = {}
        for ctrl in ("raw", "hints"):
            strata = [
                (get_row_scores(t, m, arm_fn(t, m, ba), include_prefix=inc_pre), get_row_scores(t, m, ctrl, include_prefix=True))
                for t, m, ba in six_rows
            ]
            res = exact_stratified_perm(strata)
            out["stratified_permutation"][name][f"vs_{ctrl}"] = res
            print(
                f"  {name:32s} vs {ctrl:5s}: mean_delta={res['mean_delta']:+.4f} "
                f"p_1s={res['p_one_sided_exact']:.6f} p_2s={res['p_two_sided_exact']:.6f} "
                f"(exact over {res['total_permutations']:,} perms)"
            )

    out_path = REPO_ROOT / "results" / "icml_stats_summary.json"
    out_path.write_text(json.dumps(out, indent=2))
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
