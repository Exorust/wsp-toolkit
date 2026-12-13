# wsp-toolkit

Audit-safe compiler toolkit for Weight-Space Programming (WSP).

`wsp-toolkit` (`import wsp_toolkit`) provides static linear and convex weight-space analysis, editing, and verification primitives that operate directly on checkpoint arrays and metered probe outputs. Every primitive runs in NumPy and SciPy with zero gradient descent, zero hidden forward passes, and zero external network dependencies, so it complies with runtime sandbox guards such as WeightBench's `agent_guard`.

The toolkit exposes the same audited operations through three interfaces:

1. **Unix Command-Line Interface (CLI)**: `wsp`, exposing 9 file-backed subcommands with compact JSON stdout and float32 `.npz` delta outputs (**92.6%** pass rate in WeightBench).
2. **Model Context Protocol (MCP) Server**: `wsp-mcp` (or `python -m wsp_toolkit.mcp_server`), a zero-dependency JSON-RPC 2.0 stdio server exposing the same 9 operations using only the Python standard library (**71.4%** pass rate).
3. **Python Software Development Kit (SDK)**: 38 top-level exports across saliency profiling, static weight forensics, surgical patching, hardware compilation, audit-safe checkpoint I/O, and pre-flight patch checks (`import wsp_toolkit as wsp`, **59.0%** pass rate).

---

## Installation

Requires Python 3.11 or newer.

### Local Editable Install

```bash
git clone https://github.com/Exorust/wsp-toolkit.git
cd wsp-toolkit
pip install -e .
```

### Direct GitHub Install

```bash
pip install "git+https://github.com/Exorust/wsp-toolkit.git"
```

### Optional Extras

Add `.safetensors` loading, PyTorch interoperability, Modal runners, or pytest:

```bash
pip install -e ".[safetensors]"
pip install -e ".[safetensors,torch,dev]"
```

Verify the install:

```bash
wsp --help
python3 -c "import wsp_toolkit as wsp; print(len(wsp.__all__), 'exports')"
```

---

## Agent Setup

Coding agents (Claude Code, Codex, Antigravity, Cursor) should read [AGENTS.md](AGENTS.md) for full workflow rules.

- **Prefer the `wsp` CLI** in shell-enabled agents (highest reliability in WeightBench: 92.6% pass rate, 0/49 guard quarantines).
- **MCP client configuration** (`wsp-mcp`):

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

Or invoke via module:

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

The MCP server exposes 9 tools matching the CLI: `wsp_inspect_weights`, `wsp_static_forensics`, `wsp_rank_layers`, `wsp_rank1_residual_steer`, `wsp_attention_head_patch`, `wsp_crown_dead_prune`, `wsp_migrate_outliers`, `wsp_obs_prune`, and `wsp_check_patch`.

---

## Unix CLI (`wsp`) Quickstart

Every subcommand reads checkpoint or probe files from disk, writes any output delta as float32 `.npz`, and prints a JSON summary to stdout. Run `wsp --help` or `wsp <command> --help` for full flags.

```bash
# Inspect checkpoint parameters and config.json
wsp inspect --weights model_dir/ --filter mlp --limit 32

# Certify provably dead ReLU neurons (IBP + CROWN + triangle LP) and write zeroing delta
wsp crown-prune --weights mlp.npz --input-low 0.0 --input-high 1.0 --out dead_delta.npz

# Data-free analytical SmoothQuant scale migration
wsp migrate-outliers --weights model_dir/ --mode norm_to_mlp --alpha 0.85 \
  --outlier-threshold 1.3 --layers ALL --out scale_delta.npz

# Rank probed Transformer layers by residual separation and linear SwiGLU contrast
wsp rank-layers --activations act.json --pos-range 1 --neg-range 0 --weights model_dir/

# Compute a background-protected rank-1 residual-reading MLP edit on W_up
wsp rank1-steer --weights model_dir/ --activations act.json --layer 22 \
  --pos-range 1 --neg-range 0 --alpha 0.90 --out steer_delta.npz

# Run static pre-flight checks before submitting a delta
wsp check-patch --delta steer_delta.npz --weights model_dir/ --max-rank 1
```

Other subcommands: `wsp forensics` (`rope`, `ov_qk`, `gram`, `svd`), `wsp head-patch`, and `wsp obs-prune`.

---

## Python SDK Quickstart

All primitives accept NumPy arrays or file paths and return plain Python dictionaries and float32 delta arrays.

```python
import numpy as np
import wsp_toolkit as wsp

# 1. Inspect parameter names, shapes, and config metadata without loading full tensors
summary = wsp.list_weight_shapes("model_dir/", contains="mlp", limit=32)

# 2. Rank layers by residual separation and build a background-protected rank-1 W_up edit
pos_states = wsp.load_layered_states("activations.json", range_idx=1)
neg_states = wsp.load_layered_states("activations.json", range_idx=0)
layer_pairs = {
    lay: (pos_states[lay], neg_states[lay])
    for lay in pos_states
    if lay in neg_states
}
ranked = wsp.rank_layers_by_contrast(layer_pairs)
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

# 3. Verify NaN/Inf absence, base shapes, L0 fraction, rank, and relative norm
report = wsp.inspect_delta_patch("delta.npz", weights_path="model_dir/", max_rank=1)
assert report["ok"]
```

Additional SDK families include:

- **Saliency and contrast**: `rms_norm`, `micro_reap_saliency`, `select_dark_silicon_slots`, `contrast_residual_profile`.
- **Static weight forensics**: `rope_positional_kernel`, `ov_qk_composition_matrix`, `gram_spectral_profile`, `delta_svd_forensics`.
- **Surgical patching**: `residual_rank1_edit`, `rank1_steering_from_states`, `compile_zero_leak_swiglu`, `fit_zero_leak_gate`, `nullspace_linear_patch`, `attention_head_patch`.
- **Hardware compilation**: `ibp_dead_neurons`, `crown_dead_neurons`, `build_dead_prune_deltas`, `residual_channel_rms`, `analytical_scale_migrate`, `residual_covariance_matrix`, `swiglu_block4_covariance`, `block_2_4_obs_prune`.
- **Pre-flight verification**: `inspect_delta_patch`, `check_scale_migration`.

---

## Paper & Results

- **Paper PDF**: [`paper/paper2_arxiv.pdf`](paper/paper2_arxiv.pdf) (and anonymous ICLR build [`paper/paper2_iclr_anon.pdf`](paper/paper2_iclr_anon.pdf))
- **LaTeX Source**: [`paper/main.tex`](paper/main.tex)
- **Master Results**: [`results/paper2_master_summary.json`](results/paper2_master_summary.json) (222 verified WeightBench runs + 12 timeouts across 20 tasks, Haiku 5.5, Sonnet 5.5, and `gpt-6-astra`)
- **Complexity Microbenchmark**: [`results/wsp_complexity_bench.json`](results/wsp_complexity_bench.json)

> **Note on archived logs**: The raw JSON run logs in `results/` were recorded under the pre-rename `wsp_stdlib` package name and are preserved verbatim for full reproducibility.

### Reproducing Paper Checks & Tests

```bash
# 1. Run unit, CLI, MCP, and agent_guard compliance tests
pytest

# 2. Verify all paper numbers, LoC, exports, and figure/table consistency
python scripts/verify_paper2_numbers.py

# 3. Recompute 5-arm summary statistics from results/
python scripts/analyze_paper2.py
```

---

## Paper Website

The static web edition (`website/`) includes the interactive 9-primitive playing-card deck, 60 fps mechanism animations, full web-native paper text, SVG figures with progressive-disclosure data tables, BibTeX copy, and `website/paper.pdf`. It deploys automatically via `.github/workflows/pages.yml`.

Preview locally:

```bash
python3 -m http.server 8788 --bind 127.0.0.1 --directory website
```

---

## Repository Layout

```text
wsp-toolkit/
├── AGENTS.md                        # Coding agent setup and audit-safe usage instructions
├── LICENSE                          # MIT license
├── README.md                        # Documentation and installation guide
├── pyproject.toml                   # Package config, wsp & wsp-mcp entrypoints
├── src/
│   └── wsp_toolkit/                 # 13-module SDK, Unix CLI (wsp), and stdio MCP server (wsp-mcp)
├── tests/
│   └── test_wsp_toolkit_guard.py    # Math, prompt-parity, CLI, MCP, and agent_guard tests
├── paper/                           # LaTeX sources, figures, and compiled paper PDFs
├── results/                         # Master 222-run summary, complexity bench, and raw runs/
├── scripts/                         # Verification, analysis, ledger generation, and Modal/wrapper scripts
└── website/                         # Static interactive website and compiled paper.pdf
```

---

## Authors

- **Chandrahas Aroori**
- **Kirah Sapong**

## License

MIT License. See [`LICENSE`](LICENSE) for details.
