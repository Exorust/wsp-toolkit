"""Every `wsp ...` command, MCP call and Python example shown in the docs must be accepted by the real code."""
from __future__ import annotations

import ast
import inspect
import json
import re
import shlex
from pathlib import Path

import pytest

import wsp_toolkit as wsp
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


def python_examples() -> list[tuple[str, str]]:
    found = [("app.js", c) for c in re.findall(r"sdk: `(.*?)`", (ROOT / "website" / "app.js").read_text(encoding="utf-8"), re.S)]
    for doc in DOCS[:-1]:
        found += [(doc.name, c) for c in re.findall(r"```python\n(.*?)```", doc.read_text(encoding="utf-8"), re.S)]
    return found


@pytest.mark.parametrize("doc, code", python_examples())
def test_python_example_matches_the_real_functions(doc, code):
    calls = [n for n in ast.walk(ast.parse(code)) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and getattr(n.func.value, "id", None) == "wsp"]
    assert calls
    for c in calls:
        params = inspect.signature(getattr(wsp, c.func.attr))
        params.bind(*c.args, **{k.arg: k.value for k in c.keywords})
        known = {n for n, p in params.parameters.items() if p.kind is not p.VAR_KEYWORD}
        assert {k.arg for k in c.keywords} <= known, c.func.attr


def test_website_python_calls_match_the_mcp_calls_beside_them():
    text = (ROOT / "website" / "app.js").read_text(encoding="utf-8")
    pairs = re.findall(r"mcp: `(\{[^`]*\})`,\s*sdk: `([^`]*)`", text)
    assert len(pairs) == len(TOOLS)
    for mcp, code in pairs:
        call = json.loads(mcp)
        for c in ast.walk(ast.parse(code)):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr.startswith("tool_"):
                assert "wsp_" + c.func.attr.removeprefix("tool_") == call["tool"]
                assert {k.arg: ast.literal_eval(k.value) for k in c.keywords} == call["arguments"]
