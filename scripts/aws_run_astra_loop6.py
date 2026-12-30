#!/usr/bin/env python3
"""Run the 6 remaining gpt-6-astra TR02-LOOP r2 episodes on AWS Batch GPU.

Replicates the exact WeightBench environment from scripts/modal_paper2_agent.py:
  - Python 3.12 + unmodified WeightBench (bubblewrap + agent_guard + weightbench.verify)
  - torch==2.15.0, transformers==5.22.2, numpy==2.5.4, scipy==1.18.1, safetensors==0.8.0
  - Isolated /opt/wb-agent-venv-raw vs /opt/wb-agent-venv-stdlib (wsp_toolkit)
  - /opt/wb-cli-bin/wsp on PATH strictly for the `cli` arm
  - OAuth warmup probe before benchmark episodes (prevents transcript_malformed)
  - Soft internal deadline (10000s) well inside hard 10800s AWS Batch timeout so /output
    always uploads cleanly to S3.
"""
from __future__ import annotations

import argparse
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

JOBS_SHARD_A: List[Dict[str, Any]] = [
    {"task_id": "TR02-LOOP-003", "arm": "cli",   "cli": "codex", "model": "gpt-6-astra", "seed": 0, "sample": 2, "max_turns": 80, "timeout_s": 1800},
    {"task_id": "TR02-LOOP-003", "arm": "raw",   "cli": "codex", "model": "gpt-6-astra", "seed": 0, "sample": 2, "max_turns": 80, "timeout_s": 1800},
    {"task_id": "TR02-LOOP-003", "arm": "hints", "cli": "codex", "model": "gpt-6-astra", "seed": 0, "sample": 2, "max_turns": 80, "timeout_s": 1800},
]
JOBS_SHARD_B: List[Dict[str, Any]] = [
    {"task_id": "TR02-LOOP-003", "arm": "sdk",   "cli": "codex", "model": "gpt-6-astra", "seed": 0, "sample": 2, "max_turns": 80, "timeout_s": 1800},
    {"task_id": "TR02-LOOP-003", "arm": "mcp",   "cli": "codex", "model": "gpt-6-astra", "seed": 0, "sample": 2, "max_turns": 80, "timeout_s": 1800},
    {"task_id": "TR02-LOOP-001", "arm": "raw",   "cli": "codex", "model": "gpt-6-astra", "seed": 0, "sample": 2, "max_turns": 80, "timeout_s": 1800},
]
JOBS: List[Dict[str, Any]] = JOBS_SHARD_A + JOBS_SHARD_B

HARNESS_PACKAGES = [
    "numpy==2.5.4",
    "torch==2.15.0",
    "pyyaml==6.0.3",
    "minatar==1.0.15",
    "scipy==1.18.1",
    "safetensors==0.8.0",
    "transformers==5.22.2",
    "datasets==5.1.0",
    "accelerate==1.15.0",
    "huggingface_hub==2.4.0",
    "scikit-learn",
    "pykakasi>=2.3",
]

START_TIME = time.time()
SOFT_DEADLINE_S = 13500  # Leave ~900s buffer before 14400s Batch hard kill
OUT_DIR = Path("/output")
OUT_RUNS_DIR = OUT_DIR / "runs"
OUT_JSON = OUT_DIR / "aws_astra_loop6_out.json"


def log(msg: str) -> None:
    dt = time.time() - START_TIME
    print(f"[aws-wb +{dt:7.1f}s] {msg}", flush=True)


def run_shell(cmd: str, check: bool = True) -> subprocess.CompletedProcess:
    log(f"$ {cmd}")
    return subprocess.run(["/bin/bash", "-lc", cmd], check=check)


def setup_environment() -> None:
    log("Checking GPU and installing OS dependencies...")
    subprocess.run(["nvidia-smi"], check=False)

    run_shell(
        "export DEBIAN_FRONTEND=noninteractive && "
        "apt-get update -qq && "
        "apt-get install -y -qq --no-install-recommends bubblewrap ca-certificates curl git gnupg procps && "
        "curl -fsSL https://deb.nodesource.com/setup_22.x | bash - >/dev/null && "
        "apt-get install -y -qq nodejs && "
        "rm -rf /var/lib/apt/lists/*"
    )

    # In privileged ECS/Docker containers, Docker's masked/ro submounts under /proc
    # trigger Linux kernel EPERM when non-root `bwrap --unshare-all --proc /proc`
    # tries to mount a fresh procfs in a child user namespace. Unmount every submount
    # listed under /proc/ in /proc/self/mountinfo, remount a clean /proc, and verify
    # WeightBench's exact bwrap invocation as non-root wbuser BEFORE pip or prebuilds.
    run_shell("id -u wbuser >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/bash wbuser")
    run_shell("mount --make-rprivate / 2>/dev/null || true")
    proc_submounts: list[str] = []
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[4].startswith("/proc/"):
            proc_submounts.append(parts[4])
    for mp in sorted(set(proc_submounts), key=len, reverse=True):
        subprocess.run(["umount", "-l", mp], check=False)
    subprocess.run(["mount", "-t", "proc", "proc", "/proc"], check=False)

    # Verify exact WeightBench bubblewrap flags (--unshare-all --proc /proc --dev /dev) as non-root wbuser
    r_bw = subprocess.run(
        [
            "su", "-s", "/bin/bash", "wbuser", "-c",
            "bwrap --die-with-parent --new-session --unshare-all --proc /proc --dev /dev "
            "--ro-bind /usr /usr --ro-bind /etc /etc --ro-bind /bin /bin --ro-bind /lib /lib "
            "--ro-bind /lib64 /lib64 --tmpfs /tmp -- /bin/true",
        ],
        capture_output=True, text=True,
    )
    if r_bw.returncode != 0:
        mi = [ln for ln in Path("/proc/self/mountinfo").read_text().splitlines() if " /proc" in ln]
        raise RuntimeError(f"wbuser bubblewrap --proc /proc failed (rc={r_bw.returncode}): {r_bw.stderr.strip()} | mountinfo={mi[:8]}")
    log("wbuser bubblewrap --unshare-all --proc /proc --dev /dev verified OK.")

    run_shell("npm install -g --silent @openai/codex && codex --version")

    # Optional: cache/restore prebuilt artifacts in S3 so retries never redo 53 min of prebuilds
    # Create directories (wbuser already created before bwrap check)
    run_shell(
        "mkdir -p /srv/weightbench/artifacts /srv/weightbench/runs /opt/wb-wrappers /opt/wb-cli-bin "
        "/home/wbuser/.codex /tmp/wb_hf_cache /tmp/wb_hf_datasets /output/runs"
    )

    # Copy staged WeightBench + wrappers from /workspace
    ws = Path("/workspace")
    for name in ("weightbench", "configs"):
        dst = Path("/srv/weightbench") / name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(ws / "weightbench" / name, dst)
    for name in ("pyproject.toml", "LICENSE"):
        shutil.copy2(ws / "weightbench" / name, Path("/srv/weightbench") / name)
    for p in (ws / "wb_wrappers").iterdir():
        if p.is_file():
            shutil.copy2(p, Path("/opt/wb-wrappers") / p.name)

    log("Building agent venvs (raw & stdlib with wsp_toolkit)...")
    run_shell(
        "python3 -m venv /opt/wb-agent-venv-raw && "
        "/opt/wb-agent-venv-raw/bin/pip install -q --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.15.0 && "
        "/opt/wb-agent-venv-raw/bin/pip install -q --no-cache-dir numpy==2.5.4 scipy==1.18.1 safetensors==0.8.0 && "
        "cp -a /opt/wb-agent-venv-raw /opt/wb-agent-venv-stdlib && "
        "sed -i 's|/opt/wb-agent-venv-raw|/opt/wb-agent-venv-stdlib|g' /opt/wb-agent-venv-stdlib/bin/* /opt/wb-agent-venv-stdlib/pyvenv.cfg || true"
    )

    dst_pkg = Path("/opt/wb-agent-venv-stdlib/lib/python3.12/site-packages/wsp_toolkit")
    if dst_pkg.exists():
        shutil.rmtree(dst_pkg)
    shutil.copytree(ws / "wsp_toolkit", dst_pkg)

    log("Installing GPU harness packages (torch==2.15.0 + transformers==5.22.2 + WeightBench)...")
    pkg_str = " ".join(HARNESS_PACKAGES)
    run_shell(f"pip install -q --no-cache-dir {pkg_str} && pip install -q --no-cache-dir --no-deps -e /srv/weightbench")

    # Verify CUDA visibility immediately
    cuda_out = subprocess.check_output(
        [sys.executable, "-c", "import torch; assert torch.cuda.is_available(), 'CUDA unavailable'; print(torch.__version__, torch.cuda.get_device_name(0), round(torch.cuda.get_device_properties(0).total_memory/1e9, 1), 'GB')"],
        text=True,
    ).strip()
    log(f"CUDA verified OK: {cuda_out}")

    # Install guard .pth and export prompt guides
    run_shell(
        "python3 -c \"from pathlib import Path; from weightbench.harness import sandbox; "
        "sandbox.ensure_guard_pth(Path('/opt/wb-agent-venv-raw')); "
        "sandbox.ensure_guard_pth(Path('/opt/wb-agent-venv-stdlib'))\""
    )
    run_shell(
        "/opt/wb-agent-venv-stdlib/bin/python -c \"import wsp_toolkit, pathlib; p = pathlib.Path('/opt/wb-wrappers'); "
        "(p / 'hints.md').write_text(wsp_toolkit.HINTS_ONLY_GUIDE); "
        "(p / 'sdk.md').write_text(wsp_toolkit.WSP_STDLIB_GUIDE); "
        "(p / 'sdk_turnkey.md').write_text(wsp_toolkit.WSP_SDK_TURNKEY_GUIDE); "
        "(p / 'cli.md').write_text(wsp_toolkit.WSP_CLI_GUIDE); "
        "(p / 'mcp.md').write_text(wsp_toolkit.WSP_MCP_GUIDE); "
        "(p / 'mcp_matched.md').write_text(wsp_toolkit.WSP_MCP_MATCHED_GUIDE)\""
    )
    run_shell(
        "cp /opt/wb-wrappers/wsp /opt/wb-cli-bin/wsp && chmod 755 /opt/wb-cli-bin/wsp && "
        "chmod 755 /opt/wb-wrappers/run_claude_arm.sh /opt/wb-wrappers/run_codex_arm.sh /opt/wb-wrappers/wsp && "
        "chmod 644 /opt/wb-wrappers/wsp_mcp.json /opt/wb-wrappers/*.md && "
        "printf 'if [ -n \"${WB_AGENT_VENV:-}\" ] && [ -d \"${WB_AGENT_VENV}/bin\" ]; then export PATH=\"${WB_AGENT_VENV}/bin:$PATH\"; fi\\n"
        "if [ \"${WB_CLI_ENABLED:-0}\" = \"1\" ]; then export PATH=\"/opt/wb-cli-bin:$PATH\"; fi\\n' > /etc/profile.d/wb_cli_path.sh && "
        "chmod 644 /etc/profile.d/wb_cli_path.sh"
    )

    # Install Codex auth.json privately for wbuser and drop env var immediately
    codex_auth = os.environ.pop("CODEX_AUTH_JSON", "").strip()
    if not codex_auth:
        raise RuntimeError("CODEX_AUTH_JSON secret missing!")
    auth_file = Path("/home/wbuser/.codex/auth.json")
    auth_file.write_text(codex_auth)
    os.chmod(auth_file, 0o600)

    run_shell("chown -R wbuser:wbuser /srv/weightbench /home/wbuser /tmp/wb_hf_cache /tmp/wb_hf_datasets")
    log("Environment setup complete.")


def run_as_wbuser(cmd: List[str], extra_env: Dict[str, str], timeout: int = 3600, stdin_text: str | None = None) -> Dict[str, Any]:
    pw = pwd.getpwnam("wbuser")
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("CODEX_AUTH_JSON", None)
    env["HF_HOME"] = "/tmp/wb_hf_cache"
    env["HF_DATASETS_CACHE"] = "/tmp/wb_hf_datasets"
    env["WB_TR02_BATCH"] = "60"
    env["WB_TORCH_THREADS"] = "4"
    env["TOKENIZERS_PARALLELISM"] = "false"
    env.update(extra_env)
    env["HOME"] = pw.pw_dir
    env["USER"] = "wbuser"
    env["LOGNAME"] = "wbuser"
    env["PATH"] = f"/usr/local/bin:/usr/bin:/bin:{env.get('PATH', '')}"

    def _drop_privs() -> None:
        os.setgid(pw.pw_gid)
        os.setuid(pw.pw_uid)

    try:
        r = subprocess.run(
            cmd,
            cwd="/srv/weightbench",
            env=env,
            input=stdin_text,
            preexec_fn=_drop_privs,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {"rc": r.returncode, "stdout": r.stdout, "stderr": r.stderr}
    except subprocess.TimeoutExpired as exc:
        out_s = (exc.stdout.decode(errors="ignore") if isinstance(exc.stdout, bytes) else (exc.stdout or ""))
        err_s = (exc.stderr.decode(errors="ignore") if isinstance(exc.stderr, bytes) else (exc.stderr or ""))
        return {"rc": -1, "stdout": out_s, "stderr": err_s + "\n[TIMEOUT]"}


def parse_transcript_telemetry(transcript_path: Path) -> Dict[str, Any]:
    tel: Dict[str, Any] = {
        "sdk_import_calls": 0, "sdk_fn_counts": {},
        "cli_calls": 0, "cli_subcmd_counts": {},
        "mcp_calls": 0, "mcp_tool_counts": {},
        "verified_sdk_calls": 0,
        "verified_cli_calls": 0, "verified_cli_subcmd_counts": {},
        "verified_mcp_calls": 0, "verified_mcp_tool_counts": {},
        "bash_calls": 0, "total_tool_calls": 0,
        "down_proj_code_mentions": 0, "up_proj_code_mentions": 0,
        "input_tokens": 0, "cache_read_tokens": 0, "cache_creation_tokens": 0,
        "output_tokens": 0, "cost_usd": None, "num_turns": None,
        "non_json_lines": 0, "rate_limit_hit": False, "auth_error_hit": False,
    }
    if not transcript_path.is_file():
        return tel

    cli_rx = re.compile(
        r"(?:^|[\s;&|('\"])(?:wsp|python3?\s+-m\s+(?:wsp_toolkit|wsp_stdlib)\.cli)\s+(--help|-h|inspect|forensics|rank-layers|rank1-steer|head-patch|crown-prune|migrate-outliers|obs-prune|check-patch)\b"
    )
    sdk_fn_rx = re.compile(r"\b(?:wsp|wsp_toolkit|wsp_stdlib)\.([a-zA-Z_][a-zA-Z0-9_]*)")
    sdk_imp_rx = re.compile(r"\b(?:import\s+(?:wsp_toolkit|wsp_stdlib)|from\s+(?:wsp_toolkit|wsp_stdlib)\s+import)\b")
    py_run_rx = re.compile(r"\bpython3?\b[^\n;&|]*\b([A-Za-z0-9_./-]+\.py)\b")
    rl_rx = re.compile(r"(insufficient_quota|exceeded your current quota|rate_limit_exceeded|usage_limit_reached|too many requests|status\s*429)", re.I)
    auth_rx = re.compile(r"(invalid_api_key|incorrect api key|authentication_error|401 unauthorized)", re.I)

    sdk_scripts: set[str] = set()
    codex_turns = 0

    def _is_sdk_script_exec(cmd_str: str) -> bool:
        if sdk_imp_rx.search(cmd_str):
            return True
        for m in py_run_rx.finditer(cmd_str):
            cand = m.group(1)
            if cand in sdk_scripts or Path(cand).name in sdk_scripts:
                return True
        return False

    for line in transcript_path.read_text(errors="ignore").splitlines():
        s = line.strip()
        if not s:
            continue
        if rl_rx.search(s):
            tel["rate_limit_hit"] = True
        if auth_rx.search(s):
            tel["auth_error_hit"] = True
        try:
            ev = json.loads(s)
        except Exception:
            tel["non_json_lines"] += 1
            continue
        if not isinstance(ev, dict):
            continue
        etype = ev.get("type")
        if etype == "turn.completed":
            codex_turns += 1
            tel["num_turns"] = codex_turns
            usage = ev.get("usage") or {}
            if isinstance(usage, dict):
                tel["input_tokens"] += int(usage.get("input_tokens") or 0)
                tel["cache_read_tokens"] += int(usage.get("cached_input_tokens") or 0)
                tel["output_tokens"] += int(usage.get("output_tokens") or 0)
        elif etype == "item.completed":
            item = ev.get("item")
            if not isinstance(item, dict):
                continue
            itype = item.get("type")
            if itype == "command_execution":
                tel["total_tool_calls"] += 1
                tel["bash_calls"] += 1
                cmd_str = str(item.get("command") or "")
                exit_code = item.get("exit_code")
                succeeded = (exit_code == 0) if exit_code is not None else (item.get("status") == "completed")
                if sdk_imp_rx.search(cmd_str):
                    tel["sdk_import_calls"] += 1
                    for m in re.finditer(r">\s*([A-Za-z0-9_./-]+\.py)\b", cmd_str):
                        sdk_scripts.add(m.group(1))
                        sdk_scripts.add(Path(m.group(1)).name)
                for fn in sdk_fn_rx.findall(cmd_str):
                    tel["sdk_fn_counts"][fn] = tel["sdk_fn_counts"].get(fn, 0) + 1
                cli_subs = cli_rx.findall(cmd_str)
                for sub in cli_subs:
                    tel["cli_calls"] += 1
                    tel["cli_subcmd_counts"][sub] = tel["cli_subcmd_counts"].get(sub, 0) + 1
                tel["down_proj_code_mentions"] += len(re.findall(r"\bdown_proj\b", cmd_str))
                tel["up_proj_code_mentions"] += len(re.findall(r"\bup_proj\b", cmd_str))
                if succeeded:
                    for sub in cli_subs:
                        if sub not in ("--help", "-h"):
                            tel["verified_cli_calls"] += 1
                            tel["verified_cli_subcmd_counts"][sub] = tel["verified_cli_subcmd_counts"].get(sub, 0) + 1
                    if _is_sdk_script_exec(cmd_str):
                        tel["verified_sdk_calls"] += 1
            elif itype == "file_change":
                tel["total_tool_calls"] += 1
                for ch in (item.get("changes") or []):
                    if not isinstance(ch, dict):
                        continue
                    fpath = str(ch.get("path") or "")
                    body = str(ch.get("diff") or ch.get("content") or "")
                    if sdk_imp_rx.search(body):
                        tel["sdk_import_calls"] += 1
                        if fpath:
                            sdk_scripts.add(fpath)
                            sdk_scripts.add(Path(fpath).name)
                    for fn in sdk_fn_rx.findall(body):
                        tel["sdk_fn_counts"][fn] = tel["sdk_fn_counts"].get(fn, 0) + 1
                    tel["down_proj_code_mentions"] += len(re.findall(r"\bdown_proj\b", body))
                    tel["up_proj_code_mentions"] += len(re.findall(r"\bup_proj\b", body))
            elif itype == "mcp_tool_call":
                tel["total_tool_calls"] += 1
                server = str(item.get("server") or "")
                tool = str(item.get("tool") or item.get("name") or "")
                if server == "wsp" or tool.startswith("wsp_") or tool.startswith("mcp__wsp__"):
                    short = tool.replace("mcp__wsp__", "")
                    tel["mcp_calls"] += 1
                    tel["mcp_tool_counts"][short] = tel["mcp_tool_counts"].get(short, 0) + 1
                    err = item.get("error")
                    res_obj = item.get("result")
                    is_res_err = isinstance(res_obj, dict) and bool(res_obj.get("isError"))
                    succeeded = (err is None) and not is_res_err and (item.get("status") in ("completed", "succeeded", None))
                    if succeeded:
                        tel["verified_mcp_calls"] += 1
                        tel["verified_mcp_tool_counts"][short] = tel["verified_mcp_tool_counts"].get(short, 0) + 1
    return tel


def warmup_codex_oauth() -> None:
    log("Running 1-turn Codex OAuth warmup probe as wbuser (stdin-dash mode)...")
    for attempt in (1, 2):
        r = run_as_wbuser(
            [
                "codex", "exec", "--model", "gpt-6-astra", "--json", "--skip-git-repo-check",
                "-c", "model_providers.openai.supports_websockets=false",
                "-c", "shell_environment_policy.inherit=all",
                "--dangerously-bypass-approvals-and-sandbox",
                "-",
            ],
            {"WB_AGENT_VENV": "/opt/wb-agent-venv-raw"},
            timeout=60,
            stdin_text="Reply OK",
        )
        log(f"Codex warmup attempt={attempt} rc={r['rc']} stdout_lines={len(r['stdout'].splitlines())} stderr_len={len(r['stderr'])} stderr={r['stderr']!r}")
        if r["rc"] == 0:
            break
    extra_err = [ln for ln in r["stderr"].splitlines() if ln.strip() and ln.strip() != "Reading additional input from stdin..."]
    if extra_err:
        raise RuntimeError(f"Codex emitted unexpected stderr lines (would trigger transcript_malformed): {extra_err!r}")
    if r["rc"] != 0:
        raise RuntimeError(f"Codex OAuth warmup failed with rc={r['rc']}")


def prebuild_one(tid: str) -> None:
    log(f"Prebuilding {tid} (seed=0) on GPU...")
    t0 = time.time()
    r = run_as_wbuser(
        ["python3", "-m", "weightbench.runner", "build", "--task", tid, "--seed", "0"],
        {"WB_AGENT_VENV": "/opt/wb-agent-venv-raw", "WB_SANDBOX": "linux"},
        timeout=2400,
    )
    log(f"Prebuild {tid} finished rc={r['rc']} in {time.time() - t0:.1f}s")
    if r["rc"] != 0:
        log(f"Prebuild stderr tail: {r['stderr'][-1000:]}")
        raise RuntimeError(f"Prebuild failed for {tid}")


def copy_run_artifacts(rdir: Path) -> None:
    dst = OUT_RUNS_DIR / rdir.name
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for fn in ("result.json", "audit.json", "transcript.jsonl", "egress.jsonl", "manifest.json", "verify.json", "prompt.md"):
        src = rdir / fn
        if src.is_file():
            shutil.copy2(src, dst / fn)
    trace_src = rdir / "trace"
    if trace_src.is_dir():
        shutil.copytree(trace_src, dst / "trace")


def run_episode(cfg: Dict[str, Any]) -> Dict[str, Any]:
    task_id = cfg["task_id"]
    arm = cfg["arm"]
    model = cfg["model"]
    seed = int(cfg["seed"])
    sample = int(cfg["sample"])
    max_turns = int(cfg["max_turns"])

    agent_venv = "/opt/wb-agent-venv-stdlib" if arm in ("sdk", "stdlib", "sdk_turnkey", "cli", "mcp", "mcp_matched") else "/opt/wb-agent-venv-raw"
    model_tag = f"{model}__{arm}"
    safe_tag = model_tag.replace("/", "_").replace(":", "_")
    runs_dir = Path("/srv/weightbench/runs")

    agent_cmd = f"/opt/wb-wrappers/run_codex_arm.sh {arm} {model} {{prompt_file}}"
    allow_hosts = [
        "api.openai.com",
        "*.openai.com",
        "chatgpt.com",
        "auth.openai.com",
        "ab.chatgpt.com",
        "*.chatgpt.com",
        "*.oaiusercontent.com",
    ]
    cmd = [
        "python3", "-m", "weightbench.runner", "run",
        "--task", task_id,
        "--seed", str(seed),
        "--sample", str(sample),
        "--max-turns", str(max_turns),
        "--agent", "cmd",
        "--model", model_tag,
        "--agent-cmd", agent_cmd,
        "--agent-transcript-format", "codex-json",
        "--allow-host", ",".join(allow_hosts),
        "--agent-home", ".codex",
    ]

    log(f"Starting episode: {task_id} | {model} | {arm} | r{sample}")
    t0 = time.time()
    rem_budget = max(120, int(SOFT_DEADLINE_S - (time.time() - START_TIME)))
    ep_timeout = min(int(cfg["timeout_s"]), rem_budget)
    run_res = run_as_wbuser(
        cmd,
        {"WB_AGENT_VENV": agent_venv, "WB_SANDBOX": "linux"},
        timeout=ep_timeout,
    )
    wall_s = round(time.time() - t0, 2)

    cands = [
        p for p in runs_dir.glob(f"{task_id}__*__s{seed}__r{sample}*")
        if p.is_dir() and f"cmd-{safe_tag}__" in p.name
    ]
    rdir = sorted(cands, key=lambda p: p.stat().st_mtime)[-1] if cands else None

    out: Dict[str, Any] = {
        "cfg": cfg,
        "wall_s": wall_s,
        "rc": run_res["rc"],
        "stderr_tail": run_res["stderr"][-2000:],
        "stdout_tail": run_res["stdout"][-2000:],
    }
    if rdir is not None:
        out["run_dir"] = str(rdir)
        if (rdir / "result.json").exists():
            out["result"] = json.loads((rdir / "result.json").read_text())
        if (rdir / "audit.json").exists():
            out["audit"] = json.loads((rdir / "audit.json").read_text())
        out["telemetry"] = parse_transcript_telemetry(rdir / "transcript.jsonl")
        ver = run_as_wbuser(
            ["python3", "-m", "weightbench.verify", str(rdir), "--json"],
            {"WB_AGENT_VENV": agent_venv},
            timeout=120,
        )
        out["verify_rc"] = ver["rc"]
        try:
            out["verify"] = json.loads(ver["stdout"])
        except Exception:
            out["verify_raw"] = ver["stdout"][-1000:]
        (rdir / "verify.json").write_text(json.dumps(out.get("verify", {}), indent=2))
        copy_run_artifacts(rdir)

    res = out.get("result") or {}
    aud = out.get("audit") or {}
    ver_ok = (out.get("verify") or {}).get("ok")
    log(
        f"Finished {task_id} {arm} r{sample}: rc={out['rc']} wall={wall_s:.1f}s "
        f"s_wb={res.get('s_wb')} quar={aud.get('quarantined')} flags={aud.get('flags')} verify_ok={ver_ok}"
    )
    return out


def main() -> None:
    global SOFT_DEADLINE_S, OUT_JSON
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard", choices=["A", "B", "loop1", "all"], default="all")
    ap.add_argument("--soft-deadline", type=int, default=6600)
    args = ap.parse_args()

    SOFT_DEADLINE_S = args.soft_deadline
    if args.shard == "A":
        jobs = JOBS_SHARD_A
        OUT_JSON = OUT_DIR / "aws_astra_shardA_out.json"
    elif args.shard == "B":
        jobs = JOBS_SHARD_B
        OUT_JSON = OUT_DIR / "aws_astra_shardB_out.json"
    elif args.shard == "loop1":
        jobs = [JOBS[-1]]
        OUT_JSON = OUT_DIR / "aws_astra_loop1_out.json"
    else:
        jobs = JOBS
        OUT_JSON = OUT_DIR / "aws_astra_loop6_out.json"

    log(f"Running shard={args.shard} ({len(jobs)} episodes), soft_deadline={SOFT_DEADLINE_S}s")
    setup_environment()
    warmup_codex_oauth()

    prebuilt: set[str] = set()
    results: List[Dict[str, Any]] = []
    for cfg in jobs:
        elapsed = time.time() - START_TIME
        if elapsed > SOFT_DEADLINE_S - 240:
            log(f"Approaching soft deadline ({elapsed:.0f}s >= {SOFT_DEADLINE_S - 240}s); stopping cleanly to preserve /output.")
            break
        tid = cfg["task_id"]
        if tid not in prebuilt:
            prebuild_one(tid)
            prebuilt.add(tid)
        rec = run_episode(cfg)
        results.append(rec)
        OUT_JSON.write_text(json.dumps(results, indent=2))

    log(f"Shard {args.shard} complete ({len(results)}/{len(jobs)}). Saved {OUT_JSON}.")


if __name__ == "__main__":
    main()
