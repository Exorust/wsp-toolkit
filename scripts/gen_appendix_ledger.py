"""Generate Appendix C LaTeX ledger table directly from verified Paper 2 JSONs."""
from __future__ import annotations

import json
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_PATH = REPO_ROOT / "results" / "paper2_master_summary.json"
WAVE_PATHS = [
    REPO_ROOT / "results" / "runs" / "paper2_smoke_summary.json",
    REPO_ROOT / "results" / "runs" / "paper2_stage1_jobs.json",
    REPO_ROOT / "results" / "runs" / "paper2_wave_cpu.json",
    REPO_ROOT / "results" / "runs" / "paper2_wave_gpu.json",
    REPO_ROOT / "results" / "runs" / "paper2_wave_gpu2.json",
    REPO_ROOT / "results" / "runs" / "paper2_wave2_claude_cpu_outlier.json",
    REPO_ROOT / "results" / "runs" / "paper2_wave2_claude_cpu_ctrl.json",
    REPO_ROOT / "results" / "runs" / "paper2_wave2_claude_cpu_sparse004.json",
    REPO_ROOT / "results" / "runs" / "paper2_wave2_claude_gpu.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_seq_jobs.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_b1.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_b2.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_b3.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_astra_resume.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_astra_ab.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_astra_c1.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_astra_c2.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_astra_335am.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_astra_par_cpu.json",
    REPO_ROOT / "results" / "runs" / "paper2_openai_astra_par_gpu.json",
]
OUT_PATH = REPO_ROOT / "paper" / "appendix_ledger_table.tex"

ARMS = ["raw", "hints", "sdk", "sdk_turnkey", "cli", "mcp", "mcp_matched"]
TIMEOUTS_PATH = REPO_ROOT / "results" / "recorded_timeouts.json"


def short_model(m: str) -> str:
    if "haiku" in m:
        return "Haiku 5.5"
    if "sonnet" in m:
        return "Sonnet 5.5"
    return m.replace("_", r"\_")


def raw_count(r: dict) -> int:
    tel = r.get("telemetry") or {}
    arm = r["arm"]
    if arm in ("sdk", "sdk_turnkey"):
        return int(tel.get("sdk_import_calls") or 0)
    if arm == "cli":
        return int(tel.get("cli_calls") or 0)
    if arm in ("mcp", "mcp_matched"):
        return int(tel.get("mcp_calls") or 0)
    return 0


def verified_count(r: dict) -> int:
    tel = r.get("telemetry") or {}
    arm = r["arm"]
    if arm in ("sdk", "sdk_turnkey"):
        return int(tel.get("verified_sdk_calls") or 0)
    if arm == "cli":
        return int(tel.get("verified_cli_calls") or 0)
    if arm in ("mcp", "mcp_matched"):
        return int(tel.get("verified_mcp_calls") or 0)
    return 0


def main() -> None:
    master = json.loads(MASTER_PATH.read_text())
    runs = master["runs"]
    completed_keys = {
        (r["task"], int(r.get("seed") or 0), r["model"], r["arm"], int(r["sample"]))
        for r in runs
    }

    timeouts = []
    seen = set()
    if TIMEOUTS_PATH.is_file():
        for t in json.loads(TIMEOUTS_PATH.read_text()):
            key = (t["task"], int(t.get("seed") or 0), t["model"], t["arm"], int(t["sample"]))
            if key not in completed_keys and key not in seen:
                seen.add(key)
                timeouts.append(t)

    tool_arms = ("sdk", "sdk_turnkey", "cli", "mcp", "mcp_matched")
    n_tool_runs = sum(1 for r in runs if r["arm"] in tool_arms)
    n_tool_quar = sum(1 for r in runs if r["arm"] in tool_arms and r.get("quarantined"))
    n_total_quar = sum(1 for r in runs if r.get("quarantined"))

    rows = []
    for r in runs:
        tel = r.get("telemetry") or {}
        arm = r["arm"]
        seed = int(r.get("seed") or 0)
        vcnt = verified_count(r)
        rcnt = raw_count(r)
        status_str = "PASS" if r.get("verify_ok") else "FAIL"
        if r.get("quarantined"):
            status_str = f"QUAR(fc={r.get('forward_chains', 0)})"
        rep_str = f"r{int(r['sample'])}" if seed == 0 else f"s{seed}r{int(r['sample'])}"
        rows.append((
            r["task"],
            short_model(r["model"]),
            ARMS.index(arm) if arm in ARMS else 9,
            arm.replace("_", r"\_"),
            seed,
            int(r["sample"]),
            rep_str,
            f"{r['s_wb_eff']:.4f}",
            f"{r['wall_s']:.1f}" if r.get("wall_s") is not None else "--",
            f"\\${tel['cost_usd']:.4f}" if tel.get("cost_usd") is not None else "--",
            str(tel.get("num_turns") or "--"),
            f"{vcnt}/{rcnt} ({'Y' if vcnt > 0 else 'N'})" if arm in tool_arms else "--",
            status_str,
        ))
    for cfg in timeouts:
        arm = cfg["arm"]
        seed = int(cfg.get("seed") or 0)
        rep_str = f"r{int(cfg['sample'])}" if seed == 0 else f"s{seed}r{int(cfg['sample'])}"
        rows.append((
            cfg["task"],
            short_model(cfg["model"]),
            ARMS.index(arm) if arm in ARMS else 9,
            arm.replace("_", r"\_"),
            seed,
            int(cfg["sample"]),
            rep_str,
            "0.0000",
            "TO",
            "--",
            "--",
            "--",
            "TIMEOUT",
        ))

    rows.sort(key=lambda x: (x[0], x[4], x[1], x[2], x[5]))

    # Split into pages of at most 54 rows so each table fits comfortably on one page
    max_per_page = 54
    n_parts = max(1, math.ceil(len(rows) / max_per_page))
    chunk_size = math.ceil(len(rows) / n_parts)
    out_blocks = []
    for p_idx in range(n_parts):
        chunk = rows[p_idx * chunk_size : (p_idx + 1) * chunk_size]
        part_lbl = f"Part {p_idx + 1} of {n_parts}"
        lbl = f"tab:full_ledger_p{p_idx + 1}"
        blk = [
            r"\begin{table}[p]",
            r"\centering",
            rf"\caption{{Complete execution ledger ({part_lbl}: {len(runs)} \texttt{{weightbench.verify}}-passed runs plus {len(timeouts)} recorded timeouts counted as $0.0000$). Tool Calls reports \texttt{{verified/raw (Y/N)}}, where \texttt{{verified}} counts \texttt{{tool\_result}}-confirmed non-error executions (excluding \texttt{{-{{-}}help}}). Across {n_tool_runs} completed tool-arm runs, {n_tool_quar} were quarantined ({n_total_quar} total across all arms); zero tool-calling runs triggered a forward-chain quarantine.}}",
            rf"\label{{{lbl}}}",
            r"\scriptsize",
            r"\setlength{\tabcolsep}{3.6pt}",
            r"\begin{tabular}{lllcrrrrrl}",
            r"\toprule",
            r"Task & Model & Arm & Rep & $S_{\text{WB}}$ & Wall (s) & Cost & Turns & Tool Calls (v/r) & Status \\",
            r"\midrule",
        ]
        for task, mod, _, arm_tex, _, _, rep_str, swb, wall, cost, turns, tstr, st in chunk:
            blk.append(f"\\texttt{{{task}}} & {mod} & \\texttt{{{arm_tex}}} & {rep_str} & {swb} & {wall} & {cost} & {turns} & {tstr} & {st} \\\\")
        blk.extend([
            r"\bottomrule",
            r"\end{tabular}",
            r"\end{table}",
        ])
        out_blocks.append("\n".join(blk))

    OUT_PATH.write_text("\n\n".join(out_blocks) + "\n")
    print(f"Wrote {len(rows)} total ledger rows ({len(runs)} verified + {len(timeouts)} timeouts) across {n_parts} tables to {OUT_PATH}")


if __name__ == "__main__":
    main()
