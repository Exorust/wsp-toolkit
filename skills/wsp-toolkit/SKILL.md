---
name: wsp-toolkit
description: Closed-form, forward-pass-free neural network weight analysis, circuit forensics, behavioral steering, dead-neuron pruning, and quantization scale migration using the wsp CLI, wsp-mcp server, and wsp_toolkit Python SDK. Use whenever editing, pruning, quantizing, inspecting, or steering model checkpoints (.safetensors or .npz) without gradient descent or hidden forward passes.
---

# wsp-toolkit Skill

`wsp-toolkit` (`import wsp_toolkit`, https://weightspacetools.dev/) provides nine closed-form static-algebra operations backed by 34 NumPy and SciPy functions across contrast profiling, static weight forensics, surgical steering, hardware compilation, and pre-flight patch verification. Every tool runs on CPU in under 1.3 seconds with zero gradient steps and zero forward passes.

## 1. Install or Verify

```bash
pip install "git+https://github.com/Exorust/wsp-toolkit.git#egg=wsp-toolkit[safetensors]"
wsp --help
```

## 2. Prefer the `wsp` Unix CLI

Across 222 verified WeightBench runs, the Unix CLI (`wsp`) reached a **92.6%** pass rate (versus **71.4%** for MCP and **59.0%** for the Python SDK) with zero forward-chain quarantines. Every subcommand reads checkpoint files or pre-recorded probe JSONs from disk, writes float32 `.npz` weight deltas, and prints structured JSON to stdout.

| Subcommand | Closed-form operation | Typical invocation |
|---|---|---|
| `wsp inspect` | Scan tensor shapes, `config.json`, and `dominant_layer_prefix` without loading full arrays | `wsp inspect --weights model_dir/ --filter mlp` |
| `wsp forensics` | Static RoPE, OV/QK composition, Gram spectrum, or delta SVD forensics | `wsp forensics --weights model_dir/ --mode rope` |
| `wsp rank-layers` | Rank layers by normalized residual separation and linear SwiGLU contrast | `wsp rank-layers --activations act.json --pos-range 1 --neg-range 0 --weights model_dir/` |
| `wsp rank1-steer` | Background-protected `0.72z` linearized SwiGLU rank-1 `W_up` steering edit | `wsp rank1-steer --weights model_dir/ --activations act.json --layer 22 --pos-range 1 --neg-range 0 --target-text "</think>" --out steer_delta.npz` |
| `wsp head-patch` | Per-head `o_proj` or `qkv_proj` slice update with zero bleed into sibling heads | `wsp head-patch --weights model_dir/ --param model.layers.10.self_attn.o_proj.weight --heads 4 --n-heads 16 --head-dim 64 --mode o_proj --out head_delta.npz` |
| `wsp crown-prune` | Sound IBP + CROWN + triangle-LP dead-ReLU certification and zeroing delta | `wsp crown-prune --weights mlp.npz --input-low 0.0 --input-high 1.0 --out dead_delta.npz` |
| `wsp migrate-outliers` | Data-free SmoothQuant outlier scale migration across RMSNorm and MLP projections | `wsp migrate-outliers --weights model_dir/ --mode norm_to_mlp --alpha 0.85 --layers ALL --out scale_delta.npz` |
| `wsp obs-prune` | Exact 6-mask block-4 Optimal Brain Surgeon 2:4 structured pruning | `wsp obs-prune --weights model_dir/ --params model.layers.0.mlp.down_proj.weight --out obs_delta.npz` |
| `wsp check-patch` | Mandatory pre-flight check for NaN/Inf, key/shape match, L0 fraction, rank, and norm ratio | `wsp check-patch --delta steer_delta.npz --weights model_dir/ --max-rank 1` |

## 3. Operating Rules

1. **Inspect before editing.** Run `wsp inspect --weights <path>` first on unfamiliar checkpoints so auxiliary heads (such as `mtp.layers.0` on Qwen3.5) are not confused with backbone decoder layers.
2. **Pass `--target-text` on token or loop-repair tasks.** Verify token-level separation against the exact delimiter or target token string instead of generic norm heuristics.
3. **Never skip pre-flight verification.** Run `wsp check-patch --delta <delta.npz> --weights <path>` before applying or submitting any patch.
4. **Stay forward-pass-free.** Compute edits strictly from checkpoint arrays and metered probe outputs. Do not call `torch.load` on untrusted files or run unlogged model forward passes.
