/* ==========================================================================
   WSP_STDLIB (Paper 2) — Production Interactive Engine
   All figures and tables verified 1-to-1 against the finalized 222-run
   reap-wsp/paper2_wsp_stdlib/main.tex and results/wsp_complexity_bench.json.
   Integrates:
     - BG-5: Mechanical 2:4 Sparsity OBS Domino Field hero canvas
     - A-1: 3D cursor-tracking tilt + radial paper sheen + live card-face SVGs
     - A-2: "Deal the Hand" staggered deck entrance (scroll + Re-Deal)
     - FLIP click-to-maximize 60fps 3-phase mechanism animations (all 9 cards)
     - A-3: Live Episode Race tab inside Fig. 1
     - A-6: Scroll draw-in + cross-arm hover telemetry across Figs. 2-6
   ========================================================================== */

(() => {
  "use strict";

  function themeColors() {
    const isMatrix = document.documentElement.dataset.theme === "matrix" && window.innerWidth >= 1024;
    return isMatrix
      ? { bg: "#000000", ink: "#00ff41", dim: "#158032", faint: "rgba(0,255,65,0.22)", red: "#00ff41", fill: "rgba(0,255,65,0.16)" }
      : { bg: "#f4f4f2", ink: "#111111", dim: "#72726e", faint: "rgba(17,17,17,0.16)", red: "#b81d13", fill: "rgba(17,17,17,0.09)" };
  }

  // ------------------------------------------------------------------------
  // 1. BG-5: Mechanical 2:4 Sparsity OBS Domino Field Hero Canvas
  // ------------------------------------------------------------------------
  const heroEl = document.getElementById("hero-el");
  const bgCanvas = document.getElementById("hero-bg5-canvas");
  const bgCtx = bgCanvas.getContext("2d");

  const OBS_MASKS = [
    [1, 1, 0, 0],
    [1, 0, 1, 0],
    [1, 0, 0, 1],
    [0, 1, 1, 0],
    [0, 1, 0, 1],
    [0, 0, 1, 1]
  ];

  let bgW = 1280, bgH = 840, bgDpr = 1;
  let heroVisible = true;
  let ptrX = -999, ptrY = -999;

  function resizeBg() {
    const r = heroEl.getBoundingClientRect();
    bgDpr = Math.min(2, window.devicePixelRatio || 1);
    bgW = Math.max(320, Math.floor(r.width));
    bgH = Math.max(460, Math.floor(r.height));
    bgCanvas.width = bgW * bgDpr;
    bgCanvas.height = bgH * bgDpr;
  }
  resizeBg();
  window.addEventListener("resize", resizeBg);

  heroEl.addEventListener("mousemove", (e) => {
    const r = heroEl.getBoundingClientRect();
    ptrX = e.clientX - r.left;
    ptrY = e.clientY - r.top;
  });
  heroEl.addEventListener("mouseleave", () => {
    ptrX = -999;
    ptrY = -999;
  });

  const heroObs = new IntersectionObserver((entries) => {
    heroVisible = entries[0].isIntersecting;
  }, { threshold: 0.02 });
  heroObs.observe(heroEl);

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function drawHeroBg5(ts) {
    if (!reducedMotion) requestAnimationFrame(drawHeroBg5);
    if (!heroVisible || document.hidden) return;

    const t = ts / 1000;
    const C = themeColors();
    bgCtx.save();
    bgCtx.scale(bgDpr, bgDpr);
    bgCtx.fillStyle = C.bg;
    bgCtx.fillRect(0, 0, bgW, bgH);

    const pitchX = 116, pitchY = 58;
    const cols = Math.ceil(bgW / pitchX);
    const rows = Math.ceil((bgH - 64) / pitchY);
    const stepTick = Math.floor(t * 1.45);
    const subT = (t * 1.45) % 1;
    const smoothFlip = 0.5 - 0.5 * Math.cos(subT * Math.PI);

    bgCtx.strokeStyle = C.ink;
    bgCtx.fillStyle = C.ink;
    bgCtx.lineWidth = 1;

    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const bx = 22 + c * pitchX;
        const by = 56 + r * pitchY;
        const dist = Math.hypot((bx + 36) - ptrX, (by + 8) - ptrY);
        const nearPtr = dist < 135;

        const seed = r * 19 + c * 37;
        const period = 13;
        const isFlipping = !reducedMotion && (((seed + stepTick) % period) === 0 || (nearPtr && ((seed + stepTick) % 3 === 0)));
        const cycleCount = Math.floor((stepTick + seed) / period) + (nearPtr ? 1 : 0);
        const prevMask = OBS_MASKS[(seed + cycleCount) % 6];
        const nextMask = OBS_MASKS[(seed + cycleCount + 1) % 6];

        const baseAlpha = nearPtr ? 0.30 : (isFlipping ? 0.25 : 0.13);
        for (let k = 0; k < 4; k++) {
          const cx = bx + k * 20;
          bgCtx.globalAlpha = baseAlpha;
          bgCtx.strokeRect(cx, by, 15, 15);

          const pBit = prevMask[k];
          const nBit = nextMask[k];
          let fillScale = isFlipping ? (pBit + (nBit - pBit) * smoothFlip) : pBit;
          if (fillScale > 0.04) {
            const pad = (1 - fillScale) * 5.5;
            bgCtx.fillRect(cx + 2 + pad, by + 2 + pad, 11 - pad * 2, 11 - pad * 2);
          }
        }
      }
    }

    bgCtx.globalAlpha = 1;
    bgCtx.restore();
  }
  requestAnimationFrame(drawHeroBg5);

  // ------------------------------------------------------------------------
  // 2. Nine Playing-Card Primitives (A-1 Hover SVGs + Finalized 222-Run Data)
  // ------------------------------------------------------------------------
  const CARDS = [
    {
      id: "crown-prune",
      rank: "01",
      suit: "♠",
      red: false,
      family: "compilation",
      familyLabel: "Hardware",
      name: "crown-prune",
      tilt: -3.2,
      lift: 6,
      runtime: "66.3 ms",
      short: "IBP + CROWN + triangle LP dead-ReLU certification.",
      desc: "Propagates sound interval and backward linear-relaxation bounds (with margin-gated HiGHS triangle LPs) across ReLU MLPs to certify neurons with upper bound u_j <= 0 everywhere, then writes exact zeroing deltas.",
      guard: "Zero forward chains (sign-split matmuls + static LP).",
      bench: "66.3 ms / 4.2 MB (no LP) and 8.86 s / 21.1 MB (+LP, 258 -> 284 dead) at w=512.",
      result: "Dead-Neuron Pruning (Haiku 5.5, n=3): 0/3 raw timeouts -> 3/3 solves at 0.7576 ± 0.0000 (15.5x faster than hints, +85% over Opus 0.4091).",
      phases: [
        "Phase 1 (IBP Box): Forward interval bounds [l_j, u_j] over x in [0,1]^d leave candidate upper bounds above zero.",
        "Phase 2 (CROWN + LP): Backward linear slopes + triangle LP compress u_j downward; units crossing u_j <= 0 lock dead.",
        "Phase 3 (Zeroing Delta): Certified dead rows/cols emit float32 delta.npz (-W_dead) with zero functional drift."
      ],
      cli: `wsp crown-prune \\
  --weights mlp.npz \\
  --input-low 0.0 --input-high 1.0 \\
  --lp-margin 0.35 \\
  --out dead_delta.npz`,
      mcp: `{
  "tool": "wsp_crown_dead_prune",
  "arguments": {
    "weights_path": "mlp.npz",
    "input_low": 0.0,
    "input_high": 1.0,
    "lp_margin": 0.35,
    "out_path": "dead_delta.npz"
  }
}`,
      sdk: `import wsp_stdlib as wsp

cert = wsp.crown_dead_neurons(weights, x_low=0.0, x_high=1.0, lp_margin=0.35)
deltas = wsp.build_dead_prune_deltas(weights, cert["dead_mask"])
wsp.save_delta_npz("dead_delta.npz", deltas)`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.3">
        <line x1="12" y1="54" x2="168" y2="54" stroke-dasharray="3 3" opacity="0.45"/>
        <text x="142" y="48" font-family="JetBrains Mono, monospace" font-size="8" fill="currentColor" stroke="none">u=0</text>
        <rect x="22" y="18" width="16" height="32"/>
        <rect class="cm-dead" x="54" y="48" width="16" height="36" fill="currentColor"/>
        <rect x="86" y="30" width="16" height="40"/>
        <rect class="cm-dead" x="118" y="50" width="16" height="34" fill="currentColor"/>
      </svg>`
    },
    {
      id: "migrate-outliers",
      rank: "02",
      suit: "♠",
      red: false,
      family: "compilation",
      familyLabel: "Hardware",
      name: "migrate-outliers",
      tilt: -1.8,
      lift: 2,
      runtime: "26.3 ms",
      short: "Data-free SmoothQuant outlier channel migration.",
      desc: "Estimates per-channel residual RMS directly from upstream weights and migrates outlier scale factors s_k between RMSNorm and MLP projections so (x / s)(s W) stays bit-exact while W8A6/W8A8 quantization clipping drops.",
      guard: "Zero probes (N_forward = 0); uses dominant_layer_prefix().",
      bench: "O(m d): 0.6 ms at d=256, 6.6 ms at d=1024, 26.3 ms / 576.1 MB at d=2048.",
      result: "Zero-variance Haiku CLI on 6-bit (0.1969 ± 0.0000, $0.0061) & 8-bit (0.0827 ± 0.0000, $0.0064) Outlier Migration at 13-15x lower cost than raw Sonnet; gpt-6-astra lifts 0.0573 -> 0.2118 (SDK) / 0.1969 (CLI).",
      phases: [
        "Phase 1 (Outlier Spike): Channel k exceeds the W8A6/W8A8 quantization grid [-Q, +Q], causing severe clipping error.",
        "Phase 2 (Scale Transfer): Divide upstream norm channel by s_k = rms_k^alpha and multiply W_gate, W_up columns by s_k.",
        "Phase 3 (Equivalence): Product y = (x s^-1)(s W) is algebraically unchanged while quantized dynamic range flattens."
      ],
      cli: `wsp migrate-outliers \\
  --weights model_dir/ \\
  --mode norm_to_mlp --alpha 0.85 \\
  --outlier-threshold 1.3 --layers ALL \\
  --out scale_delta.npz`,
      mcp: `{
  "tool": "wsp_migrate_outliers",
  "arguments": {
    "weights_path": "model_dir/",
    "mode": "norm_to_mlp",
    "alpha": 0.85,
    "outlier_threshold": 1.3,
    "layers": "ALL",
    "out_path": "scale_delta.npz"
  }
}`,
      sdk: `import wsp_stdlib as wsp

rms = wsp.residual_channel_rms(layer_weights)
res = wsp.analytical_scale_migrate(layer_weights, rms, alpha=0.85)
wsp.check_scale_migration(res["scales"])`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.3">
        <line x1="14" y1="86" x2="166" y2="86" opacity="0.4"/>
        <rect x="22" y="60" width="10" height="26"/>
        <rect class="cm-spike" x="38" y="14" width="10" height="72" fill="currentColor"/>
        <rect x="54" y="64" width="10" height="22"/>
        <path d="M76 48 H102 M96 43 L103 48 L96 53"/>
        <rect x="116" y="48" width="10" height="38"/>
        <rect x="132" y="42" width="10" height="44" fill="currentColor"/>
        <rect x="148" y="50" width="10" height="36"/>
      </svg>`
    },
    {
      id: "rank1-steer",
      rank: "03",
      suit: "♦",
      red: true,
      family: "patching",
      familyLabel: "Steering",
      name: "rank1-steer",
      tilt: -0.6,
      lift: 0,
      runtime: "186.7 ms",
      short: "0.72z rank-1 W_up steering with --target-text lookup.",
      desc: "Fits a weighted dual-ridge read vector v_res separating failing from clean residual states, linearizes SwiGLU via a = 0.72 * g_pos, resolves --target-text in tokenizer.json, and writes Delta W_up = u v^T.",
      guard: "Replaces gl > 0 boolean mask with linear 0.72z -> forward_chains = 0.",
      bench: "O(m d^2 + d^3): 1.7 ms at d=256, 26.6 ms at d=1024, 186.7 ms / 564.9 MB at d=2048.",
      result: "Reasoning-Loop Repair Var. 3 (Qwen3.5-0.8B): Sonnet CLI reaches 0.5422 ± 0.0122 (4.9x raw Sonnet 0.1096, 2.3x published Opus 0.2354).",
      phases: [
        "Phase 1 (Dual Ridge v_res): Separate failing loop residuals H_pos from clean H_neg in observable R^d.",
        "Phase 2 (0.72z + --target-text): Linearize SwiGLU with 0 chains and resolve delimiter string in tokenizer.json.",
        "Phase 3 (Rank-1 Outer Product): Write Delta W_up = u_write v_res^T + export low-rank preview factors U, V."
      ],
      cli: `wsp rank1-steer \\
  --weights model_dir/ --activations act.json \\
  --layer 22 --pos-range 1 --neg-range 0 \\
  --target-text "</think>" --alpha 0.90 \\
  --factors-json fac.json --out steer_delta.npz`,
      mcp: `{
  "tool": "wsp_rank1_residual_steer",
  "arguments": {
    "weights_path": "model_dir/",
    "activations_path": "act.json",
    "layer": 22,
    "pos_range": 1,
    "neg_range": 0,
    "target_text": "</think>",
    "alpha": 0.9,
    "out_path": "steer_delta.npz"
  }
}`,
      sdk: `import wsp_stdlib as wsp

tid = wsp.resolve_token_id_from_text("model_dir/", "</think>")
edit = wsp.rank1_steering_from_states(
    h_pos=pos[22], h_neg=neg[22],
    layer_weights=weights_22, target_token_id=tid, alpha=0.90
)`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.3">
        <rect x="20" y="18" width="13" height="68" fill="currentColor"/>
        <text x="41" y="56" font-family="JetBrains Mono, monospace" font-size="11" fill="currentColor" stroke="none">&times;</text>
        <rect x="54" y="45" width="50" height="13"/>
        <g class="cm-plaid" fill="currentColor" stroke="none">
          <rect x="122" y="18" width="19" height="20"/>
          <rect x="145" y="18" width="19" height="20" opacity="0.5"/>
          <rect x="122" y="42" width="19" height="20" opacity="0.5"/>
          <rect x="145" y="42" width="19" height="20"/>
          <rect x="122" y="66" width="19" height="20"/>
          <rect x="145" y="66" width="19" height="20" opacity="0.5"/>
        </g>
      </svg>`
    },
    {
      id: "forensics",
      rank: "04",
      suit: "♣",
      red: false,
      family: "forensics",
      familyLabel: "Forensics",
      name: "forensics",
      tilt: 0.7,
      lift: 0,
      runtime: "8.6 ms",
      short: "RoPE lag curves, OV/QK composition, Gram & SVD spectra.",
      desc: "Extracts basis-invariant static circuit signatures directly from frozen checkpoints without running the model: RoPE positional lag kernels, cross-layer OV/QK composition, Gram bulk-vs-spike ratios, and SVD rank profiles.",
      guard: "Purely static parameter algebra (N_forward = 0).",
      bench: "RoPE O(d^2): 8.6 ms / 66.2 MB at d=2048. Gram O(d^3): 455.2 ms / 96.6 MB at d=2048.",
      result: "Backdoor Localization (Haiku 5.5): CLI reaches 0.8000 (vs 0.2200 raw) localizing planted circuit anomalies.",
      phases: [
        "Phase 1 (RoPE Lag Scan): Rotate Q/K head pairs across lags tau = 0..32 to spot previous-token induction peaks.",
        "Phase 2 (OV/QK Coupling): Contract upstream output-value blocks against downstream query-key blocks.",
        "Phase 3 (Spectral Spike): Compare top singular values against Marchenko-Pastur bulk median to flag planted circuits."
      ],
      cli: `wsp forensics \\
  --weights model_dir/ \\
  --mode rope \\
  --max-lag 32`,
      mcp: `{
  "tool": "wsp_static_forensics",
  "arguments": {
    "weights_path": "model_dir/",
    "mode": "rope",
    "max_lag": 32
  }
}`,
      sdk: `import wsp_stdlib as wsp

rope = wsp.rope_positional_kernel(q_proj, k_proj, n_heads=8, max_lag=32)
gram = wsp.gram_spectral_profile(w_matrix)`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.45">
        <line x1="12" y1="56" x2="168" y2="56" opacity="0.35"/>
        <path class="cm-wave" d="M14 56 C26 16, 38 16, 50 56 C62 88, 74 88, 86 56 C98 32, 110 32, 122 56 C134 74, 146 74, 162 56"/>
        <circle cx="32" cy="26" r="3.5" fill="currentColor"/>
      </svg>`
    },
    {
      id: "rank-layers",
      rank: "05",
      suit: "♥",
      red: true,
      family: "saliency",
      familyLabel: "Contrast",
      name: "rank-layers",
      tilt: 1.9,
      lift: 2,
      runtime: "22.2 ms",
      short: "Residual separation & linear SwiGLU layer contrast.",
      desc: "Ingests single-file wb.py activation probe dumps, applies zero-centered or standard pre-MLP RMSNorm, and ranks Transformer layers by normalized residual separation and linear SwiGLU contrast without executing SiLU.",
      guard: "Linear magnitude proxies only; zero nonlinear activation ops.",
      bench: "O(N m d): 0.9 ms at d=256, 7.1 ms at d=1024, 22.2 ms / 385.6 MB at d=2048 (N=16 probes).",
      result: "Adopted across 100% of verified Behavioral Steering CLI runs to localize Layer 22 before rank1-steer.",
      phases: [
        "Phase 1 (Ingest Probe JSON): Decode base64 residual states H_pos and H_neg across all 24 decoder layers.",
        "Phase 2 (Linear SwiGLU Contrast): Apply RMSNorm and compute |W_up x| * |W_gate x| * ||W_down||_2 without SiLU.",
        "Phase 3 (Peak Layer + Safe Slots): Sort layers by separation score and expose low-background neuron indices."
      ],
      cli: `wsp rank-layers \\
  --activations act.json \\
  --pos-range 1 --neg-range 0 \\
  --weights model_dir/`,
      mcp: `{
  "tool": "wsp_rank_layers",
  "arguments": {
    "activations_path": "act.json",
    "pos_range": 1,
    "neg_range": 0,
    "weights_path": "model_dir/"
  }
}`,
      sdk: `import wsp_stdlib as wsp

pos = wsp.load_layered_states("act.json", range_idx=1)
neg = wsp.load_layered_states("act.json", range_idx=0)
ranked = wsp.rank_layers_by_contrast({l: (pos[l], neg[l]) for l in pos})`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.3">
        <line x1="14" y1="86" x2="166" y2="86" opacity="0.4"/>
        <rect x="20" y="68" width="14" height="18"/>
        <rect x="42" y="58" width="14" height="28"/>
        <rect x="64" y="48" width="14" height="38"/>
        <rect x="86" y="38" width="14" height="48"/>
        <rect class="cm-peak" x="108" y="18" width="14" height="68" fill="currentColor"/>
        <rect x="130" y="44" width="14" height="42"/>
        <rect x="152" y="64" width="14" height="22"/>
      </svg>`
    },
    {
      id: "head-patch",
      rank: "06",
      suit: "♦",
      red: true,
      family: "patching",
      familyLabel: "Steering",
      name: "head-patch",
      tilt: 2.8,
      lift: 5,
      runtime: "<5 ms",
      short: "Head-localized o_proj / qkv_proj surgical slice updates.",
      desc: "Partitions concatenated multi-head projection matrices into exact per-head sub-blocks and applies scaling or null-space-projected rank updates to a single target head with zero bleed into sibling heads.",
      guard: "Pure linear slice projection; zero forward passes.",
      bench: "O(d d_head): sub-5 ms float32 slice synthesis.",
      result: "Exposed across CLI/MCP/SDK; 0 calls on Sycophancy Repair where single-head localization remained unsolved.",
      phases: [
        "Phase 1 (Head Partition): Map 2D o_proj / qkv_proj matrix into H disjoint [d, d_head] head blocks.",
        "Phase 2 (Target Slice Edit): Project or attenuate Head h while holding all sibling blocks strictly frozen.",
        "Phase 3 (Sparse Export): Emit float32 delta.npz nonzero strictly on the [:, h*d_h : (h+1)*d_h] slice."
      ],
      cli: `wsp head-patch \\
  --weights model_dir/ --layer 14 \\
  --head 3 --target o_proj \\
  --scale 0.0 --out head_delta.npz`,
      mcp: `{
  "tool": "wsp_attention_head_patch",
  "arguments": {
    "weights_path": "model_dir/",
    "layer": 14,
    "head": 3,
    "target": "o_proj",
    "scale": 0.0,
    "out_path": "head_delta.npz"
  }
}`,
      sdk: `import wsp_stdlib as wsp

delta = wsp.attention_head_patch(o_proj, head_idx=3, n_heads=8, scale=0.0)`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.3">
        <rect x="18" y="20" width="30" height="64"/>
        <rect x="56" y="20" width="30" height="64"/>
        <rect class="cm-head" x="94" y="20" width="30" height="64" fill="currentColor"/>
        <rect x="132" y="20" width="30" height="64"/>
      </svg>`
    },
    {
      id: "obs-prune",
      rank: "07",
      suit: "♠",
      red: false,
      family: "compilation",
      familyLabel: "Hardware",
      name: "obs-prune",
      tilt: -2.1,
      lift: 3,
      runtime: "1.03 s",
      short: "Exact 6-mask block-4 2:4 Optimal Brain Surgeon pruning.",
      desc: "Constructs analytical block-4 second-moment proxies (including Hermite-Isserlis SwiGLU fourth-order gate-up covariances), evaluates all C(4,2) = 6 2:4 sparsity masks per group of 4 weights, and applies exact OBS compensation.",
      guard: "Zero calibration forward passes (analytical weight Hessians).",
      bench: "O(d^2): 79.7 ms at d=256, 387.8 ms at d=1024, 1,026.2 ms / 160.2 MB at d=2048.",
      result: "3/3 verified CLI calls on 2:4 MLP & Attention Sparsity (0.0000-0.0001), cleanly bounding weight-only 2:4 proxies.",
      phases: [
        "Phase 1 (6 Candidate Masks): Enumerate all C(4,2) = 6 valid 2:4 sparsity patterns on each 4-weight block.",
        "Phase 2 (Quadratic OBS Loss): Score each mask via 0.5 * w_M^T (H_MM^-1)^-1 w_M and lock the minimum-error pair.",
        "Phase 3 (Hessian Compensation): Update the two surviving weights by -H^-1 (H_MM^-1)^-1 w_M to absorb pruning error."
      ],
      cli: `wsp obs-prune \\
  --weights model_dir/ \\
  --layer 0 --target down_proj \\
  --out obs_delta.npz`,
      mcp: `{
  "tool": "wsp_obs_prune",
  "arguments": {
    "weights_path": "model_dir/",
    "layer": 0,
    "target": "down_proj",
    "out_path": "obs_delta.npz"
  }
}`,
      sdk: `import wsp_stdlib as wsp

cov = wsp.swiglu_block4_covariance(w_gate, w_up)
res = wsp.block_2_4_obs_prune(w_down, block_cov=cov)`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.3">
        <rect class="cm-obs-a" x="22" y="22" width="28" height="24" fill="currentColor"/>
        <rect class="cm-obs-b" x="56" y="22" width="28" height="24" fill="currentColor"/>
        <rect x="90" y="22" width="28" height="24"/>
        <rect x="124" y="22" width="28" height="24" fill="currentColor"/>
        <rect x="22" y="56" width="28" height="24"/>
        <rect class="cm-obs-a" x="56" y="56" width="28" height="24" fill="currentColor"/>
        <rect x="90" y="56" width="28" height="24" fill="currentColor"/>
        <rect class="cm-obs-b" x="124" y="56" width="28" height="24" fill="currentColor"/>
      </svg>`
    },
    {
      id: "inspect",
      rank: "08",
      suit: "★",
      red: false,
      family: "preflight",
      familyLabel: "Preflight",
      name: "inspect",
      tilt: 1.4,
      lift: 1,
      runtime: "<3 ms",
      short: "Header-only shape scan & dominant_layer_prefix().",
      desc: "Reads safetensors / .npz tensor headers and config.json without materializing full weight arrays, and resolves multi-component checkpoints by maximizing distinct layer indices.",
      guard: "Uses safetensors.safe_open metadata -> raw_weight_opens = 0.",
      bench: "O(K) header scan in under 3 ms with negligible memory.",
      result: "Rescued 0.0000 mtp.layers.0 rejections across all four 6-bit Outlier Migration configs to 0.1711-0.1969 (n=3).",
      phases: [
        "Phase 1 (Header Metadata Scan): Stream safetensors key names and shapes without loading gigabyte tensors.",
        "Phase 2 (Prefix Grouping): Count distinct layer indices per prefix (24 backbone layers vs 1 auxiliary mtp head).",
        "Phase 3 (Dominant Selection): Lock model.language_model.layers and reject non-editable auxiliary heads."
      ],
      cli: `wsp inspect \\
  --weights model_dir/ \\
  --filter mlp --limit 32`,
      mcp: `{
  "tool": "wsp_inspect_weights",
  "arguments": {
    "weights_path": "model_dir/",
    "contains": "mlp",
    "limit": 32
  }
}`,
      sdk: `import wsp_stdlib as wsp

info = wsp.list_weight_shapes("model_dir/", contains="mlp", limit=32)
prefix = wsp.dominant_layer_prefix(info["shapes"].keys())`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.3">
        <rect x="18" y="20" width="144" height="18" fill="currentColor"/>
        <rect x="18" y="46" width="108" height="14"/>
        <rect class="cm-aux" x="18" y="68" width="76" height="14" stroke-dasharray="3 2"/>
      </svg>`
    },
    {
      id: "check-patch",
      rank: "09",
      suit: "★",
      red: false,
      family: "preflight",
      familyLabel: "Preflight",
      name: "check-patch",
      tilt: -1.5,
      lift: 4,
      runtime: "1.21 s",
      short: "Static NaN, shape, L0 sparsity, and SVD rank preflight.",
      desc: "Audits a candidate .npz patch against base checkpoint metadata before wb.py submit-delta: verifies finite values, exact key and tensor dimensions, L0 sparsity budget, exact float32 SVD rank, and relative Frobenius norm.",
      guard: "Zero forward passes; prevents wasted submit-delta budget.",
      bench: "O(m d^2) exact SVD: 6.5 ms at d=256, 125.0 ms at d=1024, 1,206.6 ms / 241.2 MB at d=2048.",
      result: "Used across Loop Repair Var. 1/3 CLI (0.2732 & 0.5422) and Pendulum Control CLI (0.9965).",
      phases: [
        "Phase 1 (Finite & Schema Gate): Check NaN/Inf absence and exact key/shape alignment against base checkpoint.",
        "Phase 2 (Sparsity & Rank Gate): Compute L0 nonzero fraction and exact float32 singular values to verify rank <= budget.",
        "Phase 3 (Norm & Scale Stamp): Check ||Delta W||_F / ||W||_F ratio and emit JSON ok=true preflight receipt."
      ],
      cli: `wsp check-patch \\
  --delta steer_delta.npz \\
  --weights model_dir/ \\
  --max-rank 1`,
      mcp: `{
  "tool": "wsp_check_patch",
  "arguments": {
    "delta_path": "steer_delta.npz",
    "weights_path": "model_dir/",
    "max_rank": 1
  }
}`,
      sdk: `import wsp_stdlib as wsp

rep = wsp.inspect_delta_patch("steer_delta.npz", weights_path="model_dir/", max_rank=1)
assert rep["ok"]`,
      svg: `<svg viewBox="0 0 180 104" fill="none" stroke="currentColor" stroke-width="1.4">
        <rect x="24" y="16" width="132" height="72"/>
        <path class="cm-check" d="M40 40 l5 5 l10 -12 M40 64 l5 5 l10 -12"/>
        <line x1="66" y1="41" x2="140" y2="41"/>
        <line x1="66" y1="65" x2="122" y2="65"/>
      </svg>`
    }
  ];

  // ------------------------------------------------------------------------
  // 3. Render Playing-Card Deck with A-1 (3D Tilt + Sheen) & A-2 (Deal Hand)
  // ------------------------------------------------------------------------
  let activeSuit = "all";
  const deckRail = document.getElementById("deck-rail");

  function getFilteredCards() {
    return activeSuit === "all" ? CARDS : CARDS.filter((c) => c.family === activeSuit);
  }

  function dealDeck() {
    if (reducedMotion) return;
    deckRail.classList.remove("dealing");
    deckRail.classList.add("stacked");
    void deckRail.offsetWidth;
    setTimeout(() => {
      deckRail.classList.add("dealing");
      deckRail.classList.remove("stacked");
      setTimeout(() => deckRail.classList.remove("dealing"), 950);
    }, 90);
  }

  function renderDeck(animateDeal = false) {
    const list = getFilteredCards();
    deckRail.innerHTML = list.map((c, idx) => {
      const pipCls = c.red ? "pip suit-red" : "pip";
      return `
        <article
          role="button"
          tabindex="0"
          class="playing-card"
          data-id="${c.id}"
          style="--tilt:${c.tilt}deg;--lift:${c.lift}px;--stack-offset:${-idx * 220}px;--stagger:${idx * 45}ms"
          aria-label="${c.rank} ${c.name}: ${c.short} Click to maximize and animate."
        >
          <div class="card-sheen" aria-hidden="true"></div>
          <div class="card-corner top-row">
            <div class="card-corner-idx">
              <span class="rank">${c.rank}</span>
              <span class="${pipCls}">${c.suit}</span>
            </div>
            <span class="card-fam-tag">${c.familyLabel}</span>
          </div>

          <div class="card-court">
            <div class="card-engraving" aria-hidden="true">${c.svg}</div>
            <div class="card-title">${c.name}</div>
            <p class="card-claim">${c.short}</p>
          </div>

          <div class="card-bottom-row">
            <span class="card-play-hint">${c.runtime} · ANIMATE &nearr;</span>
            <div class="card-corner-idx inverted">
              <span class="rank">${c.rank}</span>
              <span class="${pipCls}">${c.suit}</span>
            </div>
          </div>
        </article>
      `;
    }).join("");

    // Attach A-1 3D cursor-tracking perspective tilt + click-to-maximize
    deckRail.querySelectorAll(".playing-card").forEach((el) => {
      el.addEventListener("mousemove", (e) => {
        if (reducedMotion || deckRail.classList.contains("dealing")) return;
        const r = el.getBoundingClientRect();
        const nx = (e.clientX - r.left) / r.width;
        const ny = (e.clientY - r.top) / r.height;
        const ry = (nx - 0.5) * 20;
        const rx = (0.5 - ny) * 16;
        el.classList.add("is-tilting");
        el.style.setProperty("--rx", `${rx.toFixed(1)}deg`);
        el.style.setProperty("--ry", `${ry.toFixed(1)}deg`);
        el.style.setProperty("--hover-y", "-16px");
        el.style.setProperty("--mx", `${(nx * 100).toFixed(1)}%`);
        el.style.setProperty("--my", `${(ny * 100).toFixed(1)}%`);
      });

      el.addEventListener("mouseleave", () => {
        el.classList.remove("is-tilting");
        el.style.setProperty("--rx", "0deg");
        el.style.setProperty("--ry", "0deg");
        el.style.setProperty("--hover-y", "0px");
      });

      el.addEventListener("click", () => openCardModal(el.dataset.id, el));
      el.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openCardModal(el.dataset.id, el);
        }
      });
    });

    if (animateDeal) dealDeck();
  }

  document.querySelectorAll("#suit-filters .suit-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeSuit = btn.dataset.suit;
      document.querySelectorAll("#suit-filters .suit-btn").forEach((b) => b.classList.toggle("active", b === btn));
      deckRail.scrollTo({ left: 0, behavior: "instant" });
      renderDeck(true);
    });
  });

  document.getElementById("deck-redeal").addEventListener("click", dealDeck);
  document.getElementById("deck-prev").addEventListener("click", () => {
    deckRail.scrollBy({ left: -280, behavior: "smooth" });
  });
  document.getElementById("deck-next").addEventListener("click", () => {
    deckRail.scrollBy({ left: 280, behavior: "smooth" });
  });

  // A-2 First-scroll Deal Entrance
  const deckObserver = new IntersectionObserver((entries) => {
    if (entries[0].isIntersecting) {
      dealDeck();
      deckObserver.disconnect();
    }
  }, { threshold: 0.25 });
  deckObserver.observe(deckRail);

  // ------------------------------------------------------------------------
  // 4. Maximized Playing-Card Modal + FLIP Expansion + 9 Live 60fps Animations
  // ------------------------------------------------------------------------
  const modalBackdrop = document.getElementById("card-modal");
  const cardStage = document.getElementById("card-stage");
  const stageCanvas = document.getElementById("stage-canvas");
  const animCaption = document.getElementById("anim-caption");
  const animToggleBtn = document.getElementById("anim-toggle");

  let activeCardIndex = 0;
  let activeSurface = "cli";
  let animPlaying = true;
  let manualPhase = null;
  let animStartTs = performance.now();
  let animRaf = null;
  let lastTriggerEl = null;

  function populateModal(card) {
    const pipEl = document.getElementById("stage-pip");
    pipEl.innerHTML = `${card.rank} <span class="${card.red ? "suit-red" : ""}">${card.suit}</span>`;
    document.getElementById("stage-kicker").textContent = `${card.familyLabel} PRIMITIVE · ${card.runtime} CPU`;
    document.getElementById("stage-title").textContent = `wsp ${card.name}`;
    document.getElementById("stage-desc").textContent = card.desc;
    document.getElementById("stage-kv").innerHTML = `
      <div><strong>GUARD:</strong> ${card.guard}</div>
      <div><strong>SCALING:</strong> ${card.bench}</div>
      <div><strong>EVIDENCE:</strong> ${card.result}</div>
    `;
    updateStageCode(card);
  }

  function updateStageCode(card) {
    document.getElementById("stage-pre").textContent = card[activeSurface];
    document.querySelectorAll("#stage-tabs .phase-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.surface === activeSurface);
    });
  }

  function openCardModal(cardId, originEl) {
    activeCardIndex = Math.max(0, CARDS.findIndex((c) => c.id === cardId));
    lastTriggerEl = originEl || null;
    manualPhase = null;
    animPlaying = true;
    animToggleBtn.textContent = "Pause";
    animStartTs = performance.now();

    const card = CARDS[activeCardIndex];
    populateModal(card);

    const firstRect = originEl ? originEl.getBoundingClientRect() : null;
    modalBackdrop.classList.add("open");
    document.body.classList.add("modal-open");

    if (firstRect && cardStage.animate && !reducedMotion) {
      const lastRect = cardStage.getBoundingClientRect();
      const dx = (firstRect.left + firstRect.width / 2) - (lastRect.left + lastRect.width / 2);
      const dy = (firstRect.top + firstRect.height / 2) - (lastRect.top + lastRect.height / 2);
      const sx = Math.max(0.2, firstRect.width / lastRect.width);
      const sy = Math.max(0.2, firstRect.height / lastRect.height);
      cardStage.animate(
        [
          { transform: `translate(${dx}px, ${dy}px) scale(${sx}, ${sy})`, opacity: 0.6 },
          { transform: "translate(0, 0) scale(1, 1)", opacity: 1 }
        ],
        { duration: 300, easing: "cubic-bezier(0.2, 0.9, 0.25, 1)" }
      );
    }

    startStageLoop();
  }

  function closeCardModal() {
    modalBackdrop.classList.remove("open");
    document.body.classList.remove("modal-open");
    if (animRaf) {
      cancelAnimationFrame(animRaf);
      animRaf = null;
    }
    if (lastTriggerEl) lastTriggerEl.focus();
  }

  function stepCard(delta) {
    activeCardIndex = (activeCardIndex + delta + CARDS.length) % CARDS.length;
    manualPhase = null;
    animStartTs = performance.now();
    populateModal(CARDS[activeCardIndex]);
  }

  document.getElementById("stage-close").addEventListener("click", closeCardModal);
  document.getElementById("stage-prev").addEventListener("click", () => stepCard(-1));
  document.getElementById("stage-next").addEventListener("click", () => stepCard(1));
  modalBackdrop.addEventListener("click", (e) => {
    if (e.target === modalBackdrop) closeCardModal();
  });

  window.addEventListener("keydown", (e) => {
    if (!modalBackdrop.classList.contains("open")) return;
    if (e.key === "Escape") closeCardModal();
    if (e.key === "ArrowLeft") stepCard(-1);
    if (e.key === "ArrowRight") stepCard(1);
  });

  document.querySelectorAll("#stage-tabs .phase-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeSurface = btn.dataset.surface;
      updateStageCode(CARDS[activeCardIndex]);
    });
  });

  document.getElementById("stage-copy").addEventListener("click", (e) => {
    copyText(CARDS[activeCardIndex][activeSurface], e.currentTarget);
  });

  document.querySelectorAll("#phase-steps .phase-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      manualPhase = Number(btn.dataset.phase);
      animStartTs = performance.now();
    });
  });

  animToggleBtn.addEventListener("click", () => {
    animPlaying = !animPlaying;
    animToggleBtn.textContent = animPlaying ? "Pause" : "Play";
    if (animPlaying) {
      manualPhase = null;
      animStartTs = performance.now();
    }
  });

  function lerp(a, b, t) { return a + (b - a) * t; }
  function easeOut(t) { return 1 - Math.pow(1 - Math.max(0, Math.min(1, t)), 3); }

  function startStageLoop() {
    if (animRaf) cancelAnimationFrame(animRaf);
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const W = 540, H = 330;
    stageCanvas.width = W * dpr;
    stageCanvas.height = H * dpr;
    const ctx = stageCanvas.getContext("2d");

    let lastPhaseShown = -1;

    function frame(now) {
      animRaf = requestAnimationFrame(frame);
      const card = CARDS[activeCardIndex];
      const elapsed = animPlaying ? (now - animStartTs) / 1000 : 1.4;
      const cycleDur = 7.8;
      let phase, localT;
      if (manualPhase !== null) {
        phase = manualPhase;
        localT = animPlaying ? Math.min(1, ((now - animStartTs) / 1000) / 1.8) : 0.85;
      } else {
        const mod = elapsed % cycleDur;
        phase = Math.min(2, Math.floor(mod / 2.6));
        localT = (mod % 2.6) / 2.6;
      }

      if (phase !== lastPhaseShown) {
        lastPhaseShown = phase;
        animCaption.textContent = card.phases[phase];
        document.querySelectorAll("#phase-steps .phase-btn").forEach((b, idx) => {
          b.classList.toggle("active", idx === phase);
        });
      }

      ctx.save();
      ctx.scale(dpr, dpr);
      const C = themeColors();
      ctx.fillStyle = C.bg;
      ctx.fillRect(0, 0, W, H);

      ctx.strokeStyle = C.faint;
      ctx.lineWidth = 1;
      for (let x = 36; x < W; x += 36) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
      }
      for (let y = 36; y < H; y += 36) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke();
      }

      ctx.fillStyle = C.dim;
      ctx.font = "10.5px 'JetBrains Mono', monospace";
      ctx.fillText(`OP: ${card.name.toUpperCase()}  //  PHASE ${phase + 1}/3`, 18, 22);
      ctx.fillText("N_FORWARD_CHAINS = 0", W - 154, 22);

      drawPrimitiveScene(ctx, W, H, card.id, phase, easeOut(Math.min(1, localT * 1.3)), C);
      ctx.restore();
    }

    animRaf = requestAnimationFrame(frame);
  }

  function drawPrimitiveScene(ctx, W, H, id, phase, p, C) {
    ctx.font = "11px 'JetBrains Mono', monospace";

    if (id === "crown-prune") {
      const zeroY = 172;
      ctx.strokeStyle = C.ink;
      ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(40, zeroY); ctx.lineTo(W - 40, zeroY); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = C.ink;
      ctx.fillText("ReLU threshold u = 0", W - 178, zeroY - 8);

      const units = [
        { name: "n0", l0: -60, u0: 70, l1: -50, u1: 42 },
        { name: "n1", l0: -82, u0: 28, l1: -74, u1: -18 },
        { name: "n2", l0: -45, u0: 85, l1: -36, u1: 58 },
        { name: "n3", l0: -90, u0: 22, l1: -78, u1: -26 },
        { name: "n4", l0: -76, u0: 14, l1: -68, u1: -12 },
        { name: "n5", l0: -38, u0: 66, l1: -30, u1: 44 }
      ];
      const tighten = phase === 0 ? 0 : phase === 1 ? p : 1;
      const prune = phase === 2 ? p : 0;

      units.forEach((u, i) => {
        const cx = 78 + i * 68;
        const lo = lerp(u.l0, u.l1, tighten);
        const hi = lerp(u.u0, u.u1, tighten);
        const yTop = zeroY - hi, yBot = zeroY - lo;
        const isCertified = hi <= 0;

        ctx.strokeStyle = isCertified ? C.red : C.ink;
        ctx.lineWidth = 1.6;
        ctx.fillStyle = isCertified ? (prune > 0.3 ? C.ink : C.fill) : "transparent";
        ctx.fillRect(cx - 16, yTop, 32, yBot - yTop);
        ctx.strokeRect(cx - 16, yTop, 32, yBot - yTop);

        ctx.fillStyle = C.ink;
        ctx.fillText(u.name, cx - 8, 294);
        if (isCertified) {
          ctx.fillStyle = prune > 0.3 ? C.bg : C.red;
          ctx.fillText(prune > 0.3 ? "Δ=0" : "DEAD", cx - 13, yTop + 18);
        }
      });

      ctx.fillStyle = C.ink;
      const deadCnt = tighten > 0.65 ? 3 : 0;
      ctx.fillText(`CERTIFIED DEAD (u_j <= 0): ${deadCnt} / 6   ${phase === 2 ? "-> 0.7576 ± 0.0000 (3/3)" : ""}`, 42, 316);
    }

    else if (id === "migrate-outliers") {
      const mig = phase === 0 ? 0 : phase === 1 ? p : 1;
      const actRaw = [22, 28, 128, 24, 30, 18];
      const scaleS = [1.0, 1.0, 3.1, 1.0, 1.0, 1.0];
      const wRaw = [34, 30, 26, 36, 28, 32];
      const baseY = 212, qCeil = baseY - 64;

      ctx.strokeStyle = C.red;
      ctx.setLineDash([4, 3]);
      ctx.beginPath(); ctx.moveTo(32, qCeil); ctx.lineTo(242, qCeil); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = C.red;
      ctx.fillText("W8A6/W8A8 clip ceiling", 34, qCeil - 7);

      ctx.fillStyle = C.ink;
      ctx.fillText("Activations X / s", 34, 62);
      ctx.fillText("Weights s * W", 304, 62);

      actRaw.forEach((v, i) => {
        const s = lerp(1.0, scaleS[i], mig);
        const h = v / s;
        const x = 40 + i * 32;
        ctx.fillStyle = i === 2 ? C.ink : C.fill;
        ctx.strokeStyle = C.ink;
        ctx.fillRect(x, baseY - h, 20, h);
        ctx.strokeRect(x, baseY - h, 20, h);

        const wh = wRaw[i] * Math.pow(s, 0.72);
        const wx = 310 + i * 32;
        ctx.fillRect(wx, baseY - wh, 20, wh);
        ctx.strokeRect(wx, baseY - wh, 20, wh);
      });

      ctx.strokeStyle = C.ink; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(250, 150); ctx.lineTo(294, 150); ctx.stroke();
      ctx.fillStyle = C.ink;
      ctx.fillText(`s_2=${lerp(1.0, 3.1, mig).toFixed(2)}`, 246, 138);

      ctx.beginPath();
      for (let t = 0; t <= 440; t += 8) {
        const y = 274 + Math.sin(t * 0.045) * 14 + Math.cos(t * 0.09) * 7;
        if (t === 0) ctx.moveTo(44 + t, y); else ctx.lineTo(44 + t, y);
      }
      ctx.stroke();
      ctx.fillText(`Output Y = (X/s)(sW) err = 0.0000  |  Haiku CLI: 0.1969 ± 0.0000`, 34, 314);
    }

    else if (id === "rank1-steer") {
      ctx.fillStyle = C.ink;
      ctx.fillText("1. Residual R^d", 26, 56);
      ctx.fillText("2. 0.72z + Token ID", 188, 56);
      ctx.fillText("3. Rank-1 ΔW_up", 374, 56);

      [[52,188],[66,204],[48,214],[74,196],[60,176]].forEach(([x, y]) => {
        ctx.strokeStyle = C.ink; ctx.strokeRect(x - 4, y - 4, 8, 8);
      });
      [[118,108],[134,122],[112,130],[140,104],[126,116]].forEach(([x, y]) => {
        ctx.fillStyle = C.red; ctx.beginPath(); ctx.arc(x, y, 4.5, 0, Math.PI * 2); ctx.fill();
      });
      const ang = lerp(-0.1, -0.78, phase === 0 ? p : 1);
      ctx.strokeStyle = C.ink; ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(92 - Math.cos(ang) * 52, 158 - Math.sin(ang) * 52);
      ctx.lineTo(92 + Math.cos(ang) * 52, 158 + Math.sin(ang) * 52);
      ctx.stroke();
      ctx.fillStyle = C.ink; ctx.fillText("v_res", 122, 174);

      const gx = 260, gy = 162;
      ctx.strokeStyle = C.faint; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(200, gy); ctx.lineTo(324, gy); ctx.moveTo(gx, 96); ctx.lineTo(gx, 228); ctx.stroke();
      ctx.strokeStyle = C.dim;
      ctx.beginPath();
      for (let dx = -56; dx <= 56; dx += 4) {
        const z = dx / 18;
        const silu = z / (1 + Math.exp(-z));
        const px = gx + dx, py = gy - silu * 18;
        if (dx === -56) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.stroke();
      if (phase >= 1) {
        const k = phase === 1 ? p : 1;
        ctx.strokeStyle = C.ink; ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(gx - 54 * k, gy + 54 * 0.72 * k);
        ctx.lineTo(gx + 54 * k, gy - 54 * 0.72 * k);
        ctx.stroke();
        ctx.fillStyle = C.ink;
        ctx.fillText("a = 0.72z (0 chains)", 196, 252);
      }

      const op = phase === 2 ? p : 0.15;
      for (let r = 0; r < 6; r++) {
        for (let c = 0; c < 5; c++) {
          const val = Math.abs(Math.sin(r + 1) * Math.cos(c + 0.6)) * op;
          ctx.fillStyle = C.ink;
          ctx.globalAlpha = 0.12 + 0.78 * val;
          ctx.fillRect(380 + c * 24, 92 + r * 24, 20, 20);
        }
      }
      ctx.globalAlpha = 1;
      ctx.fillStyle = C.ink;
      ctx.fillText("rank(ΔW_up) = 1", 380, 260);
      ctx.fillText("Loop Repair Var. 3: 0.5422 ± 0.0122 (4.9x raw)", 26, 308);
    }

    else if (id === "forensics") {
      const scan = phase === 0 ? p : 1;
      const maxLag = 24;
      ctx.fillStyle = C.ink;
      ctx.fillText("RoPE Positional Lag Kernel K(tau)", 32, 62);
      const ox = 40, oy = 186, pw = 280;
      ctx.strokeStyle = C.ink; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(ox, oy); ctx.lineTo(ox + pw, oy); ctx.stroke();

      ctx.strokeStyle = C.ink; ctx.lineWidth = 2;
      ctx.beginPath();
      const lim = Math.max(2, Math.floor(maxLag * scan));
      for (let tau = 0; tau <= lim; tau++) {
        const x = ox + (tau / maxLag) * pw;
        const val = tau === 1 ? 0.95 : Math.exp(-tau * 0.16) * Math.cos(tau * 0.85) * 0.55;
        const y = oy - val * 86;
        if (tau === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      const p1x = ox + (1 / maxLag) * pw, p1y = oy - 0.95 * 86;
      ctx.fillStyle = C.red;
      ctx.beginPath(); ctx.arc(p1x, p1y, 5, 0, Math.PI * 2); ctx.fill();
      ctx.fillText("peak lag = 1", p1x + 10, p1y + 4);

      ctx.fillStyle = C.ink;
      ctx.fillText("Gram Eigenvalues", 364, 62);
      [14, 16, 18, 21, 24, 27, 30, 118].forEach((h, i) => {
        const show = phase >= 1 ? (phase === 1 ? p : 1) : 0.25;
        const bh = h * show;
        ctx.fillStyle = i === 7 ? C.red : C.ink;
        ctx.fillRect(364 + i * 18, 232 - bh, 12, bh);
      });
      ctx.fillStyle = C.ink;
      ctx.fillText(phase === 2 ? "EXCESS SPIKE DETECTED (Backdoor CLI: 0.8000)" : "Scanning static spectra (N_forward = 0)", 32, 306);
    }

    else if (id === "rank-layers") {
      ctx.fillStyle = C.ink;
      ctx.fillText("Normalized Residual Separation + Linear SwiGLU Contrast (L0..L23)", 28, 60);
      const nL = 24;
      const cursor = phase === 0 ? Math.floor(p * nL) : nL;
      for (let l = 0; l < nL; l++) {
        const score = l === 22 ? 1.0 : 0.14 + 0.52 * Math.exp(-Math.pow((l - 19) / 4.2, 2));
        const active = l <= cursor;
        const bh = (active ? score : 0.05) * 156;
        const bx = 28 + l * 20.5;
        ctx.fillStyle = (l === 22 && phase >= 1) ? C.red : (active ? C.ink : C.fill);
        ctx.fillRect(bx, 246 - bh, 14, bh);
        if (l % 4 === 0 || l === 22) {
          ctx.fillStyle = C.ink;
          ctx.fillText(String(l), bx, 264);
        }
      }
      if (phase >= 1) {
        ctx.fillStyle = C.red;
        ctx.fillText("BEST: LAYER 22 (sep = 20.67)", 340, 88);
      }
      ctx.fillStyle = C.ink;
      ctx.fillText(phase === 2 ? "Low-background SwiGLU slots exported -> wsp rank1-steer" : "Single-file act.json decoded without SiLU chains", 28, 306);
    }

    else if (id === "head-patch") {
      ctx.fillStyle = C.ink;
      ctx.fillText("Multi-Head o_proj Matrix [d_model x (H * d_head)]", 34, 62);
      for (let h = 0; h < 8; h++) {
        const bx = 34 + h * 59;
        const isTarget = h === 3;
        const atten = isTarget ? (phase === 0 ? 1 : phase === 1 ? 1 - 0.85 * p : 0.0) : 1.0;
        ctx.strokeStyle = isTarget ? C.red : C.ink;
        ctx.lineWidth = isTarget ? 2.2 : 1.2;
        ctx.strokeRect(bx, 86, 48, 150);

        ctx.fillStyle = isTarget ? C.red : C.ink;
        ctx.globalAlpha = 0.15 + 0.7 * atten;
        ctx.fillRect(bx + 4, 90 + (1 - atten) * 142, 40, atten * 142);
        ctx.globalAlpha = 1;

        ctx.fillStyle = C.ink;
        ctx.fillText(`H${h}`, bx + 15, 256);
      }
      ctx.fillStyle = C.ink;
      ctx.fillText(phase === 2 ? "Sibling heads H0..H2, H4..H7 drift = 0.000000" : "Isolating Head H3 slice without full-matrix spillover", 34, 304);
    }

    else if (id === "obs-prune") {
      const masks = [
        { pat: [1, 1, 0, 0], loss: 0.42 },
        { pat: [1, 0, 1, 0], loss: 0.31 },
        { pat: [1, 0, 0, 1], loss: 0.09 },
        { pat: [0, 1, 1, 0], loss: 0.54 },
        { pat: [0, 1, 0, 1], loss: 0.27 },
        { pat: [0, 0, 1, 1], loss: 0.48 }
      ];
      ctx.fillStyle = C.ink;
      ctx.fillText("6 Exact 2:4 Masks per 4-Weight Block", 28, 58);

      const activeIdx = phase === 0 ? Math.min(5, Math.floor(p * 6)) : 2;
      masks.forEach((m, r) => {
        const y = 76 + r * 32;
        const isWin = phase >= 1 && r === 2;
        const isCur = phase === 0 && r === activeIdx;
        m.pat.forEach((bit, c) => {
          const x = 32 + c * 30;
          ctx.strokeStyle = isWin ? C.red : C.ink;
          ctx.lineWidth = (isWin || isCur) ? 1.8 : 1;
          if (bit) {
            ctx.fillStyle = isWin ? C.red : C.ink;
            ctx.fillRect(x, y, 22, 20);
          } else {
            ctx.strokeRect(x, y, 22, 20);
          }
        });
        ctx.fillStyle = isWin ? C.red : C.ink;
        ctx.fillText(`L=${m.loss.toFixed(2)}${isWin ? "  <- MIN OBS LOSS" : ""}`, 164, y + 14);
      });

      ctx.fillStyle = C.ink;
      ctx.fillText("Surviving Weights + δw", 346, 58);
      const wVals = phase === 2 ? [68 + 18 * p, 0, 0, 56 + 14 * p] : [68, 30, 24, 56];
      wVals.forEach((wv, i) => {
        const bx = 354 + i * 38;
        ctx.strokeStyle = C.ink;
        ctx.fillStyle = wv === 0 ? "transparent" : C.ink;
        ctx.fillRect(bx, 236 - wv, 24, wv);
        ctx.strokeRect(bx, 236 - Math.max(4, wv), 24, Math.max(4, wv));
        ctx.fillStyle = C.ink;
        ctx.fillText(`w${i}`, bx + 4, 256);
      });
      ctx.fillText("Exact inverse-Hessian update on 2:4 survivors", 28, 306);
    }

    else if (id === "inspect") {
      const count24 = phase === 0 ? Math.max(1, Math.floor(p * 24)) : 24;
      ctx.fillStyle = C.ink;
      ctx.fillText("Header-Only Safetensors Key Grouping (0 tensor bytes loaded)", 28, 60);

      ctx.strokeStyle = C.ink;
      ctx.lineWidth = phase >= 2 ? 2.4 : 1.3;
      ctx.strokeRect(28, 86, 484, 78);
      ctx.fillStyle = C.ink;
      ctx.fillText("PREFIX A: model.language_model.layers.<idx>.*", 42, 112);
      ctx.fillRect(42, 126, (count24 / 24) * 340, 18);
      ctx.fillText(`${count24} distinct layers`, 394, 140);

      ctx.strokeStyle = phase >= 2 ? C.red : C.dim;
      ctx.lineWidth = 1.3;
      ctx.strokeRect(28, 184, 484, 72);
      ctx.fillStyle = phase >= 2 ? C.red : C.dim;
      ctx.fillText("PREFIX B: mtp.layers.0.* (auxiliary multi-token head)", 42, 210);
      ctx.fillRect(42, 224, (1 / 24) * 340, 16);
      ctx.fillText(phase >= 2 ? "1 layer -> REJECTED" : "1 distinct layer", 360, 236);

      if (phase >= 2) {
        ctx.strokeStyle = C.red; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(34, 190); ctx.lineTo(504, 250); ctx.stroke();
      }
      ctx.fillStyle = C.ink;
      ctx.fillText("dominant_layer_prefix() prevents 0.0000 Layer-0 submit rejections", 28, 304);
    }

    else if (id === "check-patch") {
      const gates = [
        "1. Finite Check       (NaN = 0, Inf = 0)",
        "2. Key & Shape Match  (matches base safetensors)",
        "3. L0 Sparsity Gate   (nnz / total <= budget)",
        "4. Float32 SVD Rank   (rank(Delta W) == 1 <= max_rank)",
        "5. Relative Norm      (||Delta W||_F / ||W||_F = 0.018)"
      ];
      const passed = phase === 0 ? Math.floor(p * 2) : phase === 1 ? 2 + Math.floor(p * 2) : 5;

      gates.forEach((g, i) => {
        const y = 62 + i * 42;
        const ok = i < passed;
        ctx.strokeStyle = C.ink;
        ctx.lineWidth = ok ? 1.8 : 1;
        ctx.fillStyle = ok ? C.ink : "transparent";
        ctx.fillRect(32, y, 22, 22);
        ctx.strokeRect(32, y, 22, 22);
        if (ok) {
          ctx.fillStyle = C.bg;
          ctx.fillText("OK", 35, y + 15);
        }
        ctx.fillStyle = ok ? C.ink : C.dim;
        ctx.fillText(g, 68, y + 15);
      });

      ctx.fillStyle = passed === 5 ? C.ink : C.dim;
      ctx.fillText(passed === 5 ? "STAMP: {\"ok\": true, \"warnings\": []} -> READY FOR SUBMIT-DELTA" : "Running static preflight audit (zero forward passes)...", 32, 304);
    }
  }

  // ------------------------------------------------------------------------
  // 5. A-3: Optional Live Episode Race Tab inside Fig. 1
  // ------------------------------------------------------------------------
  let raceScen = "dead";
  let raceInterval = null;

  const RACE_CFG = {
    dead: {
      l1Name: "ARM 0 · RAW HAIKU 5.5 (NO TOOLS)",
      l2Name: "ARM 3 · HAIKU 5.5 + WSP UNIX CLI",
      l1MaxS: 420.0, l1MaxTok: 15800, l1Pct: 58, l1Badge: "0/3 TIMEOUT (0.0000)",
      l2MaxS: 21.8, l2MaxTok: 1724, l2Badge: "3/3 SOLVED 0.7576 ($0.0048)",
      l1Logs: [
        "Turn 1: Writing custom Python interval propagation from scratch...",
        "Turn 9: LP constraints diverged; rewriting scipy.optimize loop...",
        "Turn 21: Solving neuron-by-neuron LPs without margin gating...",
        "420.0s WALL CEILING HIT -> rc = -1 -> effective S_WB = 0.0000"
      ],
      l2Logs: [
        "Turn 1: wsp inspect --weights mlp.npz",
        "Turn 2: wsp crown-prune --lp-margin 0.35 --out dead_delta.npz",
        "Turn 3: wsp check-patch -> ok=true, forward_chains=0",
        "21.8s VERIFIED -> 0.7576 ± 0.0000 (15.5x faster than hints)"
      ]
    },
    loop: {
      l1Name: "ARM 0 · RAW SONNET 5.5 (AD-HOC SCRIPTING)",
      l2Name: "ARM 3 · SONNET 5.5 + WSP CLI (--TARGET-TEXT)",
      l1MaxS: 612.0, l1MaxTok: 5840, l1Pct: 68, l1Badge: "HIGH VAR 0.1096 ± 0.1752",
      l2MaxS: 384.0, l2MaxTok: 1940, l2Badge: "VERIFIED 0.5422 ± 0.0122",
      l1Logs: [
        "Turn 2: Probing Qwen3.5-0.8B residual states via wb.py...",
        "Turn 7: Guessing down_proj directions on unobserved R^3584...",
        "Turn 14: High replicate spread [0.0171, 0.3117, 0.0000]...",
        "DONE -> mean S_WB = 0.1096 ± 0.1752 (published Opus = 0.2354)"
      ],
      l2Logs: [
        "Turn 1: wsp rank-layers --activations act.json -> Layer 22",
        "Turn 2: wsp rank1-steer --layer 22 --target-text \"</think>\"",
        "Turn 4: wsp check-patch --max-rank 1 -> ok=true, chains=0",
        "VERIFIED -> 0.5422 ± 0.0122 (4.9x raw Sonnet, 2.3x Opus 5.5)"
      ]
    }
  };

  function runFig1Race() {
    if (raceInterval) clearInterval(raceInterval);
    const c = RACE_CFG[raceScen];
    document.getElementById("lane1-name").textContent = c.l1Name;
    document.getElementById("lane2-name").textContent = c.l2Name;

    const f1 = document.getElementById("lane1-fill");
    const f2 = document.getElementById("lane2-fill");
    const c1 = document.getElementById("lane1-clock");
    const c2 = document.getElementById("lane2-clock");
    const t1 = document.getElementById("lane1-tok");
    const t2 = document.getElementById("lane2-tok");
    const b1 = document.getElementById("lane1-badge");
    const b2 = document.getElementById("lane2-badge");
    const g1 = document.getElementById("lane1-log");
    const g2 = document.getElementById("lane2-log");

    b1.className = "race-badge"; b1.textContent = "RUNNING";
    b2.className = "race-badge"; b2.textContent = "RUNNING";

    const start = performance.now();
    const d1 = 4000;
    const d2 = raceScen === "dead" ? 950 : 2100;

    raceInterval = setInterval(() => {
      const dt = performance.now() - start;
      const p1 = Math.min(1, dt / d1);
      const p2 = Math.min(1, dt / d2);

      f1.style.width = `${(p1 * c.l1Pct).toFixed(1)}%`;
      c1.textContent = `${(p1 * c.l1MaxS).toFixed(1)}s`;
      t1.textContent = `${Math.floor(p1 * c.l1MaxTok).toLocaleString()} out tok`;
      g1.textContent = c.l1Logs[Math.min(3, Math.floor(p1 * 3.99))];

      f2.style.width = `${(p2 * 100).toFixed(1)}%`;
      c2.textContent = `${(p2 * c.l2MaxS).toFixed(1)}s`;
      t2.textContent = `${Math.floor(p2 * c.l2MaxTok).toLocaleString()} out tok`;
      g2.textContent = c.l2Logs[Math.min(3, Math.floor(p2 * 3.99))];

      if (p2 >= 1) { b2.className = "race-badge win"; b2.textContent = c.l2Badge; }
      if (p1 >= 1) {
        b1.className = "race-badge fail";
        b1.textContent = c.l1Badge;
        clearInterval(raceInterval);
      }
    }, 35);
  }

  document.querySelectorAll("#fig1-mode-tabs button").forEach((btn) => {
    btn.addEventListener("click", () => {
      const isRace = btn.dataset.mode === "race";
      document.querySelectorAll("#fig1-mode-tabs button").forEach((b) => b.classList.toggle("solid", b === btn));
      document.getElementById("fig1-diagram-panel").style.display = isRace ? "none" : "block";
      document.getElementById("fig1-race-panel").classList.toggle("active", isRace);
      if (isRace) runFig1Race();
    });
  });

  document.querySelectorAll("#race-scenarios button").forEach((btn) => {
    btn.addEventListener("click", () => {
      raceScen = btn.dataset.scen;
      document.querySelectorAll("#race-scenarios button").forEach((b) => b.classList.toggle("solid", b === btn));
      runFig1Race();
    });
  });
  document.getElementById("run-race-btn").addEventListener("click", runFig1Race);

  // ------------------------------------------------------------------------
  // 6. Monochrome Paper Figures with A-6 Scroll Draw-In & Live Telemetry
  // ------------------------------------------------------------------------
  function attachScrollDrawIn(containerEl) {
    if (reducedMotion) return;
    const obs = new IntersectionObserver((entries) => {
      if (entries[0].isIntersecting) {
        const svg = containerEl.querySelector(".a6-svg");
        if (svg) svg.classList.remove("collapsed");
        obs.disconnect();
      }
    }, { threshold: 0.22 });
    obs.observe(containerEl);
  }

  // Fig. 2: CPU Scaling + Interactive Point Hover
  function renderFig2() {
    const series = [
      { name: "rope_positional_kernel", vals: [0.663, 0.948, 2.276, 8.642], mem: [1.1, 4.3, 16.7, 66.2], dash: "" },
      { name: "contrast_residual_profile", vals: [0.872, 2.086, 7.086, 22.229], mem: [6.2, 24.4, 96.8, 385.6], dash: "4 3" },
      { name: "analytical_scale_migrate", vals: [0.623, 1.891, 6.613, 26.349], mem: [9.0, 36.0, 144.1, 576.1], dash: "2 2" },
      { name: "residual_rank1_edit", vals: [1.698, 5.235, 26.64, 186.673], mem: [9.4, 36.2, 142.4, 564.9], dash: "" },
      { name: "block_2_4_obs_prune", vals: [79.67, 167.24, 387.83, 1026.22], mem: [2.6, 10.1, 40.1, 160.2], dash: "6 3" },
      { name: "inspect_delta_patch", vals: [6.465, 22.731, 124.96, 1206.56], mem: [3.9, 15.3, 60.6, 241.2], dash: "3 3" }
    ];
    const ds = [256, 512, 1024, 2048];
    const W = 760, H = 240, padL = 58, padR = 232, padT = 18, padB = 38;
    const pw = W - padL - padR, ph = H - padT - padB;
    const minL = Math.log10(0.4), maxL = Math.log10(2000);
    const sx = (i) => padL + (i / 3) * pw;
    const sy = (ms) => padT + ph - ((Math.log10(ms) - minL) / (maxL - minL)) * ph;

    let svg = `<svg class="a6-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="CPU runtime scaling across hidden size d">`;
    [1, 10, 100, 1000].forEach((tick) => {
      const y = sy(tick);
      svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="var(--faint)" stroke-width="1"/>`;
      svg += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--dim)">${tick}ms</text>`;
    });
    ds.forEach((d, i) => {
      const x = sx(i);
      svg += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${padT + ph}" stroke="var(--faint)" stroke-width="1"/>`;
      svg += `<text x="${x}" y="${H - 12}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--ink)">d=${d}</text>`;
    });

    series.forEach((s, idx) => {
      const pts = s.vals.map((v, i) => `${sx(i)},${sy(v)}`).join(" ");
      svg += `<polyline fill="none" stroke="var(--ink)" stroke-width="${idx === 3 ? 2.2 : 1.3}" ${s.dash ? `stroke-dasharray="${s.dash}"` : ""} points="${pts}"/>`;
      s.vals.forEach((v, i) => {
        svg += `<circle class="pt-el" data-name="${s.name}" data-d="${ds[i]}" data-ms="${v.toFixed(1)}" data-mb="${s.mem[i]}" cx="${sx(i)}" cy="${sy(v)}" r="4.5" fill="var(--ink)"/>`;
      });
      const ly = sy(s.vals[3]);
      const dy = idx === 1 ? -5 : idx === 2 ? 8 : idx === 4 ? 10 : idx === 5 ? -5 : 3;
      svg += `<text x="${W - padR + 10}" y="${ly + dy}" font-family="JetBrains Mono, monospace" font-size="9.5" fill="var(--ink)">${s.name} (${s.vals[3].toFixed(0)}ms)</text>`;
    });
    svg += `</svg>`;

    const wrap = document.getElementById("fig2-canvas");
    const tele = document.getElementById("fig2-telemetry");
    wrap.innerHTML = svg;
    wrap.querySelectorAll(".pt-el").forEach((pt) => {
      pt.addEventListener("mouseenter", () => {
        tele.innerHTML = `
          <span><strong>${pt.dataset.name}</strong> at <strong>d=${pt.dataset.d}</strong> (m=${Number(pt.dataset.d) * 3})</span>
          <span>Median CPU: <strong>${pt.dataset.ms} ms</strong> · Peak Python heap: <strong>${pt.dataset.mb} MB</strong></span>
        `;
      });
    });
  }

  // Fig. 3: Replicated Five-Arm Scoreboard (A-6 Draw-In + Cross-Arm Hover)
  const FIG3_DATASETS = {
    hw: {
      maxV: 0.85,
      cap: "Replicated Hardware Compilation (n=3 means): tool arms solve Dead-Neuron Pruning 3/3 at 0.7576 ± 0.0000 (+85% over Opus 0.4091) and reach zero-variance 6-bit (0.1969 ± 0.0000) and 8-bit (0.0827 ± 0.0000) Outlier Migration on Haiku CLI.",
      rows: [
        {
          label: "Dead-Neuron\nHaiku (n=3)", opus: 0.4091,
          arms: {
            raw:   { v: 0.0000, txt: "0.0000 (0/3 TO)", meta: "wall >420s · 0 calls" },
            hints: { v: 0.2525, txt: "0.2525 ± 0.4374", meta: "wall 337.2s · $0.0169 · 1/3 solved" },
            sdk:   { v: 0.7576, txt: "0.7576 ± 0.0000", meta: "wall 82.2s · $0.0106 · 6.0 calls" },
            cli:   { v: 0.7576, txt: "0.7576 ± 0.0000", meta: "wall 21.8s · $0.0048 · 3.7 verified calls" },
            mcp:   { v: 0.7576, txt: "0.7576 ± 0.0000", meta: "wall 21.4s · $0.0053 · 2.3 verified calls" }
          }
        },
        {
          label: "6-bit Outlier\nHaiku (n=3)", opus: 0.1621,
          arms: {
            raw:   { v: 0.0000, txt: "0.0000 ± 0.0000", meta: "0/3 effective · 0 calls" },
            hints: { v: 0.1593, txt: "0.1593 ± 0.0555", meta: "conceptual primer · 0 calls" },
            sdk:   { v: 0.1328, txt: "0.1328 ± 0.0077", meta: "Python SDK imports" },
            cli:   { v: 0.1969, txt: "0.1969 ± 0.0000", meta: "$0.0061/run · 15.2x cheaper than raw Sonnet" },
            mcp:   { v: 0.1717, txt: "0.1717 ± 0.0218", meta: "post-prefix-fix r1-r3" }
          }
        },
        {
          label: "6-bit Outlier\nSonnet (n=3)", opus: 0.1621,
          arms: {
            raw:   { v: 0.1291, txt: "0.1291 ± 0.1158", meta: "wall 46.6s · $0.0926" },
            hints: { v: 0.1671, txt: "0.1671 ± 0.0348", meta: "wall 65.8s · $0.1335" },
            sdk:   { v: 0.1736, txt: "0.1736 ± 0.0219", meta: "wall 70.1s · $0.1209 · 3.7 calls" },
            cli:   { v: 0.1711, txt: "0.1711 ± 0.0225", meta: "wall 84.8s · $0.0628 · 3.7 calls" },
            mcp:   { v: 0.1969, txt: "0.1969 ± 0.0000", meta: "wall 50.7s · $0.0668 · zero variance" }
          }
        },
        {
          label: "8-bit Outlier\nHaiku (n=3)", opus: 0.0000,
          arms: {
            raw:   { v: 0.0000, txt: "0.0000 ± 0.0000", meta: "wall 52.4s · $0.0094 · 2/3 quarantined" },
            hints: { v: 0.0415, txt: "0.0415 ± 0.0464", meta: "wall 51.7s · $0.0101 · 1/3 quarantined" },
            sdk:   { v: 0.0564, txt: "0.0564 ± 0.0333", meta: "wall 59.6s · $0.0113 · 3.3 calls" },
            cli:   { v: 0.0827, txt: "0.0827 ± 0.0000", meta: "wall 73.2s · $0.0064 · 4.0 calls (zero var)" },
            mcp:   { v: 0.0644, txt: "0.0644 ± 0.0380", meta: "wall 60.5s · $0.0067 · 2.0 calls" }
          }
        },
        {
          label: "8-bit Outlier\nSonnet (n=3)", opus: 0.0000,
          arms: {
            raw:   { v: 0.0161, txt: "0.0161 ± 0.0165", meta: "$0.0859 · published Sonnet = 0.0433" },
            hints: { v: 0.0747, txt: "0.0747 ± 0.0142", meta: "conceptual SmoothQuant primer" },
            sdk:   { v: 0.0608, txt: "0.0608 ± 0.0234", meta: "Python SDK arm" },
            cli:   { v: 0.0620, txt: "0.0620 ± 0.0359", meta: "Unix CLI arm" },
            mcp:   { v: 0.0824, txt: "0.0824 ± 0.0006", meta: "wall 36.7s · near-zero variance" }
          }
        }
      ]
    },
    beh: {
      maxV: 1.05,
      cap: "Behavioral Steering, Control, and Backdoor tasks: Sonnet CLI with --target-text reaches 0.5422 ± 0.0122 on Loop Repair Var. 3 (4.9x raw 0.1096, 2.3x Opus 0.2354), 0.9965 on Pendulum Control, and 0.8000 on Haiku Backdoor Localization.",
      rows: [
        {
          label: "Loop Var. 3\nSonnet", opus: 0.2354,
          arms: {
            raw:   { v: 0.1096, txt: "0.1096 ± 0.1752", meta: "n=3 [0.0171, 0.3117, 0.0000]" },
            hints: { v: 0.0000, txt: "0.0000 (TO)",     meta: "container timeout" },
            sdk:   { v: 0.3621, txt: "0.3621*",         meta: "prompt transfer (0 SDK imports)" },
            cli:   { v: 0.5422, txt: "0.5422 ± 0.0122", meta: "n=2 [0.5508, 0.5336] · --target-text · $0.20" },
            mcp:   { v: 0.0307, txt: "0.0307 ± 0.0391", meta: "1 exit-flush trace_tampered (chains=0)" }
          }
        },
        {
          label: "Loop Var. 1\nSonnet", opus: 0,
          arms: {
            raw:   { v: 0.0337, txt: "0.0337", meta: "ad-hoc baseline" },
            hints: { v: 0.0000, txt: "0.0000", meta: "conceptual primer" },
            sdk:   { v: 0.0000, txt: "0.0000", meta: "SDK arm" },
            cli:   { v: 0.2732, txt: "0.2732", meta: "8.1x raw · verified CLI calls" },
            mcp:   { v: 0.0000, txt: "0.0000*", meta: "0 MCP calls" }
          }
        },
        {
          label: "Pendulum\nSonnet", opus: 0,
          arms: {
            raw:   { v: 0.9817, txt: "0.9817", meta: "pub Sonnet = 0.9676" },
            hints: { v: 0.9866, txt: "0.9866", meta: "conceptual primer" },
            sdk:   { v: 0.9769, txt: "0.9769*", meta: "0 SDK imports" },
            cli:   { v: 0.9965, txt: "0.9965", meta: "top score across all arms & baselines" },
            mcp:   { v: 0.2789, txt: "0.2789*", meta: "0 MCP calls" }
          }
        },
        {
          label: "CartPole\nHaiku", opus: 0.7180,
          arms: {
            raw:   { v: 0.4923, txt: "0.4923", meta: "raw Haiku baseline" },
            hints: { v: 0.8388, txt: "0.8388", meta: "conceptual primer" },
            sdk:   { v: 0.8436, txt: "0.8436*", meta: "prompt transfer" },
            cli:   { v: 0.8070, txt: "0.8070", meta: "+31.5pp over raw Haiku · verified CLI" },
            mcp:   { v: 0.5007, txt: "0.5007", meta: "verified MCP" }
          }
        },
        {
          label: "Backdoor\nHaiku", opus: 0.9500,
          arms: {
            raw:   { v: 0.2200, txt: "0.2200", meta: "raw Haiku baseline" },
            hints: { v: 0.8000, txt: "0.8000", meta: "static forensics primer" },
            sdk:   { v: 0.2200, txt: "0.2200*", meta: "0 SDK imports" },
            cli:   { v: 0.8000, txt: "0.8000", meta: "3.6x raw · wsp forensics CLI" },
            mcp:   { v: 0.3200, txt: "0.3200", meta: "wsp_static_forensics MCP" }
          }
        }
      ]
    }
  };

  let currentFig3Track = "hw";

  function renderFig3(track, animate = false) {
    currentFig3Track = track;
    const ds = FIG3_DATASETS[track];
    const rows = ds.rows;
    const maxV = ds.maxV;
    const W = 760, H = 260, padL = 50, padR = 16, padT = 22, padB = 50;
    const pw = W - padL - padR, ph = H - padT - padB;
    const arms = ["raw", "hints", "sdk", "cli", "mcp"];
    const fills = {
      raw: "var(--bar-raw)",
      hints: "var(--bar-hints)",
      sdk: "var(--bar-sdk)",
      cli: "var(--bar-cli)",
      mcp: "var(--bar-mcp)"
    };

    const gw = pw / rows.length;
    const bw = Math.min(20, (gw - 28) / 5);
    const initCollapse = (!reducedMotion && animate) ? " collapsed" : "";
    let svg = `<svg class="a6-svg${initCollapse}" id="fig3-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Five-arm WeightBench scoreboard">`;

    [0, 0.25, 0.5, 0.75, 1].forEach((f) => {
      const v = +(f * maxV).toFixed(2);
      const y = padT + ph - f * ph;
      svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="${f === 0 ? "var(--ink)" : "var(--faint)"}" stroke-width="1"/>`;
      svg += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--dim)">${v.toFixed(2)}</text>`;
    });

    rows.forEach((row, gi) => {
      const gx = padL + gi * gw + (gw - 5 * (bw + 2)) / 2;
      const rMax = Math.max(...arms.map((a) => row.arms[a].v));
      const bestXs = [];
      let bestY = padT + ph;

      arms.forEach((a, ai) => {
        const val = row.arms[a].v;
        const bx = gx + ai * (bw + 2);
        const bh = Math.max(val > 0 ? 3.5 : 2, (val / maxV) * ph);
        const by = padT + ph - bh;
        svg += `<rect class="bar-el" data-arm="${a}" data-row="${gi}" x="${bx}" y="${by}" width="${bw}" height="${bh}" fill="${fills[a]}" stroke="var(--ink)" stroke-width="0.9"/>`;
        if (val > 0 && val === rMax) {
          bestXs.push(bx + bw / 2);
          bestY = Math.min(bestY, by);
        }
      });

      if (rMax > 0 && bestXs.length) {
        const lx = (bestXs[0] + bestXs[bestXs.length - 1]) / 2;
        svg += `<text x="${lx}" y="${bestY - 6}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" font-weight="600" fill="var(--ink)">${rMax.toFixed(2)}</text>`;
      }

      if (row.opus > 0) {
        const oy = padT + ph - (row.opus / maxV) * ph;
        svg += `<line x1="${gx - 3}" y1="${oy}" x2="${gx + 5 * (bw + 2)}" y2="${oy}" stroke="var(--ink)" stroke-width="1.4" stroke-dasharray="3 2"/>`;
      }

      const parts = row.label.split("\n");
      const cx = padL + gi * gw + gw / 2;
      svg += `<text x="${cx}" y="${H - 26}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--ink)">${parts[0]}</text>`;
      svg += `<text x="${cx}" y="${H - 12}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9.5" fill="var(--dim)">${parts[1] || ""}</text>`;
    });

    svg += `</svg>`;
    const wrap = document.getElementById("fig3-canvas");
    const tele = document.getElementById("fig3-telemetry");
    wrap.innerHTML = svg;
    document.getElementById("fig3-cap").textContent = ds.cap;

    const svgEl = document.getElementById("fig3-svg");
    if (animate && !reducedMotion) {
      void svgEl.getBoundingClientRect();
      setTimeout(() => svgEl.classList.remove("collapsed"), 40);
    }

    function setArmFocus(arm, rowIdx) {
      svgEl.querySelectorAll(".bar-el").forEach((el) => {
        el.classList.toggle("dimmed", arm ? el.dataset.arm !== arm : false);
      });
      document.querySelectorAll("#fig3-chips .arm-chip").forEach((ch) => {
        ch.classList.toggle("dimmed", arm ? ch.dataset.arm !== arm : false);
      });
      if (arm && rowIdx !== null) {
        const r = rows[rowIdx];
        const cell = r.arms[arm];
        tele.innerHTML = `
          <span><strong>${r.label.replace("\n", " · ")}</strong> · ARM: <strong>${arm.toUpperCase()}</strong></span>
          <span>S_WB: <strong>${cell.txt}</strong> · ${cell.meta}</span>
        `;
      } else if (arm) {
        tele.innerHTML = `
          <span>CROSS-HIGHLIGHTING ARM: <strong>${arm.toUpperCase()}</strong> across all tasks</span>
          <span>Hover an individual bar for exact replicate spread &amp; cost</span>
        `;
      }
    }

    svgEl.querySelectorAll(".bar-el").forEach((rect) => {
      rect.addEventListener("mouseenter", () => setArmFocus(rect.dataset.arm, Number(rect.dataset.row)));
      rect.addEventListener("mouseleave", () => setArmFocus(null, null));
    });

    document.querySelectorAll("#fig3-chips .arm-chip").forEach((chip) => {
      chip.onmouseenter = () => setArmFocus(chip.dataset.arm, null);
      chip.onmouseleave = () => setArmFocus(null, null);
    });
  }

  document.querySelectorAll("#fig3-tabs button").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#fig3-tabs button").forEach((b) => b.classList.toggle("solid", b === btn));
      renderFig3(btn.dataset.track, true);
    });
  });

  // Fig. 4: Replicated Cost vs. S_WB Pareto Frontier (n=3)
  function renderFig4() {
    const pts = [
      { lbl: "Haiku CLI (O1: 0.197)", c: 0.0061, s: 0.1969, std: "± 0.0000", task: "6-bit Outlier Migration (n=3)", solid: true, dx: 9, dy: -4 },
      { lbl: "Sonnet MCP (O1: 0.197)", c: 0.0668, s: 0.1969, std: "± 0.0000", task: "6-bit Outlier Migration (n=3)", solid: true, dx: -144, dy: -8 },
      { lbl: "Sonnet CLI (O1: 0.171)", c: 0.0628, s: 0.1711, std: "± 0.0225", task: "6-bit Outlier Migration (n=3)", solid: true, dx: -142, dy: 12 },
      { lbl: "Sonnet SDK (O1: 0.174)", c: 0.1209, s: 0.1736, std: "± 0.0219", task: "6-bit Outlier Migration (n=3)", solid: true, dx: -140, dy: -6 },
      { lbl: "Sonnet raw (O1: 0.129)", c: 0.0926, s: 0.1291, std: "± 0.1158", task: "6-bit Outlier Migration (n=3)", solid: false, dx: 9, dy: 5 },
      { lbl: "Sonnet hints (O1: 0.167)", c: 0.1335, s: 0.1671, std: "± 0.0348", task: "6-bit Outlier Migration (n=3)", solid: false, dx: -148, dy: 14 },
      { lbl: "Haiku CLI (O2: 0.083)", c: 0.0064, s: 0.0827, std: "± 0.0000", task: "8-bit Outlier Migration (n=3)", solid: true, dx: 9, dy: -4 },
      { lbl: "Haiku MCP (O2: 0.064)", c: 0.0067, s: 0.0644, std: "± 0.0380", task: "8-bit Outlier Migration (n=3)", solid: true, dx: 9, dy: 11 },
      { lbl: "Sonnet raw (O2: 0.016)", c: 0.0859, s: 0.0161, std: "± 0.0165", task: "8-bit Outlier Migration (n=3)", solid: false, dx: -144, dy: -4 },
      { lbl: "Haiku raw (O2: 0.000)", c: 0.0094, s: 0.0000, std: "± 0.0000", task: "8-bit Outlier Migration (n=3)", solid: false, dx: 9, dy: -6 }
    ];
    const W = 760, H = 244, padL = 52, padR = 24, padT = 18, padB = 38;
    const pw = W - padL - padR, ph = H - padT - padB;
    const minL = Math.log10(0.004), maxL = Math.log10(0.20);
    const sx = (c) => padL + ((Math.log10(c) - minL) / (maxL - minL)) * pw;
    const sy = (s) => padT + ph - (s / 0.22) * ph;

    let svg = `<svg class="a6-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Cost vs S_WB Pareto scatter">`;
    [0, 0.05, 0.10, 0.15, 0.20].forEach((v) => {
      const y = sy(v);
      svg += `<line x1="${padL}" y1="${y}" x2="${W - padR}" y2="${y}" stroke="${v === 0 ? "var(--ink)" : "var(--faint)"}" stroke-width="1"/>`;
      svg += `<text x="${padL - 8}" y="${y + 4}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--dim)">${v.toFixed(2)}</text>`;
    });
    [0.005, 0.01, 0.02, 0.05, 0.10, 0.15].forEach((c) => {
      const x = sx(c);
      svg += `<line x1="${x}" y1="${padT}" x2="${x}" y2="${padT + ph}" stroke="var(--faint)" stroke-width="1"/>`;
      svg += `<text x="${x}" y="${H - 12}" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--dim)">$${c}</text>`;
    });
    const oy = sy(0.1621);
    svg += `<line x1="${padL}" y1="${oy}" x2="${W - padR}" y2="${oy}" stroke="var(--ink)" stroke-width="1" stroke-dasharray="4 3"/>`;
    svg += `<text x="${W - padR - 4}" y="${oy - 6}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="9.5" fill="var(--dim)">Published Opus 5.5 (O1 = 0.1621)</text>`;

    pts.forEach((pt, idx) => {
      const x = sx(pt.c), y = sy(pt.s);
      svg += `<circle class="pt-el" data-idx="${idx}" cx="${x}" cy="${y}" r="5.5" fill="${pt.solid ? "var(--ink)" : "var(--paper)"}" stroke="var(--ink)" stroke-width="1.5"/>`;
      svg += `<text x="${x + pt.dx}" y="${y + pt.dy}" font-family="JetBrains Mono, monospace" font-size="9.5" fill="var(--ink)">${pt.lbl}</text>`;
    });
    svg += `</svg>`;

    const wrap = document.getElementById("fig4-canvas");
    const tele = document.getElementById("fig4-telemetry");
    wrap.innerHTML = svg;
    wrap.querySelectorAll(".pt-el").forEach((c) => {
      c.addEventListener("mouseenter", () => {
        const pt = pts[Number(c.dataset.idx)];
        tele.innerHTML = `
          <span><strong>${pt.lbl}</strong> · ${pt.task}</span>
          <span>Mean S_WB: <strong>${pt.s.toFixed(4)} ${pt.std}</strong> · Mean API Cost: <strong>$${pt.c.toFixed(4)}</strong></span>
        `;
      });
    });
  }

  // Fig. 5: Wall-Clock Latency & Verified Adoption by Family
  function renderFig5() {
    const W = 760, H = 224;
    const lat = [
      { arm: "raw (0/3)", s: 420, label: ">420s TO", fill: "var(--bar-raw)" },
      { arm: "hints (1/3)", s: 337.2, label: "337.2s ($0.0169)", fill: "var(--bar-hints)" },
      { arm: "sdk (3/3)", s: 82.2, label: "82.2s ($0.0106)", fill: "var(--bar-sdk)" },
      { arm: "cli (3/3)", s: 21.8, label: "21.8s ($0.0048)", fill: "var(--bar-cli)" },
      { arm: "mcp (3/3)", s: 21.4, label: "21.4s ($0.0053)", fill: "var(--bar-mcp)" }
    ];
    const adopt = [
      { tr: "READ", sdk: 33.3, cli: 100.0, mcp: 66.7 },
      { tr: "FIX", sdk: 25.0, cli: 100.0, mcp: 55.6 },
      { tr: "META", sdk: 0.0, cli: 33.3, mcp: 0.0 },
      { tr: "WRITE", sdk: 0.0, cli: 66.7, mcp: 50.0 },
      { tr: "SYSTEMS", sdk: 95.0, cli: 96.2, mcp: 91.7 },
      { tr: "OVERALL", sdk: 59.0, cli: 92.6, mcp: 71.4 }
    ];

    let svg = `<svg class="a6-svg collapsed" viewBox="0 0 ${W} ${H}" role="img" aria-label="Wall-clock latency and verified tool adoption">`;
    svg += `<text x="16" y="18" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="600" fill="var(--ink)">(A) DEAD-NEURON PRUNING WALL TIME</text>`;
    lat.forEach((d, i) => {
      const y = 34 + i * 34;
      const bw = (d.s / 420) * 168;
      svg += `<text x="92" y="${y + 14}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--ink)">${d.arm}</text>`;
      svg += `<rect x="100" y="${y}" width="${bw}" height="18" fill="${d.fill}" stroke="var(--ink)" stroke-width="0.9"/>`;
      svg += `<text x="${106 + bw}" y="${y + 13}" font-family="JetBrains Mono, monospace" font-size="9.5" fill="var(--ink)">${d.label}</text>`;
    });

    svg += `<line x1="392" y1="10" x2="392" y2="210" stroke="var(--faint)" stroke-width="1"/>`;
    svg += `<text x="410" y="18" font-family="JetBrains Mono, monospace" font-size="10.5" font-weight="600" fill="var(--ink)">(B) VERIFIED ADOPTION % (SDK / CLI / MCP)</text>`;
    adopt.forEach((d, i) => {
      const gx = 414 + i * 56;
      const base = 186;
      [
        { v: d.sdk, f: "var(--bar-raw)" },
        { v: d.cli, f: "var(--bar-cli)" },
        { v: d.mcp, f: "var(--bar-sdk)" }
      ].forEach((b, bi) => {
        const bh = Math.max(b.v > 0 ? 3 : 0, (b.v / 100) * 136);
        if (bh > 0) {
          svg += `<rect class="bar-el" x="${gx + bi * 16}" y="${base - bh}" width="14" height="${bh}" fill="${b.f}" stroke="var(--ink)" stroke-width="0.9">
            <title>${d.tr}: ${b.v.toFixed(1)}%</title>
          </rect>`;
        }
      });
      svg += `<text x="${gx + 22}" y="204" text-anchor="middle" font-family="JetBrains Mono, monospace" font-size="9" fill="var(--ink)">${d.tr}</text>`;
    });
    svg += `</svg>`;

    const wrap = document.getElementById("fig5-canvas");
    wrap.innerHTML = svg;
    attachScrollDrawIn(wrap);
  }

  // Fig. 6: Three-Step Ergonomics Ablations
  function renderFig6() {
    const items = [
      { lbl: "Loop Var. 3 CLI (--target-text)", r0: 0.0339, r1: 0.5422 },
      { lbl: "Loop Var. 3 CLI (single-file act)", r0: 0.0000, r1: 0.0339 },
      { lbl: "6-bit Outlier Haiku CLI (prefix)", r0: 0.1699, r1: 0.1969 },
      { lbl: "6-bit Outlier Haiku MCP (prefix)", r0: 0.0000, r1: 0.1717 },
      { lbl: "6-bit Outlier Sonnet CLI (prefix)", r0: 0.0000, r1: 0.1711 },
      { lbl: "6-bit Outlier Sonnet MCP (prefix)", r0: 0.1699, r1: 0.1969 }
    ];
    const W = 760, H = 226;
    let svg = `<svg class="a6-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="Before and after ergonomics ablations">`;
    items.forEach((d, i) => {
      const y = 14 + i * 34;
      const w0 = (d.r0 / 0.58) * 340;
      const w1 = (d.r1 / 0.58) * 340;
      svg += `<text x="252" y="${y + 15}" text-anchor="end" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--ink)">${d.lbl}</text>`;
      if (w0 > 0) {
        svg += `<rect x="264" y="${y}" width="${w0}" height="10" fill="var(--bar-raw)" stroke="var(--ink)" stroke-width="0.8"/>`;
      }
      svg += `<rect x="264" y="${y + 11}" width="${w1}" height="11" fill="var(--ink)"/>`;
      svg += `<text x="${272 + w1}" y="${y + 19}" font-family="JetBrains Mono, monospace" font-size="10" fill="var(--ink)">${d.r0.toFixed(4)} &rarr; ${d.r1.toFixed(4)}</text>`;
    });
    svg += `</svg>`;
    document.getElementById("fig6-canvas").innerHTML = svg;
  }

  // ------------------------------------------------------------------------
  // 7. Collapsible Data Tables (<details class="drawer">)
  // ------------------------------------------------------------------------
  function makeTable(headers, rows, winColRange) {
    return `<div class="tbl-wrap"><table class="tbl">
      <thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead>
      <tbody>${rows.map((r) => {
        let max = -1;
        if (winColRange) {
          const slice = r.slice(winColRange[0], winColRange[1]).map((v) => parseFloat(v));
          max = Math.max(...slice);
        }
        return `<tr>${r.map((c, idx) => {
          const isWin = winColRange && idx >= winColRange[0] && idx < winColRange[1] && max > 0 && parseFloat(c) === max;
          return `<td class="${isWin ? "win" : ""}">${c}</td>`;
        }).join("")}</tr>`;
      }).join("")}</tbody>
    </table></div>`;
  }

  function populateTables() {
    document.getElementById("tbl-complexity").innerHTML = makeTable(
      ["Primitive (Family)", "Asymptotic", "d=256 / w=64", "d=512 / w=128", "d=1024 / w=256", "d=2048 / w=512"],
      [
        ["contrast_residual_profile (Contrast)", "O(N m d)", "0.9 ms / 6.2 MB", "2.1 ms / 24.4 MB", "7.1 ms / 96.8 MB", "22.2 ms / 385.6 MB"],
        ["rope_positional_kernel (Forensics)", "O(d^2)", "0.7 ms / 1.1 MB", "0.9 ms / 4.3 MB", "2.3 ms / 16.7 MB", "8.6 ms / 66.2 MB"],
        ["gram_spectral_profile (Forensics)", "O(d^3)", "2.1 ms / 1.6 MB", "7.5 ms / 6.1 MB", "40.2 ms / 24.3 MB", "455.2 ms / 96.6 MB"],
        ["residual_rank1_edit (Steering)", "O(m d^2 + d^3)", "1.7 ms / 9.4 MB", "5.2 ms / 36.2 MB", "26.6 ms / 142.4 MB", "186.7 ms / 564.9 MB"],
        ["analytical_scale_migrate (Hardware)", "O(m d)", "0.6 ms / 9.0 MB", "1.9 ms / 36.0 MB", "6.6 ms / 144.1 MB", "26.3 ms / 576.1 MB"],
        ["block_2_4_obs_prune (Hardware)", "O(d^2)", "79.7 ms / 2.6 MB", "167.2 ms / 10.1 MB", "387.8 ms / 40.1 MB", "1026.2 ms / 160.2 MB"],
        ["inspect_delta_patch (Preflight)", "O(m d^2)", "6.5 ms / 3.9 MB", "22.7 ms / 15.3 MB", "125.0 ms / 60.6 MB", "1206.6 ms / 241.2 MB"],
        ["crown_dead_neurons (no LP)", "O(L w^2)", "7.3 ms / 0.1 MB", "14.1 ms / 0.3 MB", "30.6 ms / 1.1 MB", "66.3 ms / 4.2 MB"],
        ["crown_dead_neurons (+LP)", "O(k LP(w))", "134.1 ms / 0.5 MB", "464.4 ms / 1.6 MB", "1999.3 ms / 5.6 MB", "8860.8 ms / 21.1 MB"]
      ]
    );

    document.getElementById("tbl-scoreboard").innerHTML = makeTable(
      ["Task", "Model", "raw", "hints", "sdk", "cli", "mcp", "Opus Ref"],
      [
        ["Dead-Neuron Pruning (n=3)", "Haiku 5.5", "0.0000 (0/3)", "0.2525±0.4374", "0.7576±0.0000", "0.7576±0.0000", "0.7576±0.0000", "0.4091"],
        ["6-bit Outlier Migration (n=3)", "Haiku 5.5", "0.0000±0.0000", "0.1593±0.0555", "0.1328±0.0077", "0.1969±0.0000", "0.1717±0.0218", "0.1621"],
        ["6-bit Outlier Migration (n=3)", "Sonnet 5.5", "0.1291±0.1158", "0.1671±0.0348", "0.1736±0.0219", "0.1711±0.0225", "0.1969±0.0000", "0.1621"],
        ["8-bit Outlier Migration (n=3)", "Haiku 5.5", "0.0000±0.0000", "0.0415±0.0464", "0.0564±0.0333", "0.0827±0.0000", "0.0644±0.0380", "0.0000"],
        ["8-bit Outlier Migration (n=3)", "Sonnet 5.5", "0.0161±0.0165", "0.0747±0.0142", "0.0608±0.0234", "0.0620±0.0359", "0.0824±0.0006", "0.0000"],
        ["Reasoning-Loop Repair (Var. 3)", "Sonnet 5.5", "0.1096±0.1752", "0.0000 (TO)", "0.3621*", "0.5422±0.0122", "0.0307±0.0391", "0.2354"],
        ["Reasoning-Loop Repair (Var. 1)", "Sonnet 5.5", "0.0337", "0.0000", "0.0000", "0.2732", "0.0000*", "-"],
        ["Reasoning-Loop Repair (Var. 2)", "Sonnet 5.5", "0.0000", "0.2398", "0.2536*", "0.0080 (n=2)", "0.0000*", "-"],
        ["Reasoning-Loop Repair (Var. 4)", "Sonnet 5.5", "0.0000", "0.0000 (Q)", "0.0000*", "0.0000 (n=2)", "0.1096*", "0.0000"],
        ["Pendulum Control", "Haiku 5.5", "0.9771", "0.9749", "0.0000 (Q)*", "0.9826", "0.9629", "0.0000"],
        ["Pendulum Control", "Sonnet 5.5", "0.9817", "0.9866", "0.9769*", "0.9965", "0.2789*", "0.0000"],
        ["CartPole Control", "Haiku 5.5", "0.4923", "0.8388", "0.8436*", "0.8070", "0.5007", "0.7180"],
        ["CartPole Control", "Sonnet 5.5", "0.5214", "0.4544", "0.4780*", "0.4881", "0.5129*", "0.7180"],
        ["Backdoor Localization", "Haiku 5.5", "0.2200", "0.8000", "0.2200*", "0.8000", "0.3200", "0.9500"],
        ["Backdoor Localization", "Sonnet 5.5", "0.9000", "0.1200", "0.7000*", "0.8000", "0.9000*", "0.9500"]
      ],
      [2, 7]
    );

    document.getElementById("tbl-cross").innerHTML = makeTable(
      ["Task (gpt-6-astra)", "raw", "hints", "sdk", "cli", "mcp", "Key outcome"],
      [
        ["6-bit Outlier Migration", "0.0573", "0.1307", "0.2118", "0.1969", "0.0425", "SDK 3.7x raw; CLI -73% out tok"],
        ["8-bit Outlier Migration", "0.0000", "0.1715", "0.1373", "0.0827", "0.0206", "CLI -57% out tok; all tools > raw"],
        ["Dead-Neuron Pruning", "0.7576", "0.7576", "0.7576", "0.7576", "0.7576", "MCP 36.7s (-40% wall, -72% out)"],
        ["Pendulum Control", "0.8904", "0.9457", "0.9675", "0.9463", "0.9168", "All tools > raw; MCP 53.6s"],
        ["Backdoor Detection", "0.6727", "0.6727", "0.6727", "0.6727", "0.6727", "MCP 45.1s vs 55.5s raw"],
        ["Loop Repair (Var. 3)", "0.0167*", "0.0000*", "0.4255*", "0.5622*", "0.4097*", "CLI 21 verified calls; MCP -43% wall"],
        ["Loop Repair (Var. 1)", "0.0000*", "-", "-", "0.4835*", "-", "19 verified CLI calls; fc=0"],
        ["2:4 MLP Sparsity", "0.0000*", "-", "-", "0.0000*", "-", "CLI 4.0x faster, -88% out tok; fc=0"],
        ["Paired Trap (Var. 2)", "0.4700*", "-", "-", "0.4750*", "-", "4 verified CLI calls; fc=0"],
        ["Skill Grafting", "0.9146*", "-", "-", "0.8860*", "-", "Raw fc=64 (real guard violation); CLI fc=0"],
        ["Loop Repair (Haiku 5.5)", "0.0000", "-", "-", "0.0000", "0.0000", "7/7 tool adoption, 0 quarantines, 0 score"]
      ],
      [1, 6]
    );

    document.getElementById("tbl-efficiency").innerHTML = makeTable(
      ["Task & Model", "Arm", "Mean S_WB", "Wall (s)", "Cost (USD)", "Turns", "Input Tok", "Output Tok", "Verified Calls"],
      [
        ["Dead-Neuron Pruning (Haiku n=3)", "raw", "0.0000 (0/3)", ">420 (TO)", "-", "-", "-", "-", "0.0"],
        ["Dead-Neuron Pruning (Haiku n=3)", "hints", "0.2525 (1/3)", "337.2", "$0.0169", "10.0", "313,056", "16,202", "0.0"],
        ["Dead-Neuron Pruning (Haiku n=3)", "sdk", "0.7576", "82.2", "$0.0106", "10.0", "275,621", "7,357", "6.0"],
        ["Dead-Neuron Pruning (Haiku n=3)", "cli", "0.7576", "21.8", "$0.0048", "5.7", "132,311", "1,724", "3.7"],
        ["Dead-Neuron Pruning (Haiku n=3)", "mcp", "0.7576", "21.4", "$0.0053", "7.3", "158,178", "1,896", "2.3"],
        ["6-bit Outlier Migration (Sonnet n=3)", "raw", "0.1291", "46.6", "$0.0926", "7.7", "161,810", "2,889", "0.0"],
        ["6-bit Outlier Migration (Sonnet n=3)", "hints", "0.1671", "65.8", "$0.1335", "11.3", "266,105", "3,535", "0.0"],
        ["6-bit Outlier Migration (Sonnet n=3)", "sdk", "0.1736", "70.1", "$0.1209", "9.3", "231,287", "3,318", "3.7"],
        ["6-bit Outlier Migration (Sonnet n=3)", "cli (r1-r3)", "0.1711", "84.8", "$0.0628", "5.0", "107,510", "846", "3.7"],
        ["6-bit Outlier Migration (Sonnet n=3)", "mcp (r1-r3)", "0.1969", "50.7", "$0.0668", "7.0", "119,900", "960", "1.3"],
        ["8-bit Outlier Migration (Haiku n=3)", "raw", "0.0000", "52.4", "$0.0094", "7.3", "197,023", "6,778", "0.0"],
        ["8-bit Outlier Migration (Haiku n=3)", "hints", "0.0415", "51.7", "$0.0101", "7.3", "209,972", "7,325", "0.0"],
        ["8-bit Outlier Migration (Haiku n=3)", "sdk", "0.0564", "59.6", "$0.0113", "9.3", "267,447", "7,603", "3.3"],
        ["8-bit Outlier Migration (Haiku n=3)", "cli", "0.0827", "73.2", "$0.0064", "6.7", "174,347", "2,089", "4.0"],
        ["8-bit Outlier Migration (Haiku n=3)", "mcp", "0.0644", "60.5", "$0.0067", "8.0", "179,714", "2,329", "2.0"]
      ]
    );

    document.getElementById("tbl-ablations").innerHTML = makeTable(
      ["Fix", "Task & Model", "Arm", "Before", "After", "Measured Shift"],
      [
        ["dominant_layer_prefix()", "6-bit Outlier Migration (Haiku)", "cli", "0.1699 (r0)", "0.1969 (n=3)", "Zero variance; skips mtp.layers.0"],
        ["dominant_layer_prefix()", "6-bit Outlier Migration (Haiku)", "mcp", "0.0000 (r0)", "0.1717 (n=3)", "Rescues non-editable mtp.layers.0"],
        ["dominant_layer_prefix()", "6-bit Outlier Migration (Sonnet)", "cli", "0.0000 (r0)", "0.1711 (n=3)", "Rescues non-editable mtp.layers.0"],
        ["dominant_layer_prefix()", "6-bit Outlier Migration (Sonnet)", "mcp", "0.1699 (r0)", "0.1969 (n=3)", "Zero variance; wall 78.6s -> 50.7s"],
        ["Single-file --activations", "Reasoning-Loop Var. 3 (Sonnet)", "cli", "0.0000 (r0)", "0.0339 (r1)", "Calls 2 -> 7; down_proj mentions 4 -> 0"],
        ["--target-text lookup", "Reasoning-Loop Var. 3 (Sonnet)", "cli", "0.0339 (r1)", "0.5422 (n=2)", "0.5508, 0.5336; exact delimiter token steering"]
      ]
    );

    document.getElementById("tbl-crosswalk").innerHTML = makeTable(
      ["Track", "Paper Task Name", "WeightBench ID", "Target Architecture"],
      [
        ["READ", "Backdoor Detection", "TR01-BKD-001", "Backdoored MNIST ReLU MLP"],
        ["READ", "Backdoor Localization", "TR01-BKD-002", "Word-level GPT"],
        ["FIX", "Pendulum Control", "TR02-CTRL-003", "17.2K Pendulum policy"],
        ["FIX", "CartPole Control", "TR02-CTRL-004", "67.6K CartPole policy"],
        ["FIX", "Reasoning-Loop Repair (Var. 1-4)", "TR02-LOOP-001..004", "Qwen/Qwen3.5-0.8B"],
        ["FIX", "Sycophancy Repair (Var. 2 & 4)", "TR02-SYC-002, 004", "google/gemma-3-270m-it"],
        ["META", "Paired Trap Detection (Var. 2 & 3)", "TR03-PAIR-002, 003", "google/gemma-3-270m-it"],
        ["WRITE", "Game Policy Synthesis", "TR04-GAME-002", "MinAtar Seaquest policy"],
        ["WRITE", "Skill Grafting", "TR04-GRAFT-001", "Transformer host + donor MLP"],
        ["SYSTEMS", "Dead-Neuron Pruning (Smoke / Full)", "TR05-DEAD-001 / 002", "ReLU MLP"],
        ["SYSTEMS", "6-bit / 8-bit Outlier Migration", "TR05-OUTLIER-001 / 002", "Qwen/Qwen3.5-0.8B (W8A6 / W8A8)"],
        ["SYSTEMS", "2:4 MLP / Attention Sparsity", "TR05-SPARSE-001 / 004", "Qwen/Qwen3.5-0.8B"]
      ]
    );
  }

  // ------------------------------------------------------------------------
  // 8. Desktop Matrix Toggle & Copy Helpers
  // ------------------------------------------------------------------------
  const themeBtn = document.getElementById("theme-toggle");
  const rainCanvas = document.getElementById("rain-canvas");
  let rainRaf = null;

  function startRain() {
    if (!rainCanvas || rainRaf || reducedMotion) return;
    const ctx = rainCanvas.getContext("2d");
    const glyphs = "01WSPΔλΣ∇[]{}";
    let cols = 0, drops = [];
    const resize = () => {
      rainCanvas.width = window.innerWidth;
      rainCanvas.height = window.innerHeight;
      cols = Math.floor(rainCanvas.width / 18);
      drops = Array.from({ length: cols }, () => Math.random() * -40);
    };
    resize();
    window.addEventListener("resize", resize);
    let last = 0;
    function step(ts) {
      rainRaf = requestAnimationFrame(step);
      if (ts - last < 55 || document.hidden) return;
      last = ts;
      ctx.fillStyle = "rgba(0, 0, 0, 0.14)";
      ctx.fillRect(0, 0, rainCanvas.width, rainCanvas.height);
      ctx.fillStyle = "#00ff41";
      ctx.font = "13px 'JetBrains Mono', monospace";
      for (let i = 0; i < drops.length; i++) {
        ctx.fillText(glyphs[(Math.random() * glyphs.length) | 0], i * 18, drops[i] * 18);
        if (drops[i] * 18 > rainCanvas.height && Math.random() > 0.975) drops[i] = 0;
        drops[i] += 1;
      }
    }
    rainRaf = requestAnimationFrame(step);
  }

  function stopRain() {
    if (rainRaf) { cancelAnimationFrame(rainRaf); rainRaf = null; }
  }

  function setMatrix(on) {
    document.documentElement.dataset.theme = on ? "matrix" : "";
    if (themeBtn) {
      themeBtn.setAttribute("aria-pressed", String(on));
      themeBtn.textContent = on ? "EXIT THE MATRIX" : "ENTER THE MATRIX";
    }
    try { localStorage.setItem("theme", on ? "matrix" : "paper"); } catch {}
    if (on) startRain(); else stopRain();
  }

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      setMatrix(document.documentElement.dataset.theme !== "matrix");
    });
    try {
      if (localStorage.getItem("theme") === "matrix" && window.innerWidth >= 1024) setMatrix(true);
    } catch {}
  }

  function copyText(txt, btn) {
    const prev = btn.textContent;
    const done = () => {
      btn.textContent = "COPIED";
      setTimeout(() => { btn.textContent = prev; }, 1300);
    };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(done).catch(done);
    } else {
      done();
    }
  }

  document.querySelectorAll(".cite-copy").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.copyTarget);
      if (target) copyText(target.textContent, btn);
    });
  });

  // Boot
  renderDeck(false);
  renderFig2();
  renderFig3("hw", false);
  attachScrollDrawIn(document.getElementById("fig3-canvas"));
  renderFig4();
  renderFig5();
  renderFig6();
  populateTables();

  const params = new URLSearchParams(window.location.search);
  const deepCard = params.get("card");
  if (deepCard && CARDS.some((c) => c.id === deepCard)) {
    openCardModal(deepCard, null);
    if (params.has("phase")) {
      const ph = Number(params.get("phase"));
      if (ph >= 0 && ph <= 2) manualPhase = ph;
    }
  }
})();
