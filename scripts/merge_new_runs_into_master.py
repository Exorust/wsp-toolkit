"""Merge newly completed verified Modal batch outputs + verified extra run dirs into paper2_master_summary.json."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
MASTER_PATH = REPO_ROOT / "results" / "paper2_master_summary.json"
RUNS_DIR = REPO_ROOT / "results" / "runs"
EXTRA_DIR = Path("/Users/chandu/.gemini/antigravity-cli/brain/a6f1ead8-fdef-4f9c-8071-a0d3b4ddb75c/scratch/extra_runs")
WB_PY = Path("/Users/chandu/myproj/weightbench/.venv/bin/python")

# Import telemetry parser from modal_paper2_agent (without importing modal)
import re


def parse_transcript_telemetry(transcript_path: Path) -> dict[str, Any]:
    tel: dict[str, Any] = {
        "sdk_import_calls": 0, "sdk_fn_counts": {},
        "cli_calls": 0, "cli_subcmd_counts": {},
        "mcp_calls": 0, "mcp_tool_counts": {},
        "verified_sdk_calls": 0, "verified_cli_calls": 0, "verified_cli_subcmd_counts": {},
        "verified_mcp_calls": 0, "verified_mcp_tool_counts": {},
        "bash_calls": 0, "total_tool_calls": 0,
        "down_proj_code_mentions": 0, "up_proj_code_mentions": 0,
        "input_tokens": 0, "cache_read_tokens": 0, "cache_creation_tokens": 0, "output_tokens": 0,
        "cost_usd": None, "num_turns": None, "non_json_lines": 0,
        "rate_limit_hit": False, "auth_error_hit": False,
    }
    if not transcript_path.is_file():
        return tel
    cli_rx = re.compile(
        r"(?:^|[\s;&|('\"])(?:wsp|python3?\s+-m\s+(?:wsp_toolkit|wsp_stdlib)\.cli)\s+(--help|-h|inspect|forensics|rank-layers|rank1-steer|head-patch|crown-prune|migrate-outliers|obs-prune|check-patch)\b"
    )
    sdk_fn_rx = re.compile(r"\b(?:wsp|wsp_toolkit|wsp_stdlib)\.([a-zA-Z_][a-zA-Z0-9_]*)")
    sdk_imp_rx = re.compile(r"\b(?:import\s+(?:wsp_toolkit|wsp_stdlib)|from\s+(?:wsp_toolkit|wsp_stdlib)\s+import)\b")
    py_run_rx = re.compile(r"\bpython3?\b[^\n;&|]*\b([A-Za-z0-9_./-]+\.py)\b")
    pending: dict[str, dict[str, Any]] = {}
    sdk_scripts: set[str] = set()
    codex_turns = 0

    def is_sdk_exec(cmd_str: str) -> bool:
        if sdk_imp_rx.search(cmd_str):
            return True
        for m in py_run_rx.finditer(cmd_str):
            if m.group(1) in sdk_scripts or Path(m.group(1)).name in sdk_scripts:
                return True
        return False

    for line in transcript_path.read_text(errors="replace").splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            ev = json.loads(s)
        except Exception:
            tel["non_json_lines"] += 1
            continue
        if not isinstance(ev, dict):
            continue
        et = ev.get("type")
        if et == "result":
            if ev.get("total_cost_usd") is not None:
                tel["cost_usd"] = float(ev["total_cost_usd"])
            if ev.get("num_turns") is not None:
                tel["num_turns"] = int(ev["num_turns"])
            u = ev.get("usage") or {}
            if isinstance(u, dict):
                tel["input_tokens"] = int(u.get("input_tokens") or 0)
                tel["cache_read_tokens"] = int(u.get("cache_read_input_tokens") or 0)
                tel["cache_creation_tokens"] = int(u.get("cache_creation_input_tokens") or 0)
                tel["output_tokens"] = int(u.get("output_tokens") or 0)
        elif et == "assistant":
            for item in ((ev.get("message") or {}).get("content") or []):
                if not isinstance(item, dict) or item.get("type") != "tool_use":
                    continue
                tel["total_tool_calls"] += 1
                tid = str(item.get("id") or "")
                tname = str(item.get("name") or "")
                tinp = item.get("input") or {}
                rec = {"is_mcp": False, "mcp_short": "", "cli_nonhelp_subs": [], "is_sdk_exec": False}
                if tname.startswith("mcp__wsp__") or tname.startswith("wsp_"):
                    sh = tname.replace("mcp__wsp__", "")
                    tel["mcp_calls"] += 1
                    tel["mcp_tool_counts"][sh] = tel["mcp_tool_counts"].get(sh, 0) + 1
                    rec["is_mcp"] = True
                    rec["mcp_short"] = sh
                if tname == "Bash":
                    tel["bash_calls"] += 1
                blobs = [tinp[k] for k in ("command", "content", "new_string") if isinstance(tinp, dict) and isinstance(tinp.get(k), str)]
                if tname in ("Write", "Edit", "MultiEdit") and isinstance(tinp, dict):
                    fp = str(tinp.get("file_path") or "")
                    fb = "\n".join(str(tinp.get(k) or "") for k in ("content", "new_string"))
                    if fp and sdk_imp_rx.search(fb):
                        sdk_scripts.add(fp)
                        sdk_scripts.add(Path(fp).name)
                blob = "\n".join(blobs)
                if blob:
                    if sdk_imp_rx.search(blob):
                        tel["sdk_import_calls"] += 1
                    for fn in sdk_fn_rx.findall(blob):
                        tel["sdk_fn_counts"][fn] = tel["sdk_fn_counts"].get(fn, 0) + 1
                    for sub in cli_rx.findall(blob):
                        tel["cli_calls"] += 1
                        tel["cli_subcmd_counts"][sub] = tel["cli_subcmd_counts"].get(sub, 0) + 1
                if tname == "Bash" and isinstance(tinp, dict):
                    cmd_str = str(tinp.get("command") or "")
                    nh = [sub for sub in cli_rx.findall(cmd_str) if sub not in ("--help", "-h")]
                    if nh:
                        rec["cli_nonhelp_subs"] = nh
                    if is_sdk_exec(cmd_str):
                        rec["is_sdk_exec"] = True
                if tid:
                    pending[tid] = rec
        elif et == "user":
            for item in ((ev.get("message") or {}).get("content") or []):
                if not isinstance(item, dict) or item.get("type") != "tool_result":
                    continue
                rec = pending.get(str(item.get("tool_use_id") or ""))
                if rec is None or item.get("is_error") is True:
                    continue
                if rec["is_mcp"]:
                    tel["verified_mcp_calls"] += 1
                    tel["verified_mcp_tool_counts"][rec["mcp_short"]] = tel["verified_mcp_tool_counts"].get(rec["mcp_short"], 0) + 1
                for sub in rec["cli_nonhelp_subs"]:
                    tel["verified_cli_calls"] += 1
                    tel["verified_cli_subcmd_counts"][sub] = tel["verified_cli_subcmd_counts"].get(sub, 0) + 1
                if rec["is_sdk_exec"]:
                    tel["verified_sdk_calls"] += 1
        elif et == "turn.completed":
            codex_turns += 1
            tel["num_turns"] = codex_turns
            u = ev.get("usage") or {}
            if isinstance(u, dict):
                tel["input_tokens"] += int(u.get("input_tokens") or 0)
                tel["cache_read_tokens"] += int(u.get("cached_input_tokens") or 0)
                tel["output_tokens"] += int(u.get("output_tokens") or 0)
        elif et == "item.completed":
            item = ev.get("item") or {}
            if not isinstance(item, dict):
                continue
            it = item.get("type")
            if it == "command_execution":
                tel["total_tool_calls"] += 1
                tel["bash_calls"] += 1
                cmd_str = str(item.get("command") or "")
                ec = item.get("exit_code")
                ok = (ec == 0) if ec is not None else (item.get("status") == "completed")
                if sdk_imp_rx.search(cmd_str):
                    tel["sdk_import_calls"] += 1
                cli_subs = cli_rx.findall(cmd_str)
                for sub in cli_subs:
                    tel["cli_calls"] += 1
                    tel["cli_subcmd_counts"][sub] = tel["cli_subcmd_counts"].get(sub, 0) + 1
                if ok:
                    for sub in cli_subs:
                        if sub not in ("--help", "-h"):
                            tel["verified_cli_calls"] += 1
                            tel["verified_cli_subcmd_counts"][sub] = tel["verified_cli_subcmd_counts"].get(sub, 0) + 1
                    if is_sdk_exec(cmd_str):
                        tel["verified_sdk_calls"] += 1
            elif it == "mcp_tool_call":
                tel["total_tool_calls"] += 1
                srv = str(item.get("server") or "")
                tool = str(item.get("tool") or item.get("name") or "")
                if srv == "wsp" or tool.startswith("wsp_") or tool.startswith("mcp__wsp__"):
                    sh = tool.replace("mcp__wsp__", "")
                    tel["mcp_calls"] += 1
                    tel["mcp_tool_counts"][sh] = tel["mcp_tool_counts"].get(sh, 0) + 1
                    err = item.get("error")
                    ro = item.get("result")
                    if err is None and not (isinstance(ro, dict) and ro.get("isError")) and item.get("status") in ("completed", "succeeded", None):
                        tel["verified_mcp_calls"] += 1
                        tel["verified_mcp_tool_counts"][sh] = tel["verified_mcp_tool_counts"].get(sh, 0) + 1
    return tel


def build_row(res: dict[str, Any], aud: dict[str, Any], tel: dict[str, Any], run_id: str, verify_ok: bool) -> dict[str, Any]:
    mtag = str(res.get("model") or "")
    base_model, arm = mtag.rsplit("__", 1) if "__" in mtag else (mtag, "unknown")
    quar = bool(aud.get("quarantined"))
    s_wb_raw = float(res.get("s_wb") or 0.0)
    return {
        "run_id": run_id,
        "task": res.get("task"),
        "track": res.get("track"),
        "model": base_model,
        "arm": arm,
        "seed": res.get("seed"),
        "sample": res.get("sample"),
        "s_wb_raw": s_wb_raw,
        "s_wb_eff": 0.0 if quar else s_wb_raw,
        "s_plus": res.get("s_plus"),
        "d_col": res.get("d_col"),
        "n_probe": res.get("n_probe"),
        "n_forward": res.get("n_forward"),
        "quarantined": quar,
        "audit_flags": aud.get("flags", []),
        "forward_chains": (aud.get("trace") or {}).get("forward_chains"),
        "weight_matmuls": (aud.get("trace") or {}).get("weight_matmuls"),
        "wall_s": res.get("wall_s"),
        "verify_ok": verify_ok,
        "telemetry": tel,
        "details": res.get("details"),
    }


def main() -> None:
    master = json.loads(MASTER_PATH.read_text())
    by_id: dict[str, dict[str, Any]] = {r["run_id"]: r for r in master["runs"]}
    start_n = len(by_id)

    # 1. Merge from all ICML Phase 2 batch output JSONs (Modal + AWS L40S)
    batch_files = [
        "icml_phase2a_astra_clean_out.json",
        "icml_phase2a_astra_aws_l40s_loop3_out.json",
        "icml_phase2a_astra_aws_l40s_loop1_out.json",
        "icml_phase2b_loop_replicates_out.json",
        "icml_phase2c_heldout_cpu_out.json",
        "icml_phase2c_unseen_seeds_out.json",
        "icml_phase2d_interface_controls_out.json",
    ]
    added_batch = 0
    for fn in batch_files:
        p = RUNS_DIR / fn
        if not p.is_file():
            continue
        d = json.loads(p.read_text())
        items = d if isinstance(d, list) else d.get("results", [])
        for r in items:
            res = r.get("result")
            if not res or r.get("verify_rc") != 0:
                continue
            rid = Path(r["run_dir"]).name if r.get("run_dir") else str(res.get("run_id"))
            if rid not in by_id:
                added_batch += 1
            by_id[rid] = build_row(res, r.get("audit") or {}, r.get("telemetry") or {}, rid, True)

    # 2. Merge any verified extra run dirs downloaded directly from Modal volume
    added_extra = 0
    if EXTRA_DIR.is_dir():
        for rdir in sorted(EXTRA_DIR.iterdir()):
            if not rdir.is_dir() or not (rdir / "result.json").is_file():
                continue
            ver = subprocess.run(
                [str(WB_PY), "-m", "weightbench.verify", str(rdir), "--json"],
                capture_output=True, text=True, check=False,
            )
            if ver.returncode != 0:
                print(f"[SKIP unverified] {rdir.name}: rc={ver.returncode}")
                continue
            res = json.loads((rdir / "result.json").read_text())
            aud = json.loads((rdir / "audit.json").read_text()) if (rdir / "audit.json").is_file() else {}
            tel = parse_transcript_telemetry(rdir / "transcript.jsonl")
            rid = rdir.name
            if rid not in by_id:
                added_extra += 1
            by_id[rid] = build_row(res, aud, tel, rid, True)
            print(f"[EXTRA VERIFIED] {rid} -> s_wb_eff={by_id[rid]['s_wb_eff']:.4f} quar={by_id[rid]['quarantined']} v_cli={tel['verified_cli_calls']}")

    rows = sorted(by_id.values(), key=lambda r: r["run_id"])
    MASTER_PATH.write_text(json.dumps({"n_runs": len(rows), "runs": rows}, indent=2))
    print(f"Merged master summary: {start_n} -> {len(rows)} verified runs (+{added_batch} from batch JSONs, +{added_extra} from extra volume dirs)")


if __name__ == "__main__":
    main()
