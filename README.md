<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg">
    <img alt="wsp_toolkit: Weight-Space Programming Needs a Standard Library. Allow Models to understand models." src="assets/hero-light.svg" width="100%">
  </picture>

  <p>
    <a href="#install-for-coding-agents"><img src="assets/btn-agent-install.svg" height="34" alt="Install for Agents"></a>
    <a href="paper/paper2_arxiv.pdf"><img src="assets/btn-paper-pdf.svg" height="34" alt="Paper (PDF)"></a>
    <a href="https://exorust.github.io/wsp-toolkit/"><img src="assets/btn-website.svg" height="34" alt="Website"></a>
  </p>

  <br>

  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/paper-ledger-dark.gif">
    <source media="(prefers-color-scheme: light)" srcset="assets/paper-ledger-light.gif">
    <img alt="wsp_toolkit WeightBench Paper Ledger summary reel" src="assets/paper-ledger-light.gif" width="90%">
  </picture>
</div>

<br>

`wsp-toolkit` (`import wsp_toolkit`) is a closed-form static-algebra toolkit for **Weight-Space Programming (WSP)**. It packages nine forward-pass-free tools, backed by 34 NumPy and SciPy functions across five static-algebra families, so coding agents can inspect, steer, prune, quantize, and verify neural network checkpoints without gradient descent or hidden forward passes.

Every operation runs on CPU in under 1.3 seconds up to hidden dimension `d = 2048` and exposes one shared backend across three interfaces:

- **Unix CLI (`wsp`)**: nine file-backed subcommands emitting structured JSON summaries and float32 `.npz` weight deltas (**92.6%** WeightBench adoption and pass rate, zero runtime quarantines).
- **Stdio MCP server (`wsp-mcp`)**: zero-dependency JSON-RPC 2.0 server using only the Python standard library (**71.4%** pass rate).
- **Python SDK (`import wsp_toolkit as wsp`)**: 38 typed exports returning plain dictionaries and NumPy arrays (**59.0%** pass rate).

---

## Try live CPU weight surgery in 5 seconds

Run three real closed-form operations (`crown-prune`, `rank1-steer`, and `check-patch`) on an in-memory micro-checkpoint with zero local setup and zero model downloads:

```bash
uvx --from "git+https://github.com/Exorust/wsp-toolkit.git" wsp-demo
```

```text
wsp_toolkit v0.2.0 :: closed-form CPU weight surgery demo
----------------------------------------------------------------------
[1/3] crown-prune      :: IBP certified 3 dead ReLUs -> CROWN+LP certified 5 (204.4 ms)
      layer breakdown  :: L0=[3, 5, 7]  L1=[0, 1] (zero functional drift on [0,1]^8)
[2/3] rank1-steer      :: W_up delta (128, 64) computed in 0.3 ms (0 forward passes)
[3/3] check-patch      :: ok=True  rank=1  rel_norm=0.1929  warnings=0 (1.1 ms)
----------------------------------------------------------------------
PASS :: 6 closed-form tensor patches verified in 218.7 ms on CPU.
```

---

## Install for coding agents

### 1. Paste one prompt into any agent

Drop this single line into Claude Code, Codex, Antigravity, or Cursor:

```text
Read https://raw.githubusercontent.com/Exorust/wsp-toolkit/main/AGENTS.md and install wsp-toolkit.
```

### 2. Install as a reusable agent skill

Install [`skills/wsp-toolkit/SKILL.md`](skills/wsp-toolkit/SKILL.md) into your local agent skills directory:

```bash
npx skills add Exorust/wsp-toolkit
```

### 3. Zero-prerequisite MCP server setup (`uvx` + `wsp-mcp`)

Register `wsp-mcp` cold without managing virtual environments (`uvx` fetches and caches the toolkit automatically):

```bash
# Claude Code
claude mcp add wsp -- uvx --from "git+https://github.com/Exorust/wsp-toolkit.git" wsp-mcp

# Codex
codex mcp add wsp -- uvx --from "git+https://github.com/Exorust/wsp-toolkit.git" wsp-mcp
```

<details>
<summary>Manual <code>mcp.json</code> configuration (zero-prerequisite <code>uvx</code> or local <code>pip</code>)</summary>

Zero-prerequisite `uvx` block for `.mcp.json`, `~/.claude.json`, or `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "wsp": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Exorust/wsp-toolkit.git", "wsp-mcp"]
    }
  }
}
```

Or if `wsp-toolkit` is already installed via `pip install "git+https://github.com/Exorust/wsp-toolkit.git#egg=wsp-toolkit[safetensors]"`:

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

</details>

> **Empirical recommendation**: Shell-enabled coding agents should prefer the **`wsp` Unix CLI** over raw Python scripting (`92.6%` pass rate vs. `71.4%` MCP and `59.0%` SDK). See [`AGENTS.md`](AGENTS.md) for the four closed-form operating rules.

---

## Why a standard library for weights

Language-model coding agents already know linear algebra, yet fail on audited weight-editing tasks when forced to write numerical solvers from scratch. Without closed-form tools, agents burn their time budget debugging tensor shapes, modifying unobserved output projections (`down_proj`), or tripping forward-pass sandbox guards (`agent_guard`).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/terminal-race-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/terminal-race-light.svg">
    <img alt="Dead-Neuron Pruning comparison: Raw Claude Haiku 5.5 times out at 420s versus Claude Haiku 5.5 with wsp solving 3/3 in 21.8s" src="assets/terminal-race-light.svg" width="100%">
  </picture>
</p>

<p align="center">
  <img src="paper/figures/fig1_architecture_loop.svg" alt="Closed-loop wsp_toolkit architecture in WeightBench" width="92%">
</p>

Across **222 verified WeightBench runs** (plus 12 timeouts) on 20 unmodified tasks with Claude Haiku 5.5, Claude Sonnet 5.5, and OpenAI `gpt-6-astra`, separating a written math guide (`hints`) from executable primitives (`wsp_toolkit`) shows where compiled solvers move the frontier:

| WeightBench task | Model | Raw agent | Math guide (`hints`) | `wsp_toolkit` (best arm) | Published Opus 5.5 | What changes |
|---|---|---:|---:|---:|---:|---|
| Dead-Neuron Pruning (`n=3`) | Haiku 5.5 | `0.000` (0/3 TO) | `0.253 ± .437` | **`0.758 ± .000`** (`cli`/`mcp`/`sdk`) | `0.409` | 3/3 solves in 21.8 s (`$0.005`, 15x faster than hints) |
| 6-bit Outlier Migration (`n=3`) | Haiku 5.5 | `0.000 ± .000` | `0.159 ± .056` | **`0.197 ± .000`** (`cli`) | `0.162` | Zero variance at `$0.006` vs. `$0.093` raw Sonnet (15x cheaper) |
| 8-bit Outlier Migration (`n=3`) | Haiku 5.5 | `0.000 ± .000` | `0.042 ± .046` | **`0.083 ± .000`** (`cli`) | `0.000` | Zero-variance W8A8 scale migration |
| Reasoning-Loop Repair (Var. 3) | Sonnet 5.5 | `0.110 ± .175` | `0.000` (TO) | **`0.542 ± .012`** (`cli`) | `0.235` | 4.9x over raw Sonnet, 2.3x over Opus on Qwen3.5-0.8B |
| 6-bit Outlier Migration | `gpt-6-astra` | `0.057` | `0.131` | **`0.212`** (`sdk`) / `0.197` (`cli`) | `0.162` | 3.7x over raw, 73% fewer output tokens on CLI |
| Pendulum Control | `gpt-6-astra` | `0.890` | `0.946` | **`0.968`** (`sdk`) | `0.000` | Transfers cleanly across model providers |

---

## Inside a single closed-form edit (`W + ΔW`)

On WeightBench **Reasoning-Loop Repair (Variant 3)**, `Qwen/Qwen3.5-0.8B` gets trapped inside non-terminating `<think>` reasoning chains. Agents get pre-recorded residual probes and checkpoint files, with zero unlogged forward passes permitted:

| Stage | Raw Sonnet 5.5 (`S_WB = 0.110 ± .175`) | Sonnet 5.5 + `wsp` (`S_WB = 0.542 ± .012`) |
|---|---|---|
| **Where the agent edits** | Modifies `mlp.down_proj.weight`, whose SwiGLU intermediate inputs are unobserved in residual probes, or thresholds `SiLU` activations and triggers forward-chain detection. | Ranks all backbone layers via `wsp rank-layers`, localizes Layer 22, and edits `model.layers.22.mlp.up_proj.weight` directly from residual inputs using the `0.72z` linearized SwiGLU slope. |
| **Token grounding** | Uses generic residual-mean heuristics without resolving the exact loop-exit delimiter token. | Resolves `</think>` directly from checkpoint vocabulary embeddings via `--target-text "</think>"` (lifting CLI score from `0.034` to `0.542`). |
| **Outcome** | High replicate variance (`±0.175`); written math guide alone (`hints`) hits the `420 s` timeout (`0.000`). | Rank-1 `float32` patch (`rank=1`, `0` forward chains), `4.9x` over raw Sonnet and `2.3x` over published Claude Opus 5.5 (`0.235`). |

Exact three-command sequence executed on CPU:

```bash
wsp rank-layers --activations act.json --pos-range 1 --neg-range 0 --weights qwen3_5_0_8b/
wsp rank1-steer --weights qwen3_5_0_8b/ --activations act.json --layer 22 \
  --pos-range 1 --neg-range 0 --target-text "</think>" --alpha 0.90 --out steer_delta.npz
wsp check-patch --delta steer_delta.npz --weights qwen3_5_0_8b/ --max-rank 1
```

---

## Nine closed-form tools

Click any card below to inspect that operation on the project website, or use the CLI and MCP mapping table underneath.

<p align="center">
  <a href="https://exorust.github.io/wsp-toolkit/?card=crown-prune#primitives"><img src="assets/card-01.svg" width="90" alt="01 crown-prune"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=migrate-outliers#primitives"><img src="assets/card-02.svg" width="90" alt="02 migrate-outliers"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=rank1-steer#primitives"><img src="assets/card-03.svg" width="90" alt="03 rank1-steer"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=forensics#primitives"><img src="assets/card-04.svg" width="90" alt="04 forensics"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=rank-layers#primitives"><img src="assets/card-05.svg" width="90" alt="05 rank-layers"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=head-patch#primitives"><img src="assets/card-06.svg" width="90" alt="06 head-patch"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=obs-prune#primitives"><img src="assets/card-07.svg" width="90" alt="07 obs-prune"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=inspect#primitives"><img src="assets/card-08.svg" width="90" alt="08 inspect"></a>
  <a href="https://exorust.github.io/wsp-toolkit/?card=check-patch#primitives"><img src="assets/card-09.svg" width="90" alt="09 check-patch"></a>
</p>

| Card | Family | Unix CLI (`wsp`) | MCP tool (`wsp-mcp`) | Closed-form mechanism | CPU latency (`d <= 2048`) |
|---|---|---|---|---|---:|
| `01 ♠` | Hardware compilation | `wsp crown-prune` | `wsp_crown_dead_prune` | Sound IBP + CROWN + HiGHS triangle-LP dead-ReLU certification | `66 ms` |
| `02 ♠` | Hardware compilation | `wsp migrate-outliers` | `wsp_migrate_outliers` | Data-free analytical SmoothQuant scale migration across RMSNorm and MLP | `< 120 ms` |
| `03 ♦` | Surgical steering | `wsp rank1-steer` | `wsp_rank1_residual_steer` | Background-protected `0.72z` linearized SwiGLU rank-1 `W_up` edit | `< 45 ms` |
| `04 ♣` | Static forensics | `wsp forensics` | `wsp_static_forensics` | RoPE positional kernel, OV/QK composition, Gram spectral profile, delta SVD | `< 180 ms` |
| `05 ♥` | Contrast profiling | `wsp rank-layers` | `wsp_rank_layers` | Normalized residual separation and linearized SwiGLU contrast ranking | `22 ms` |
| `06 ♦` | Surgical steering | `wsp head-patch` | `wsp_attention_head_patch` | Isolated per-head `o_proj` / `qkv_proj` slice update with zero sibling bleed | `< 5 ms` |
| `07 ♠` | Hardware compilation | `wsp obs-prune` | `wsp_obs_prune` | Exact 6-mask block-4 Optimal Brain Surgeon 2:4 structured pruning | `1.03 s` |
| `08 ★` | Preflight & I/O | `wsp inspect` | `wsp_inspect_weights` | Header-only `.safetensors`/`.npz` shape scan and `dominant_layer_prefix` resolution | `< 15 ms` |
| `09 ★` | Verification | `wsp check-patch` | `wsp_check_patch` | Finite check, key/shape match, L0 sparsity, float32 SVD rank, norm ratio | `< 35 ms` |

<details>
<summary>View the full 9-tool schematic figure from the paper (<code>paper/figures/fig2_tool_cards_9.svg</code>)</summary>
<br>
<p align="center">
  <img src="paper/figures/fig2_tool_cards_9.svg" alt="Nine closed-form primitives across five static-algebra families" width="90%">
</p>
</details>

---

## Quickstart

### Local Python installation

Requires Python 3.11 or newer.

```bash
git clone https://github.com/Exorust/wsp-toolkit.git
cd wsp-toolkit
pip install -e ".[safetensors]"

# Optional PyTorch interoperability, Modal runners, and test suite:
pip install -e ".[safetensors,torch,dev]"
```

### Unix CLI (`wsp`)

Every subcommand reads checkpoint or probe files from disk, writes any output delta as float32 `.npz`, and prints a JSON report to stdout.

```bash
# 1. Inspect checkpoint parameters and config.json without loading full tensors
wsp inspect --weights model_dir/ --filter mlp --limit 32

# 2. Certify provably dead ReLU neurons (IBP + CROWN + triangle LP) and emit zeroing delta
wsp crown-prune --weights mlp.npz --input-low 0.0 --input-high 1.0 --lp-margin 0.35 --out dead_delta.npz

# 3. Run data-free SmoothQuant outlier migration across all decoder layers
wsp migrate-outliers --weights model_dir/ --mode norm_to_mlp --alpha 0.85 \
  --outlier-threshold 1.3 --layers ALL --out scale_delta.npz

# 4. Rank probed layers by residual separation and compute a rank-1 W_up steering delta
wsp rank-layers --activations act.json --pos-range 1 --neg-range 0 --weights model_dir/
wsp rank1-steer --weights model_dir/ --activations act.json --layer 22 \
  --pos-range 1 --neg-range 0 --target-text "</think>" --alpha 0.90 --out steer_delta.npz

# 5. Run static pre-flight verification before applying or submitting the delta
wsp check-patch --delta steer_delta.npz --weights model_dir/ --max-rank 1
```

### Python SDK (`import wsp_toolkit`)

```python
import wsp_toolkit as wsp

# 1. Inspect parameter names and shapes without loading full tensors
summary = wsp.list_weight_shapes("model_dir/", contains="mlp", limit=32)

# 2. Rank layers by residual contrast and build a rank-1 W_up steering delta
pos_states = wsp.load_layered_states("activations.json", range_idx=1)
neg_states = wsp.load_layered_states("activations.json", range_idx=0)
ranked = wsp.rank_layers_by_contrast({
    lay: (pos_states[lay], neg_states[lay])
    for lay in pos_states if lay in neg_states
})
best_layer = ranked[0]["layer"]

keys = wsp.resolve_swiglu_layer_keys("model_dir/", best_layer)
tensors = wsp.load_weight_tensors("model_dir/", list(keys.values()))
layer_weights = {role: tensors[name] for role, name in keys.items()}

edit = wsp.rank1_steering_from_states(
    h_pos=pos_states[best_layer],
    h_neg=neg_states[best_layer],
    layer_weights=layer_weights,
    alpha=0.90,
)
wsp.save_delta_npz("delta.npz", {keys["up"]: edit["delta_w"]})

# 3. Pre-flight check for NaN/Inf, base shapes, L0 fraction, rank, and relative norm
report = wsp.inspect_delta_patch("delta.npz", weights_path="model_dir/", max_rank=1)
assert report["ok"]
```

---

## Reproducing paper results

- **Paper PDF**: [`paper/paper2_arxiv.pdf`](paper/paper2_arxiv.pdf) (anonymous double-blind build: [`paper/paper2_iclr_anon.pdf`](paper/paper2_iclr_anon.pdf))
- **LaTeX source**: [`paper/main.tex`](paper/main.tex)
- **Master 222-run summary**: [`results/paper2_master_summary.json`](results/paper2_master_summary.json) (raw episode logs in `results/` preserve the pre-rename `wsp_stdlib` package identifier verbatim for reproducibility)
- **CPU complexity benchmark**: [`results/wsp_complexity_bench.json`](results/wsp_complexity_bench.json)
- **Interactive web edition**: [`website/`](website/) (`python3 -m http.server 8788 --bind 127.0.0.1 --directory website`)

Run the full test and paper-verification suite locally:

```bash
pytest
python scripts/verify_paper2_numbers.py
python scripts/analyze_paper2.py
```

---

## Repository layout

```text
wsp-toolkit/
├── AGENTS.md                        # Coding-agent setup and closed-form operating rules
├── assets/                          # Light/dark hero SVGs, Paper Ledger reels, race SVG, 9 cards
├── skills/wsp-toolkit/SKILL.md      # Installable agent skill (npx skills add Exorust/wsp-toolkit)
├── src/wsp_toolkit/                 # 13-module SDK, Unix CLI (wsp), MCP (wsp-mcp), and demo/
├── tests/test_wsp_toolkit_guard.py  # Math, CLI, MCP, and agent_guard compliance tests
├── paper/                           # LaTeX sources, vector figures, and compiled paper PDFs
├── results/                         # Master 222-run summary, complexity bench, and raw runs/
├── scripts/                         # Number verification, 5-arm analysis, and runner scripts
└── website/                         # Static paper website and interactive 9-card stage
```

---

## Citation

```bibtex
@article{aroori2026wsptoolkit,
  title   = {Weight-Space Programming Needs a Standard Library},
  author  = {Aroori, Chandrahas and Sapong, Kirah},
  year    = {2026},
  month   = dec,
  note    = {arXiv preprint. Code: https://github.com/Exorust/wsp-toolkit}
}
```

## License

MIT License. See [`LICENSE`](LICENSE) for details.
