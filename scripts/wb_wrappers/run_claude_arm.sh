#!/bin/sh
set -eu
ARM="$1"
MODEL="$2"
PROMPT_FILE="$3"
MAX_TURNS="$4"
PROMPT="$(cat "$PROMPT_FILE")"

case "$ARM" in
  hints)
    exec claude -p "$PROMPT" --append-system-prompt-file /opt/wb-wrappers/hints.md \
      --model "$MODEL" --output-format stream-json --verbose \
      --disallowedTools WebFetch,WebSearch --dangerously-skip-permissions \
      --strict-mcp-config --mcp-config '{"mcpServers":{}}' --max-turns "$MAX_TURNS"
    ;;
  sdk|stdlib)
    exec claude -p "$PROMPT" --append-system-prompt-file /opt/wb-wrappers/sdk.md \
      --model "$MODEL" --output-format stream-json --verbose \
      --disallowedTools WebFetch,WebSearch --dangerously-skip-permissions \
      --strict-mcp-config --mcp-config '{"mcpServers":{}}' --max-turns "$MAX_TURNS"
    ;;
  sdk_turnkey)
    exec claude -p "$PROMPT" --append-system-prompt-file /opt/wb-wrappers/sdk_turnkey.md \
      --model "$MODEL" --output-format stream-json --verbose \
      --disallowedTools WebFetch,WebSearch --dangerously-skip-permissions \
      --strict-mcp-config --mcp-config '{"mcpServers":{}}' --max-turns "$MAX_TURNS"
    ;;
  cli)
    export WB_CLI_ENABLED=1
    export PATH="/opt/wb-cli-bin:$PATH"
    exec claude -p "$PROMPT" --append-system-prompt-file /opt/wb-wrappers/cli.md \
      --model "$MODEL" --output-format stream-json --verbose \
      --disallowedTools WebFetch,WebSearch --dangerously-skip-permissions \
      --strict-mcp-config --mcp-config '{"mcpServers":{}}' --max-turns "$MAX_TURNS"
    ;;
  mcp)
    exec claude -p "$PROMPT" --append-system-prompt-file /opt/wb-wrappers/mcp.md \
      --model "$MODEL" --output-format stream-json --verbose \
      --disallowedTools WebFetch,WebSearch --dangerously-skip-permissions \
      --strict-mcp-config --mcp-config /opt/wb-wrappers/wsp_mcp.json --max-turns "$MAX_TURNS"
    ;;
  mcp_matched)
    exec claude -p "$PROMPT" --append-system-prompt-file /opt/wb-wrappers/mcp_matched.md \
      --model "$MODEL" --output-format stream-json --verbose \
      --disallowedTools WebFetch,WebSearch --dangerously-skip-permissions \
      --strict-mcp-config --mcp-config /opt/wb-wrappers/wsp_mcp.json --max-turns "$MAX_TURNS"
    ;;
  *)
    exec claude -p "$PROMPT" \
      --model "$MODEL" --output-format stream-json --verbose \
      --disallowedTools WebFetch,WebSearch --dangerously-skip-permissions \
      --strict-mcp-config --mcp-config '{"mcpServers":{}}' --max-turns "$MAX_TURNS"
    ;;
esac
