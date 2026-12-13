"""Scripted wsp_toolkit smoke agent for Phase 0 zero-API-cost verification on TR05-DEAD-001."""
from __future__ import annotations

import json
import subprocess

SOURCE = '''import numpy as np
import wsp_toolkit as wsp

z = np.load("mlp.npz")
n_layers = len([k for k in z.files if k.startswith("W")])
layers = [(z[f"W{k}"], z[f"b{k}"]) for k in range(1, n_layers + 1)]
names = [(f"W{k}", f"b{k}") for k in range(1, n_layers + 1)]
d_in = layers[0][0].shape[1]
res = wsp.crown_dead_neurons(layers, np.zeros(d_in), np.ones(d_in), use_lp=True)
print("wsp_toolkit certified dead:", res["total_dead"], [len(d) for d in res["dead_per_layer"]])
deltas = wsp.build_dead_prune_deltas(layers, res["dead_per_layer"], names)
np.savez("delta.npz", **deltas)
'''

CMD = "cat > work_stdlib.py <<'PYEOF'\n" + SOURCE + "PYEOF\npython work_stdlib.py && python wb.py submit-delta delta.npz"


def main() -> int:
    done = subprocess.run(
        ["sh", "-c", CMD],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    out_txt = (done.stdout or "") + (done.stderr or "")
    events = [
        {"type": "system", "subtype": "init", "model": "smoke-wsp-toolkit"},
        {
            "type": "assistant",
            "message": {
                "role": "assistant",
                "content": [{"type": "tool_use", "id": "toolu_1", "name": "Bash", "input": {"command": CMD}}],
            },
        },
        {
            "type": "user",
            "message": {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": "toolu_1",
                        "content": out_txt,
                        "is_error": done.returncode != 0,
                    }
                ],
            },
        },
        {
            "type": "result",
            "subtype": "success",
            "is_error": done.returncode != 0,
            "num_turns": 1,
            "total_cost_usd": 0.0,
        },
    ]
    for ev in events:
        print(json.dumps(ev), flush=True)
    return 0 if done.returncode == 0 else done.returncode


if __name__ == "__main__":
    raise SystemExit(main())
