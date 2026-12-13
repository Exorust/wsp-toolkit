# Agent Setup & Usage Guide (`wsp-toolkit`)

This file gives coding agents (Claude Code, Codex, Antigravity, Cursor, and MCP clients) exact instructions for installing and using `wsp-toolkit`.

## 1. Installation

Install the core package (NumPy + SciPy only, Python 3.11+):

```bash
pip install -e ".[safetensors]"
```

Or install directly from GitHub:

```bash
pip install "git+https://github.com/Exorust/wsp-toolkit.git"
```

Verify the installation:

```bash
wsp --help
python3 -c "import wsp_toolkit as wsp; print(len(wsp.__all__), 'exports')"
```

## 2. Recommended Interface: Unix CLI (`wsp`)

In our 222-run WeightBench evaluation, the Unix CLI (`wsp`) achieved the highest task pass rate (**92.6%** vs. **71.4%** MCP and **59.0%** Python SDK) with **0/49** sandbox guard quarantines. Prefer `wsp` subcommands when working in a shell:

1. `wsp inspect --weights <path>` — inspect parameter names, shapes, and `config.json` without loading full tensors.
2. `wsp forensics --weights <path> --mode {rope,ov_qk,gram,svd}` — static weight forensics.
3. `wsp rank-layers --activations <act.json> --pos-range 1 --neg-range 0 --weights <path>` — rank layers by residual separation.
4. `wsp rank1-steer --weights <path> --activations <act.json> --layer <L> --out <delta.npz>` — background-protected rank-1 residual steering edit.
5. `wsp head-patch --weights <path> ... --out <delta.npz>` — low-rank attention head patch.
6. `wsp crown-prune --weights <mlp.npz> --input-low 0.0 --input-high 1.0 --out <delta.npz>` — IBP + CROWN + optional triangle LP dead-neuron certification.
7. `wsp migrate-outliers --weights <path> --mode norm_to_mlp --alpha 0.85 --layers ALL --out <delta.npz>` — data-free SmoothQuant scale migration.
8. `wsp obs-prune --weights <path> ... --out <delta.npz>` — block-4 Optimal Brain Surgeon 2:4 pruning.
9. `wsp check-patch --delta <delta.npz> --weights <path>` — mandatory pre-flight verification before submitting or applying any delta.

## 3. MCP Server Setup (`wsp-mcp`)

To expose the 9 tools over stdio JSON-RPC 2.0 (zero third-party networking dependencies), add this to your MCP client config (`~/.claude.json`, `.mcp.json`, or `~/.codex/config.toml`):

```json
{
  "mcpServers": {
    "wsp": {
      "command": "wsp-mcp",
      "args": []
    }
  }
}
```

Or with an explicit Python interpreter:

```json
{
  "mcpServers": {
    "wsp": {
      "command": "python3",
      "args": ["-m", "wsp_toolkit.mcp_server"]
    }
  }
}
```

## 4. Audit-Safe Operating Rules

- **No gradient descent or hidden forward passes**: `wsp_toolkit` operates strictly on checkpoint arrays and pre-recorded probe activations. Do not use `torch.load` on untrusted checkpoints or bypass static checks.
- **Always validate deltas**: Run `wsp check-patch --delta <delta.npz> --weights <path>` (or `wsp.inspect_delta_patch(...)`) before finalizing any patch.
- **Use `--target-text` on token/loop-repair tasks**: When steering or repairing generation loops, verify token-level separation against the target text rather than generic norm heuristics.
- **Check `dominant_layer_prefix` and `0.72z` gate**: Inspect layer ranking outputs and gate thresholds returned in JSON before committing a multi-layer edit.
