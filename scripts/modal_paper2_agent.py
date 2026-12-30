"""Modal-first 5-arm WeightBench agent runner for Paper 2 (`wsp_stdlib` Interface Study).

Compares five strictly controlled arms on 100% unmodified WeightBench
(`bubblewrap` + `agent_guard` + `weightbench.verify`):
  - Arm 0 (`raw`):   Raw coding agent, base venv (no `wsp_stdlib`, no guide).
  - Arm 1 (`hints`): Length-matched conceptual math primer, base venv.
  - Arm 2 (`sdk`):   `import wsp_stdlib` Python SDK + length-matched API guide.
  - Arm 3 (`cli`):   `wsp <subcommand>` Unix CLI on PATH + length-matched CLI guide.
  - Arm 4 (`mcp`):   Compact 9-tool pure-stdlib stdio MCP server + concise guide.

Reuses prebuilt task artifacts in `/vol/wb_option2_artifacts` and stores all
Paper 2 runs cleanly in `/vol/wb_paper2_runs`.

NOTE: Parsed locally by Modal under Python 3.9+ -- keep top-level annotations
Python 3.9 compatible (`from __future__ import annotations`).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List

import modal

REPO_ROOT = Path(__file__).resolve().parents[1]
WEIGHTBENCH_DIR = Path(
    os.environ.get("WEIGHTBENCH_DIR", str(REPO_ROOT.parent / "weightbench"))
).resolve()

APP_NAME = "wsp-stdlib-paper2"
app = modal.App(APP_NAME)
vol = modal.Volume.from_name("reap-wsp-vol", create_if_missing=True)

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

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install(
        "bubblewrap",
        "ca-certificates",
        "curl",
        "git",
        "gnupg",
        "procps",
    )
    .run_commands(
        "curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get install -y nodejs && rm -rf /var/lib/apt/lists/*",
        "useradd -m -u 1000 -s /bin/bash wbuser",
        "mkdir -p /srv/weightbench /opt/wb-wrappers /opt/wb-cli-bin /home/wbuser/.claude /home/wbuser/.config/claude /home/wbuser/.codex",
        # Pre-seed valid JSON config so Claude CLI never emits a missing-.claude.json banner before stream-json
        "printf '{}\\n' > /home/wbuser/.claude.json",
        "npm install -g @anthropic-ai/claude-code @openai/codex",
        "python3 -m venv /opt/wb-agent-venv-raw",
        "/opt/wb-agent-venv-raw/bin/pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.15.0",
        "/opt/wb-agent-venv-raw/bin/pip install --no-cache-dir numpy==2.5.4 scipy==1.18.1 safetensors==0.8.0",
        "cp -a /opt/wb-agent-venv-raw /opt/wb-agent-venv-stdlib",
        "sed -i 's|/opt/wb-agent-venv-raw|/opt/wb-agent-venv-stdlib|g' /opt/wb-agent-venv-stdlib/bin/* /opt/wb-agent-venv-stdlib/pyvenv.cfg || true",
    )
    .pip_install(*HARNESS_PACKAGES)
    .add_local_dir(
        str(WEIGHTBENCH_DIR / "weightbench"),
        remote_path="/srv/weightbench/weightbench",
        ignore=["__pycache__", "*.pyc"],
        copy=True,
    )
    .add_local_dir(
        str(WEIGHTBENCH_DIR / "configs"),
        remote_path="/srv/weightbench/configs",
        copy=True,
    )
    .add_local_file(
        str(WEIGHTBENCH_DIR / "pyproject.toml"),
        remote_path="/srv/weightbench/pyproject.toml",
        copy=True,
    )
    .add_local_file(
        str(WEIGHTBENCH_DIR / "LICENSE"),
        remote_path="/srv/weightbench/LICENSE",
        copy=True,
    )
    .add_local_dir(
        str(REPO_ROOT / "src" / "wsp_toolkit"),
        remote_path="/opt/wb-agent-venv-stdlib/lib/python3.12/site-packages/wsp_toolkit",
        ignore=["__pycache__", "*.pyc"],
        copy=True,
    )
    .add_local_dir(
        str(REPO_ROOT / "scripts" / "wb_wrappers"),
        remote_path="/opt/wb-wrappers",
        ignore=["__pycache__", "*.pyc"],
        copy=True,
    )
    .run_commands(
        "pip install --no-cache-dir --no-deps -e /srv/weightbench",
        "python3 -c \"from pathlib import Path; from weightbench.harness import sandbox; sandbox.ensure_guard_pth(Path('/opt/wb-agent-venv-raw')); sandbox.ensure_guard_pth(Path('/opt/wb-agent-venv-stdlib'))\"",
        # Export all matched prompt guides cleanly into /opt/wb-wrappers
        "/opt/wb-agent-venv-stdlib/bin/python -c \"import wsp_toolkit, pathlib; p = pathlib.Path('/opt/wb-wrappers'); "
        "(p / 'hints.md').write_text(wsp_toolkit.HINTS_ONLY_GUIDE); "
        "(p / 'sdk.md').write_text(wsp_toolkit.WSP_STDLIB_GUIDE); "
        "(p / 'sdk_turnkey.md').write_text(wsp_toolkit.WSP_SDK_TURNKEY_GUIDE); "
        "(p / 'cli.md').write_text(wsp_toolkit.WSP_CLI_GUIDE); "
        "(p / 'mcp.md').write_text(wsp_toolkit.WSP_MCP_GUIDE); "
        "(p / 'mcp_matched.md').write_text(wsp_toolkit.WSP_MCP_MATCHED_GUIDE)\"",
        # Install `wsp` executable ONLY under /opt/wb-cli-bin (on PATH strictly for the `cli` arm)
        "cp /opt/wb-wrappers/wsp /opt/wb-cli-bin/wsp && chmod 755 /opt/wb-cli-bin/wsp",
        "printf 'if [ -n \"${WB_AGENT_VENV:-}\" ] && [ -d \"${WB_AGENT_VENV}/bin\" ]; then export PATH=\"${WB_AGENT_VENV}/bin:$PATH\"; fi\\nif [ \"${WB_CLI_ENABLED:-0}\" = \"1\" ]; then export PATH=\"/opt/wb-cli-bin:$PATH\"; fi\\n' > /etc/profile.d/wb_cli_path.sh && chmod 644 /etc/profile.d/wb_cli_path.sh",
        "chmod 755 /opt/wb-wrappers/run_claude_arm.sh /opt/wb-wrappers/run_codex_arm.sh /opt/wb-wrappers/wsp",
        "chmod 644 /opt/wb-wrappers/wsp_mcp.json /opt/wb-wrappers/*.md",
        "chown -R wbuser:wbuser /srv/weightbench /home/wbuser",
    )
    .env({
        "HF_HOME": "/vol/hf_cache",
        "WB_TR02_BATCH": "24",
        "WB_TORCH_THREADS": "4",
        "TOKENIZERS_PARALLELISM": "false",
    })
)

_SECRETS = [
    modal.Secret.from_name("wsp-api-keys"),
    modal.Secret.from_name("hf-token"),
    modal.Secret.from_name("codex-auth"),
]


def _setup_vol_symlinks() -> None:
    """Bind /srv/weightbench/artifacts -> /vol/wb_option2_artifacts and runs -> /vol/wb_paper2_runs."""
    import shutil
    import subprocess

    for sub, vol_sub in [("artifacts", "wb_option2_artifacts"), ("runs", "wb_paper2_runs")]:
        target = Path("/vol") / vol_sub
        target.mkdir(parents=True, exist_ok=True)
        link = Path("/srv/weightbench") / sub
        if link.is_symlink():
            if link.resolve() != target:
                link.unlink()
                link.symlink_to(target)
        elif link.exists():
            shutil.rmtree(link)
            link.symlink_to(target)
        else:
            link.symlink_to(target)

    # Guarantee valid .claude.json exists for wbuser (eliminates startup banner -> transcript_malformed)
    cj = Path("/home/wbuser/.claude.json")
    if not cj.exists() or not cj.read_text().strip():
        cj.write_text("{}\n")
    Path("/home/wbuser/.claude").mkdir(parents=True, exist_ok=True)
    Path("/home/wbuser/.config/claude").mkdir(parents=True, exist_ok=True)
    codex_dir = Path("/home/wbuser/.codex")
    codex_dir.mkdir(parents=True, exist_ok=True)
    codex_auth_json = os.environ.get("CODEX_AUTH_JSON", "").strip()
    if codex_auth_json:
        auth_file = codex_dir / "auth.json"
        auth_file.write_text(codex_auth_json)
        os.chmod(auth_file, 0o600)

    subprocess.run(["chown", "-h", "wbuser:wbuser", "/srv/weightbench/artifacts", "/srv/weightbench/runs"], check=True)
    subprocess.run(["chown", "-R", "wbuser:wbuser", "/home/wbuser/.claude", "/home/wbuser/.config", "/home/wbuser/.codex", str(cj)], check=True)
    subprocess.run(["chown", "wbuser:wbuser", "/vol/wb_option2_artifacts", "/vol/wb_paper2_runs"], check=True)
    if Path("/vol/hf_cache").exists():
        subprocess.run(["chmod", "-R", "a+rwX", "/vol/hf_cache"], check=False)


def _run_as_wbuser(cmd: List[str], extra_env: Dict[str, str], timeout: int = 3600) -> Dict[str, Any]:
    import pwd
    import subprocess

    pw = pwd.getpwnam("wbuser")
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env["HF_DATASETS_CACHE"] = "/tmp/wb_hf_datasets"
    env["WB_TR02_BATCH"] = "60"
    env.update(extra_env)
    env["HOME"] = pw.pw_dir
    env["USER"] = "wbuser"
    env["LOGNAME"] = "wbuser"
    env["PATH"] = f"/usr/local/bin:/usr/bin:/bin:{env.get('PATH', '')}"

    def _drop_privs() -> None:
        os.setgid(pw.pw_gid)
        os.setuid(pw.pw_uid)

    r = subprocess.run(
        cmd,
        cwd="/srv/weightbench",
        env=env,
        preexec_fn=_drop_privs,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return {"rc": r.returncode, "stdout": r.stdout, "stderr": r.stderr}


def _parse_transcript_telemetry(transcript_path: Path) -> Dict[str, Any]:
    """Extract raw and tool_result-verified SDK/CLI/MCP calls and token usage.

    Supports both Claude Code `stream-json` transcripts (joining `tool_use.id`
    with matching `tool_result` blocks where `is_error != true`) and Codex
    `exec --json` transcripts (`command_execution`, `file_change`, `mcp_tool_call`,
    `turn.completed`).
    """
    tel: Dict[str, Any] = {
        "sdk_import_calls": 0,
        "sdk_fn_counts": {},
        "cli_calls": 0,
        "cli_subcmd_counts": {},
        "mcp_calls": 0,
        "mcp_tool_counts": {},
        "verified_sdk_calls": 0,
        "verified_cli_calls": 0,
        "verified_cli_subcmd_counts": {},
        "verified_mcp_calls": 0,
        "verified_mcp_tool_counts": {},
        "bash_calls": 0,
        "total_tool_calls": 0,
        "down_proj_code_mentions": 0,
        "up_proj_code_mentions": 0,
        "input_tokens": 0,
        "cache_read_tokens": 0,
        "cache_creation_tokens": 0,
        "output_tokens": 0,
        "cost_usd": None,
        "num_turns": None,
        "non_json_lines": 0,
        "rate_limit_hit": False,
        "auth_error_hit": False,
    }
    if not transcript_path.is_file():
        return tel

    cli_rx = re.compile(
        r"(?:^|[\s;&|('\"])(?:wsp|python3?\s+-m\s+(?:wsp_toolkit|wsp_stdlib)\.cli)\s+(--help|-h|inspect|forensics|rank-layers|rank1-steer|head-patch|crown-prune|migrate-outliers|obs-prune|check-patch)\b"
    )
    sdk_fn_rx = re.compile(r"\b(?:wsp|wsp_toolkit|wsp_stdlib)\.([a-zA-Z_][a-zA-Z0-9_]*)")
    sdk_imp_rx = re.compile(r"\b(?:import\s+(?:wsp_toolkit|wsp_stdlib)|from\s+(?:wsp_toolkit|wsp_stdlib)\s+import)\b")
    py_run_rx = re.compile(r"\bpython3?\b[^\n;&|]*\b([A-Za-z0-9_./-]+\.py)\b")
    rl_rx = re.compile(
        r"(insufficient_quota|exceeded your current quota|rate_limit_exceeded|usage_limit_reached|hit your usage limit|usage limit|too many requests|status\s*429|\"code\"\s*:\s*\"rate_limit)",
        re.IGNORECASE,
    )
    auth_rx = re.compile(
        r"(invalid_api_key|incorrect api key|authentication_error|401 unauthorized)",
        re.IGNORECASE,
    )

    # Track Claude tool_use blocks by id so we can join with tool_result blocks
    pending_tools: Dict[str, Dict[str, Any]] = {}
    # Track script filenames written/edited with `import wsp_stdlib`
    sdk_scripts: set[str] = set()
    codex_turns = 0

    def _is_sdk_script_exec(cmd_str: str) -> bool:
        if sdk_imp_rx.search(cmd_str):
            return True
        for m in py_run_rx.finditer(cmd_str):
            sp = m.group(1)
            if sp in sdk_scripts or Path(sp).name in sdk_scripts:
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
        etype = ev.get("type")
        if etype in ("error", "turn.failed"):
            raw_ev = json.dumps(ev)
            if rl_rx.search(raw_ev):
                tel["rate_limit_hit"] = True
            if auth_rx.search(raw_ev):
                tel["auth_error_hit"] = True

        # --- Claude Code stream-json ---
        if etype == "result":
            if ev.get("total_cost_usd") is not None:
                tel["cost_usd"] = float(ev["total_cost_usd"])
            if ev.get("num_turns") is not None:
                tel["num_turns"] = int(ev["num_turns"])
            usage = ev.get("usage") or {}
            if isinstance(usage, dict):
                tel["input_tokens"] = int(usage.get("input_tokens") or 0)
                tel["cache_read_tokens"] = int(usage.get("cache_read_input_tokens") or 0)
                tel["cache_creation_tokens"] = int(usage.get("cache_creation_input_tokens") or 0)
                tel["output_tokens"] = int(usage.get("output_tokens") or 0)
        elif etype == "assistant":
            msg = ev.get("message") or {}
            content = msg.get("content") or []
            if not isinstance(content, list):
                continue
            for item in content:
                if not isinstance(item, dict) or item.get("type") != "tool_use":
                    continue
                tel["total_tool_calls"] += 1
                tid = str(item.get("id") or "")
                tname = str(item.get("name") or "")
                tinp = item.get("input") or {}
                rec: Dict[str, Any] = {
                    "is_mcp": False,
                    "mcp_short": "",
                    "cli_nonhelp_subs": [],
                    "is_sdk_exec": False,
                }
                if tname.startswith("mcp__wsp__") or tname.startswith("wsp_"):
                    short = tname.replace("mcp__wsp__", "")
                    tel["mcp_calls"] += 1
                    tel["mcp_tool_counts"][short] = tel["mcp_tool_counts"].get(short, 0) + 1
                    rec["is_mcp"] = True
                    rec["mcp_short"] = short
                if tname == "Bash":
                    tel["bash_calls"] += 1
                code_blobs = []
                if isinstance(tinp, dict):
                    for key in ("command", "content", "new_string"):
                        val = tinp.get(key)
                        if isinstance(val, str):
                            code_blobs.append(val)
                    # Record written/edited python scripts that import wsp_stdlib
                    if tname in ("Write", "Edit", "MultiEdit"):
                        fpath = str(tinp.get("file_path") or "")
                        fbody = "\n".join(
                            str(tinp.get(k) or "") for k in ("content", "new_string")
                        )
                        if fpath and sdk_imp_rx.search(fbody):
                            sdk_scripts.add(fpath)
                            sdk_scripts.add(Path(fpath).name)
                blob = "\n".join(code_blobs)
                if blob:
                    if sdk_imp_rx.search(blob):
                        tel["sdk_import_calls"] += 1
                    for fn in sdk_fn_rx.findall(blob):
                        tel["sdk_fn_counts"][fn] = tel["sdk_fn_counts"].get(fn, 0) + 1
                    for sub in cli_rx.findall(blob):
                        tel["cli_calls"] += 1
                        tel["cli_subcmd_counts"][sub] = tel["cli_subcmd_counts"].get(sub, 0) + 1
                    tel["down_proj_code_mentions"] += len(re.findall(r"\bdown_proj\b", blob))
                    tel["up_proj_code_mentions"] += len(re.findall(r"\bup_proj\b", blob))
                if tname == "Bash" and isinstance(tinp, dict):
                    cmd_str = str(tinp.get("command") or "")
                    nonhelp = [sub for sub in cli_rx.findall(cmd_str) if sub not in ("--help", "-h")]
                    if nonhelp:
                        rec["cli_nonhelp_subs"] = nonhelp
                    if _is_sdk_script_exec(cmd_str):
                        rec["is_sdk_exec"] = True
                if tid:
                    pending_tools[tid] = rec
        elif etype == "user":
            msg = ev.get("message") or {}
            content = msg.get("content") or []
            if not isinstance(content, list):
                continue
            for item in content:
                if not isinstance(item, dict) or item.get("type") != "tool_result":
                    continue
                tid = str(item.get("tool_use_id") or "")
                rec = pending_tools.get(tid)
                if rec is None:
                    continue
                if item.get("is_error") is True:
                    continue
                if rec["is_mcp"]:
                    tel["verified_mcp_calls"] += 1
                    sh = rec["mcp_short"]
                    tel["verified_mcp_tool_counts"][sh] = tel["verified_mcp_tool_counts"].get(sh, 0) + 1
                if rec["cli_nonhelp_subs"]:
                    for sub in rec["cli_nonhelp_subs"]:
                        tel["verified_cli_calls"] += 1
                        tel["verified_cli_subcmd_counts"][sub] = tel["verified_cli_subcmd_counts"].get(sub, 0) + 1
                if rec["is_sdk_exec"]:
                    tel["verified_sdk_calls"] += 1

        # --- Codex exec --json ---
        elif etype == "turn.completed":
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
                # Also detect heredoc/cat writing a python script with wsp_stdlib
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


def _execute_agent_job(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Run one controlled WeightBench agent job (raw / hints / sdk / cli / mcp) and verify ledger."""
    import time

    vol.reload()
    _setup_vol_symlinks()
    t0 = time.time()
    task_id = cfg["task_id"]
    arm = cfg["arm"]  # "raw" | "hints" | "sdk" | "cli" | "mcp"
    cli = cfg.get("cli", "claude")
    model = cfg["model"]
    seed = int(cfg.get("seed", 0))
    sample = int(cfg.get("sample", 0))
    max_turns = int(cfg.get("max_turns", 80))

    agent_venv = "/opt/wb-agent-venv-stdlib" if arm in ("sdk", "stdlib", "sdk_turnkey", "cli", "mcp", "mcp_matched") else "/opt/wb-agent-venv-raw"
    model_tag = f"{model}__{arm}"
    safe_tag = model_tag.replace("/", "_").replace(":", "_")
    runs_dir = Path("/vol/wb_paper2_runs")
    exact_prefix = f"{task_id}__cmd-{safe_tag}__s{seed}__r{sample}"

    def _find_my_run_dir() -> Path | None:
        cands = [
            p for p in runs_dir.glob(f"{task_id}__*__s{seed}__r{sample}*")
            if p.is_dir() and f"cmd-{safe_tag}__" in p.name
        ]
        if not cands:
            exact = runs_dir / exact_prefix
            if exact.is_dir():
                cands = [exact]
        return sorted(cands, key=lambda p: p.stat().st_mtime)[-1] if cands else None

    existing = _find_my_run_dir()
    if existing is not None and (existing / "result.json").exists() and not cfg.get("force", False):
        out_cached: Dict[str, Any] = {
            "cfg": cfg,
            "wall_s": 0.0,
            "rc": 0,
            "cached": True,
            "run_dir": str(existing),
            "result": json.loads((existing / "result.json").read_text()),
        }
        if (existing / "audit.json").exists():
            out_cached["audit"] = json.loads((existing / "audit.json").read_text())
        out_cached["telemetry"] = _parse_transcript_telemetry(existing / "transcript.jsonl")
        ver = _run_as_wbuser(
            ["python3", "-m", "weightbench.verify", str(existing), "--json"],
            {"WB_AGENT_VENV": agent_venv},
            timeout=120,
        )
        out_cached["verify_rc"] = ver["rc"]
        try:
            out_cached["verify"] = json.loads(ver["stdout"])
        except Exception:
            out_cached["verify_raw"] = ver["stdout"][-1000:]
        return out_cached

    if cli == "claude":
        agent_cmd = f"/opt/wb-wrappers/run_claude_arm.sh {arm} {model} {{prompt_file}} {{max_turns}}"
        transcript_fmt = "claude-stream-json"
        allow_hosts = ["api.anthropic.com"]
        home_state = [".claude", ".claude.json", ".config/claude"]
    elif cli == "codex":
        agent_cmd = f"/opt/wb-wrappers/run_codex_arm.sh {arm} {model} {{prompt_file}}"
        transcript_fmt = "codex-json"
        allow_hosts = [
            "api.openai.com",
            "*.openai.com",
            "chatgpt.com",
            "auth.openai.com",
            "ab.chatgpt.com",
            "*.chatgpt.com",
            "*.oaiusercontent.com",
        ]
        home_state = [".codex"]
    else:
        raise ValueError(f"Unsupported cli: {cli!r}")

    cmd = [
        "python3", "-m", "weightbench.runner", "run",
        "--task", task_id,
        "--seed", str(seed),
        "--sample", str(sample),
        "--max-turns", str(max_turns),
        "--agent", "cmd",
        "--model", model_tag,
        "--agent-cmd", agent_cmd,
        "--agent-transcript-format", transcript_fmt,
    ]
    if allow_hosts:
        cmd += ["--allow-host", ",".join(allow_hosts)]
    if home_state:
        cmd += ["--agent-home", ",".join(home_state)]

    run_res = _run_as_wbuser(
        cmd,
        {"WB_AGENT_VENV": agent_venv, "WB_SANDBOX": "linux"},
        timeout=int(cfg.get("timeout_s", 2400)),
    )

    rdir = _find_my_run_dir()
    out: Dict[str, Any] = {
        "cfg": cfg,
        "wall_s": round(time.time() - t0, 2),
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
        out["telemetry"] = _parse_transcript_telemetry(rdir / "transcript.jsonl")
        ver = _run_as_wbuser(
            ["python3", "-m", "weightbench.verify", str(rdir), "--json"],
            {"WB_AGENT_VENV": agent_venv},
            timeout=120,
        )
        out["verify_rc"] = ver["rc"]
        try:
            out["verify"] = json.loads(ver["stdout"])
        except Exception:
            out["verify_raw"] = ver["stdout"][-1000:]

    vol.commit()
    return out


@app.function(
    image=image,
    volumes={"/vol": vol},
    secrets=_SECRETS,
    cpu=4.0,
    memory=16384,
    max_containers=8,
    timeout=4200,
    scaledown_window=15,
)
def prebuild_task_cpu(task_id: str, seed: int = 0) -> str:
    vol.reload()
    _setup_vol_symlinks()
    r = _run_as_wbuser(
        ["python3", "-m", "weightbench.runner", "build", "--task", task_id, "--seed", str(seed)],
        {"WB_AGENT_VENV": "/opt/wb-agent-venv-raw", "WB_SANDBOX": "linux"},
        timeout=3600,
    )
    vol.commit()
    return json.dumps({"task_id": task_id, "seed": seed, "rc": r["rc"], "stdout": r["stdout"][-1000:], "stderr": r["stderr"][-1000:]})


@app.function(
    image=image,
    gpu=["L40S", "A100-80GB", "A100-40GB"],
    volumes={"/vol": vol},
    secrets=_SECRETS,
    cpu=4.0,
    memory=24576,
    max_containers=10,
    timeout=4800,
    scaledown_window=15,
)
def prebuild_task_gpu(task_id: str, seed: int = 0) -> str:
    vol.reload()
    _setup_vol_symlinks()
    r = _run_as_wbuser(
        ["python3", "-m", "weightbench.runner", "build", "--task", task_id, "--seed", str(seed)],
        {"WB_AGENT_VENV": "/opt/wb-agent-venv-raw", "WB_SANDBOX": "linux"},
        timeout=4200,
    )
    vol.commit()
    return json.dumps({"task_id": task_id, "seed": seed, "rc": r["rc"], "stdout": r["stdout"][-1000:], "stderr": r["stderr"][-1000:]})


@app.function(
    image=image,
    volumes={"/vol": vol},
    secrets=_SECRETS,
    cpu=4.0,
    memory=16384,
    max_containers=60,
    timeout=3600,
    scaledown_window=15,
)
def run_agent_cpu(cfg_json: str) -> str:
    return json.dumps(_execute_agent_job(json.loads(cfg_json)), indent=2)


@app.function(
    image=image,
    gpu=["L40S", "A100-80GB", "A100-40GB"],
    volumes={"/vol": vol},
    secrets=_SECRETS,
    cpu=4.0,
    memory=24576,
    max_containers=10,
    timeout=3600,
    scaledown_window=15,
)
def run_agent_gpu(cfg_json: str) -> str:
    return json.dumps(_execute_agent_job(json.loads(cfg_json)), indent=2)


@app.function(
    image=image,
    volumes={"/vol": vol},
    secrets=_SECRETS,
    cpu=1.0,
    memory=4096,
    timeout=7200,
    scaledown_window=15,
)
def orchestrate_prebuild(jobs_json: str, vol_out_rel: str = "") -> str:
    """Disconnect-proof remote prebuild orchestrator."""
    jobs = json.loads(jobs_json)
    handles = []
    for j in jobs:
        fn = prebuild_task_cpu if j.get("worker", "cpu") == "cpu" else prebuild_task_gpu
        handles.append((j["task_id"], int(j.get("seed", 0)), fn.spawn(j["task_id"], int(j.get("seed", 0)))))
    results = []
    for tid, seed, h in handles:
        try:
            results.append(json.loads(h.get()))
        except Exception as exc:
            results.append({"task_id": tid, "seed": seed, "rc": -1, "error": repr(exc)})
    txt = json.dumps({"prebuild_results": results}, indent=2)
    if vol_out_rel:
        out_p = Path("/vol") / vol_out_rel.lstrip("/")
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(txt)
        vol.commit()
    return txt


@app.function(
    image=image,
    volumes={"/vol": vol},
    secrets=_SECRETS,
    cpu=1.0,
    memory=4096,
    timeout=7200,
    scaledown_window=15,
)
def orchestrate_batch(jobs_json: str, vol_out_rel: str = "") -> str:
    """Disconnect- and preemption-proof remote orchestrator for Paper 2 5-arm runs."""
    import hashlib

    vol.reload()
    jobs = json.loads(jobs_json)
    bhash = hashlib.sha256(jobs_json.encode()).hexdigest()[:12]
    calls_path = Path("/vol/wb_paper2_batches") / f"_calls_{bhash}.json"
    calls_path.parent.mkdir(parents=True, exist_ok=True)

    handles = []
    if calls_path.exists():
        saved_ids = json.loads(calls_path.read_text())
        print(f"[P2 ORCH] Re-attaching to {len(saved_ids)} calls ({calls_path.name})", flush=True)
        for idx, j in enumerate(jobs):
            handles.append((idx, j, modal.FunctionCall.from_id(saved_ids[idx])))
    else:
        call_ids = []
        for idx, j in enumerate(jobs):
            fn = run_agent_cpu if j.get("worker", "cpu") == "cpu" else run_agent_gpu
            h = fn.spawn(json.dumps(j))
            handles.append((idx, j, h))
            call_ids.append(h.object_id)
        tmp_c = calls_path.with_suffix(".tmp")
        tmp_c.write_text(json.dumps(call_ids))
        tmp_c.replace(calls_path)
        vol.commit()

    results: List[Dict[str, Any]] = []
    for idx, j, h in handles:
        try:
            r = json.loads(h.get())
        except Exception as exc:
            r = {"cfg": j, "rc": -1, "error": repr(exc)}
        results.append(r)
        res = r.get("result") or {}
        aud = r.get("audit") or {}
        tel = r.get("telemetry") or {}
        print(
            f"[P2 {idx+1}/{len(handles)}] {j['task_id']} {j['model']} {j['arm']} r{j.get('sample',0)} -> "
            f"s_wb={res.get('s_wb')} quar={aud.get('quarantined')} flags={aud.get('flags')} "
            f"sdk={tel.get('sdk_import_calls')} cli={tel.get('cli_calls')} mcp={tel.get('mcp_calls')} "
            f"cost=${tel.get('cost_usd')} verify={r.get('verify_rc')==0}",
            flush=True,
        )
        if vol_out_rel:
            out_p = Path("/vol") / vol_out_rel.lstrip("/")
            out_p.parent.mkdir(parents=True, exist_ok=True)
            tmp_p = out_p.with_suffix(".tmp")
            tmp_p.write_text(json.dumps({"results": results}, indent=2))
            tmp_p.replace(out_p)
            vol.commit()

    return json.dumps({"results": results}, indent=2)


@app.function(
    image=image,
    volumes={"/vol": vol},
    cpu=2.0,
    memory=4096,
    timeout=600,
    scaledown_window=15,
)
def collect_paper2_summary(vol_out_rel: str = "wb_paper2_batches/paper2_master_summary.json") -> str:
    """Aggregate every verified run in /vol/wb_paper2_runs with full SDK/CLI/MCP telemetry."""
    vol.reload()
    _setup_vol_symlinks()
    runs_root = Path("/vol/wb_paper2_runs")
    rows: List[Dict[str, Any]] = []

    if runs_root.is_dir():
        for rdir in sorted(runs_root.iterdir()):
            if not rdir.is_dir() or not (rdir / "result.json").exists():
                continue
            res = json.loads((rdir / "result.json").read_text())
            aud = json.loads((rdir / "audit.json").read_text()) if (rdir / "audit.json").exists() else {}
            tel = _parse_transcript_telemetry(rdir / "transcript.jsonl")
            mtag = str(res.get("model") or "")
            if "__" in mtag:
                base_model, arm = mtag.rsplit("__", 1)
            else:
                base_model, arm = mtag, "unknown"
            agent_venv = "/opt/wb-agent-venv-stdlib" if arm in ("sdk", "stdlib", "sdk_turnkey", "cli", "mcp", "mcp_matched") else "/opt/wb-agent-venv-raw"
            ver = _run_as_wbuser(
                ["python3", "-m", "weightbench.verify", str(rdir), "--json"],
                {"WB_AGENT_VENV": agent_venv},
                timeout=120,
            )
            verify_ok = ver["rc"] == 0
            quar = bool(aud.get("quarantined"))
            s_wb_raw = float(res.get("s_wb") or 0.0)
            rows.append({
                "run_id": rdir.name,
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
            })

    summary = {"n_runs": len(rows), "runs": rows}
    txt = json.dumps(summary, indent=2)
    out_p = Path("/vol") / vol_out_rel.lstrip("/")
    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(txt)
    vol.commit()
    return txt


@app.function(
    image=image,
    volumes={"/vol": vol},
    secrets=_SECRETS,
    cpu=1.0,
    memory=2048,
    timeout=180,
    scaledown_window=15,
)
def probe_openai_models() -> str:
    """Check codex CLI version, ChatGPT OAuth (~/.codex/auth.json), and test real 1-turn codex exec."""
    import subprocess

    _setup_vol_symlinks()
    ver = subprocess.run(["codex", "--version"], capture_output=True, text=True)
    auth_path = Path("/home/wbuser/.codex/auth.json")
    out: Dict[str, Any] = {
        "codex_version": (ver.stdout or ver.stderr).strip(),
        "has_codex_auth_json": auth_path.exists() and auth_path.stat().st_size > 20,
        "probes": [],
    }
    if not out["has_codex_auth_json"]:
        return json.dumps(out, indent=2)

    # Probe candidate models via OAuth (unsetting non-sk OPENAI_API_KEY)
    probe_env: Dict[str, str] = {}
    if not os.environ.get("OPENAI_API_KEY", "").startswith("sk-"):
        probe_env["OPENAI_API_KEY"] = ""
        probe_env["CODEX_API_KEY"] = ""

    # Run via shell so we cleanly unset OPENAI_API_KEY / CODEX_API_KEY
    for model_cand in ["gpt-6-astra", "gpt-5.4-mini", "gpt-5.3-codex", "gpt-5.4"]:
        sh_cmd = (
            "unset OPENAI_API_KEY CODEX_API_KEY; "
            f"codex exec --model {model_cand} --json --skip-git-repo-check "
            "--disable responses_websockets_v2 "
            "-c 'model_providers.openai.supports_websockets=false' "
            "--dangerously-bypass-approvals-and-sandbox "
            "'Reply with the single word: ok'"
        )
        res = _run_as_wbuser(["sh", "-lc", sh_cmd], {}, timeout=45)
        out["probes"].append({
            "model": model_cand,
            "rc": res["rc"],
            "stdout_tail": res["stdout"][-1200:],
            "stderr_tail": res["stderr"][-600:],
        })
        if res["rc"] == 0 and '"turn.completed"' in res["stdout"]:
            break
    return json.dumps(out, indent=2)


@app.local_entrypoint()
def main(
    mode: str = "smoke",
    jobs_file: str = "",
    out_file: str = "",
    vol_out: str = "",
    detached: bool = False,
) -> None:
    if mode == "probe-openai":
        print(probe_openai_models.remote())
        return

    if mode == "smoke":
        smoke_jobs = [
            {"task_id": "TR05-DEAD-001", "arm": "cli", "model": "claude-haiku-5-5", "sample": 1, "max_turns": 25, "worker": "cpu", "timeout_s": 300},
            {"task_id": "TR05-DEAD-001", "arm": "mcp", "model": "claude-haiku-5-5", "sample": 1, "max_turns": 25, "worker": "cpu", "timeout_s": 300},
        ]
        res = orchestrate_batch.remote(json.dumps(smoke_jobs), vol_out or "wb_paper2_batches/smoke_cli_mcp.json")
        print(res)
        if out_file:
            Path(out_file).write_text(res)
        return

    if mode == "prebuild":
        assert jobs_file, "Pass --jobs-file"
        jobs_json = Path(jobs_file).read_text()
        if detached:
            h = orchestrate_prebuild.spawn(jobs_json, vol_out)
            print(json.dumps({"spawned_call_id": h.object_id, "vol_out": vol_out}))
            return
        res = orchestrate_prebuild.remote(jobs_json, vol_out)
        print(res)
        if out_file:
            Path(out_file).write_text(res)
        return

    if mode == "batch":
        assert jobs_file, "Pass --jobs-file"
        jobs_json = Path(jobs_file).read_text()
        if detached:
            h = orchestrate_batch.spawn(jobs_json, vol_out)
            print(json.dumps({"spawned_call_id": h.object_id, "vol_out": vol_out}))
            return
        res = orchestrate_batch.remote(jobs_json, vol_out)
        print(res)
        if out_file:
            Path(out_file).write_text(res)
        return

    if mode == "sequential":
        assert jobs_file, "Pass --jobs-file"
        jobs = json.loads(Path(jobs_file).read_text())
        results: List[Dict[str, Any]] = []
        stopped_reason = None
        stop_index = None
        rate_limit_rx = re.compile(
            r"(429|rate_limit|rate limit|insufficient_quota|exceeded your current quota|tokens per min|requests per min|usage_limit_reached|hit your usage limit|usage limit)",
            re.IGNORECASE,
        )
        for idx, j in enumerate(jobs):
            fn = run_agent_cpu if j.get("worker", "cpu") == "cpu" else run_agent_gpu
            try:
                r = json.loads(fn.remote(json.dumps(j)))
            except Exception as exc:
                r = {"cfg": j, "rc": -1, "error": repr(exc)}
            results.append(r)
            res_obj = r.get("result") or {}
            aud_obj = r.get("audit") or {}
            tel_obj = r.get("telemetry") or {}
            print(
                f"[SEQ {idx+1}/{len(jobs)}] {j['task_id']} {j['model']} {j['arm']} r{j.get('sample',0)} -> "
                f"rc={r.get('rc')} s_wb={res_obj.get('s_wb')} quar={aud_obj.get('quarantined')} "
                f"v_tools=({tel_obj.get('verified_sdk_calls')},{tel_obj.get('verified_cli_calls')},{tel_obj.get('verified_mcp_calls')}) "
                f"verify={r.get('verify_rc')==0}",
                flush=True,
            )
            # Check for rate/quota limit in stderr/stdout/error or uncompleted run with rate-limit markers
            diag_text = "\n".join([
                str(r.get("error") or ""),
                str(r.get("stderr_tail") or ""),
                str(r.get("stdout_tail") or ""),
            ])
            if (r.get("rc") != 0 or not res_obj) and rate_limit_rx.search(diag_text):
                stopped_reason = f"Rate/quota limit hit on job {idx+1}/{len(jobs)}: {j['task_id']} {j['model']} {j['arm']} r{j.get('sample',0)}"
                stop_index = idx
                print(f"[SEQ STOP] {stopped_reason}", flush=True)
            elif tel_obj.get("rate_limit_hit") or tel_obj.get("auth_error_hit"):
                kind_err = "Auth error" if tel_obj.get("auth_error_hit") else "Rate/quota limit"
                stopped_reason = f"{kind_err} in transcript on job {idx+1}/{len(jobs)}: {j['task_id']} {j['model']} {j['arm']} r{j.get('sample',0)}"
                stop_index = idx
                print(f"[SEQ STOP] {stopped_reason}", flush=True)
            if out_file:
                out_p = Path(out_file)
                out_p.parent.mkdir(parents=True, exist_ok=True)
                out_p.write_text(json.dumps({
                    "results": results,
                    "completed": len(results),
                    "total_planned": len(jobs),
                    "stopped_reason": stopped_reason,
                    "stop_index": stop_index,
                }, indent=2))
            if stopped_reason is not None:
                break
        return

    if mode == "collect":
        res = collect_paper2_summary.remote(vol_out or "wb_paper2_batches/paper2_master_summary.json")
        if out_file:
            Path(out_file).write_text(res)
        d = json.loads(res)
        print(f"Collected {d['n_runs']} verified Paper 2 runs.")
        return

    raise ValueError(f"Unknown mode: {mode}")
