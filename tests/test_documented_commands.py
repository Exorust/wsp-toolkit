"""Every `wsp ...` command and MCP call shown in the docs must be accepted by the real parser and tool definitions."""
from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

import pytest

from wsp_toolkit.cli import build_parser
from wsp_toolkit.mcp_server import TOOLS

ROOT = Path(__file__).resolve().parents[1]
DOCS = [ROOT / "README.md", *sorted((ROOT / "skills").rglob("*.md")), ROOT / "website" / "app.js"]
COMMAND = re.compile(r"(?<![\w-])(?<!Turn \d: )wsp ([a-z][a-z0-9-]* --[^`|\n]*)")
PLACEHOLDER = re.compile(r"<[A-Za-z][\w.]*>")


def documented_commands() -> list[tuple[str, str]]:
    """Commands that name their input file; shorter mentions in running text are skipped."""
    found = []
    for doc in DOCS:
        text = re.sub(r"\\+\n\s*", "", doc.read_text(encoding="utf-8"))
        for m in COMMAND.finditer(text):
            command = PLACEHOLDER.sub(lambda p: "0" if len(p.group()) == 3 else "x", m.group(1)).strip()
            if re.search(r"--(weights|activations|delta) ", command):
                found.append((doc.name, command))
    return found


def test_docs_contain_commands():
    assert len(documented_commands()) >= 20


@pytest.mark.parametrize("doc, command", documented_commands())
def test_documented_command_parses(doc, command, capsys):
    try:
        build_parser().parse_args(shlex.split(command))
    except SystemExit:
        pytest.fail(f"{doc}: wsp {command}\n{capsys.readouterr().err}")


def _fits(value, rule: dict) -> bool:
    kinds = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}
    allowed = rule.get("type", list(kinds))
    ok = any(isinstance(value, kinds[k]) and (k == "boolean" or not isinstance(value, bool))
             for k in ([allowed] if isinstance(allowed, str) else allowed) if k in kinds)
    return ok and value in rule.get("enum", [value]) and all(_fits(v, rule.get("items", {})) for v in (value if isinstance(value, list) else []))


def test_website_mcp_calls_match_the_tool_definitions():
    schemas = {t["name"]: t["inputSchema"] for t in TOOLS}
    calls = [json.loads(c) for c in re.findall(r"mcp: `(\{.*?\n\})`", (ROOT / "website" / "app.js").read_text(encoding="utf-8"), re.S)]
    assert {c["tool"] for c in calls} == set(schemas)
    for c in calls:
        schema, args = schemas[c["tool"]], set(c["arguments"])
        assert args <= set(schema["properties"]), c["tool"]
        assert set(schema["required"]) <= args, c["tool"]
        for name, value in c["arguments"].items():
            rule = schema["properties"][name]
            assert _fits(value, rule), f'{c["tool"]}: {name}={value!r} is not {rule}'
