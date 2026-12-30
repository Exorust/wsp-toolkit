"""Build and audit an anonymized ICML 2027 Supplementary Material code & data zip.

Produces:
    paper/wsp-toolkit-icml2027-supplement.zip

Included:
    - src/wsp_toolkit/ (all 13 modules)
    - tests/
    - scripts/ (analysis and verification scripts)
    - results/ (288-run WeightBench summary, complexity bench, stats, gate ablation, and raw run JSONs)
    - Scrubbed README.md, AGENTS.md, pyproject.toml, skills/ (LICENSE excluded per ICML 2027 anonymity rules)

Excluded:
    - .git/, .github/, website/, paper/, assets/hero-*.svg, .DS_Store, __pycache__/

Audited:
    Scans every archived entry (bytes) for author names, emails, GitHub handles,
    custom domains, arXiv IDs, and local username paths, failing with non-zero
    exit status if any identifying token remains.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_ZIP = REPO_ROOT / "paper" / "wsp-toolkit-icml2027-supplement.zip"

INCLUDE_PATHS = [
    "README.md",
    "AGENTS.md",
    "pyproject.toml",
    "skills",
    "src",
    "tests",
    "scripts/ablate_gate_surrogate.py",
    "scripts/analyze_paper2.py",
    "scripts/bench_wsp_complexity.py",
    "scripts/compute_icml_stats.py",
    "scripts/gen_appendix_ledger.py",
    "scripts/gen_fig_regimes.py",
    "scripts/modal_paper2_agent.py",
    "scripts/verify_paper2_numbers.py",
    "scripts/wb_wrappers",
    "results",
]

REPLACEMENTS: list[tuple[str, str]] = [
    ("https://github.com/Exorust/wsp-toolkit.git", "https://anonymous.example/wsp-toolkit.git"),
    ("https://github.com/Exorust/wsp-toolkit", "https://anonymous.example/wsp-toolkit"),
    ("https://raw.githubusercontent.com/Exorust/wsp-toolkit/main/AGENTS.md", "AGENTS.md"),
    ("Exorust/wsp-toolkit", "anonymous/wsp-toolkit"),
    ("https://weightspacetools.dev/", "https://anonymous.example/"),
    ("weightspacetools.dev", "anonymous.example"),
    ("Chandrahas Aroori and Kirah Sapong", "Anonymous Authors"),
    ("Chandrahas Aroori & Kirah Sapong", "Anonymous Authors"),
    ("Aroori, Chandrahas and Sapong, Kirah", "Anonymous Authors"),
    ("Chandrahas Aroori", "Anonymous Author 1"),
    ("Kirah Sapong", "Anonymous Author 2"),
    ("aroori2026wsptoolkit", "anonymous2027wsptoolkit"),
    ("chandrahas.aroori@gmail.com", "anon1@example.com"),
    ("ksapong@engineering.upenn.edu", "anon2@example.com"),
    ('"Aroori"', '"AuthorOne"'),
    ('"Sapong"', '"AuthorTwo"'),
    ('"chandrahas"', '"authorone"'),
    ('"ksapong"', '"authortwo"'),
    ('"upenn.edu"', '"univ.edu"'),
    ('"Exorust"', '"AnonOrg"'),
    ('"weightspacetools"', '"anondomain"'),
    ("2612.22773", "0000.00000"),
    ("/Users/chandu/", "/workspace/"),
    ("wsp_stdlib", "wsp_toolkit"),
    ("wsp-stdlib", "wsp-toolkit"),
    ("v0.2.0", "anon-review"),
    ('version = "0.2.0"', 'version = "0.0.0"'),
    ('license = {text = "MIT"}\n', ""),
]

FORBIDDEN_PATTERNS = [
    r"aroori",
    r"chandrahas",
    r"sapong",
    r"kirah",
    r"exorust",
    r"weightspacetools",
    r"upenn\.edu",
    r"salesforce",
    r"2612\.22773",
    r"/users/chandu",
    r"vo-[A-Za-z0-9]{10,}",
    r"ac-[A-Za-z0-9]{10,}",
    r"mit license",
]

SKIP_NAMES = {".DS_Store", "__pycache__", ".pytest_cache"}


def iter_files() -> list[Path]:
    collected: list[Path] = []
    for rel in INCLUDE_PATHS:
        target = REPO_ROOT / rel
        if target.is_file():
            collected.append(target)
        elif target.is_dir():
            for p in sorted(target.rglob("*")):
                if any(part in SKIP_NAMES or part.endswith(".egg-info") for part in p.parts):
                    continue
                if p.is_file() and p.suffix not in {".pyc", ".pyo"}:
                    collected.append(p)
    return collected


def scrub_text(text: str, rel_str: str) -> str:
    if rel_str == "README.md":
        return (
            "# wsp-toolkit (Anonymous ICML 2027 Supplementary Material)\n\n"
            "This archive contains the complete anonymous source code, guard-compliance test suite, "
            "offline ablation scripts, and execution results for *Weight-Space Programming Needs a Standard Library*.\n\n"
            "## Contents\n"
            "- `src/wsp_toolkit/` — 13 modules (3,748+ lines, 49 exports: 34 low-level functions, 9 turnkey Python wrappers, 6 prompt guides; 9 CLI/MCP tools).\n"
            "- `tests/test_wsp_toolkit_guard.py` — correctness tests, CROWN soundness regression tests, and `agent_guard` compliance checks across SDK, CLI, and MCP.\n"
            "- `scripts/` — `compute_icml_stats.py` (exact stratified permutation and bootstrap tests), `ablate_gate_surrogate.py` (offline SwiGLU gate-surrogate ablation), `bench_wsp_complexity.py` (CPU latency/memory scaling), `modal_paper2_agent.py`, and `wb_wrappers/`.\n"
            "- `results/` — `paper2_master_summary.json` (288 verified runs), `recorded_timeouts.json` (20 recorded timeouts), `icml_stats_summary.json`, `gate_surrogate_ablation.json`, and `wsp_complexity_bench.json`.\n\n"
            "## Standalone Reproduction (No Network Required)\n"
            "```bash\n"
            "pip install -e .\n"
            "python scripts/compute_icml_stats.py\n"
            "python scripts/bench_wsp_complexity.py\n"
            "# With WeightBench cloned alongside this directory:\n"
            "python tests/test_wsp_toolkit_guard.py\n"
            "```\n"
        )
    out = text
    for old, new in REPLACEMENTS:
        out = out.replace(old, new)
    out = re.sub(r"vo-[A-Za-z0-9]{10,}", "vo-ANON", out)
    out = re.sub(r"ac-[A-Za-z0-9]{10,}", "ac-ANON", out)
    if rel_str == "pyproject.toml":
        out = re.sub(r"\[project\.urls\].*?(?=\n\[|\Z)", "", out, flags=re.S)
    return out


def main() -> None:
    files = iter_files()
    OUT_ZIP.parent.mkdir(parents=True, exist_ok=True)
    if OUT_ZIP.exists():
        OUT_ZIP.unlink()

    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in files:
            rel = path.relative_to(REPO_ROOT).as_posix()
            arcname = f"wsp-toolkit/{rel}"
            raw = path.read_bytes()
            try:
                text = raw.decode("utf-8")
                scrubbed = scrub_text(text, rel).encode("utf-8")
            except UnicodeDecodeError:
                scrubbed = raw

            info = zipfile.ZipInfo(arcname, date_time=(2027, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, scrubbed)

    # Strict zero-leak audit over every file inside the generated archive
    leaks: list[str] = []
    compiled = [re.compile(p, re.I) for p in FORBIDDEN_PATTERNS]
    with zipfile.ZipFile(OUT_ZIP, "r") as zf:
        names = zf.namelist()
        for name in names:
            for pat in compiled:
                if pat.search(name):
                    leaks.append(f"FILENAME LEAK [{pat.pattern}]: {name}")
            data = zf.read(name).decode("utf-8", errors="ignore")
            for pat in compiled:
                m = pat.search(data)
                if m:
                    s = max(0, m.start() - 25)
                    e = min(len(data), m.end() + 25)
                    ctx = data[s:e].replace("\n", " ")
                    leaks.append(f"{name} [{pat.pattern}]: ...{ctx}...")

    if leaks:
        print("ANONYMIZATION AUDIT FAILED:")
        for lk in leaks[:25]:
            print("  -", lk)
        raise SystemExit(1)

    size_mb = OUT_ZIP.stat().st_size / (1024 * 1024)
    print(f"PASS :: Wrote {OUT_ZIP} ({len(names)} files, {size_mb:.2f} MB) with ZERO identity leaks.")


if __name__ == "__main__":
    main()
