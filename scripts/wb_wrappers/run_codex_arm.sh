#!/bin/sh
set -eu
ARM="$1"
MODEL="$2"
PROMPT_FILE="$3"

# Prefer ChatGPT/Codex OAuth (~/.codex/auth.json) whenever OPENAI_API_KEY is absent
# or is not a standard OpenAI Platform key (sk-*). Otherwise pass the sk-* key.
case "${OPENAI_API_KEY:-}" in
  sk-*)
    export CODEX_API_KEY="${CODEX_API_KEY:-${OPENAI_API_KEY}}"
    ;;
  *)
    if [ -f "${HOME:-/home/wbuser}/.codex/auth.json" ]; then
      unset OPENAI_API_KEY || true
      unset CODEX_API_KEY || true
    fi
    ;;
esac

PROMPT="$(cat "$PROMPT_FILE")"

# Pass prompt via stdin (`-`) so codex-cli 0.180+ does NOT emit the 68-byte
# "Reading additional input from stdin. Close stdin to start the turn." stderr banner,
# which WeightBench's audit flags as transcript_malformed.
case "$ARM" in
  hints)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/hints.md)"
    printf '%s' "$PROMPT" | exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox -
    ;;
  sdk|stdlib)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/sdk.md)"
    printf '%s' "$PROMPT" | exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox -
    ;;
  sdk_turnkey)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/sdk_turnkey.md)"
    printf '%s' "$PROMPT" | exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox -
    ;;
  cli)
    export WB_CLI_ENABLED=1
    export PATH="/opt/wb-cli-bin:$PATH"
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/cli.md)"
    printf '%s' "$PROMPT" | exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox -
    ;;
  mcp)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/mcp.md)"
    printf '%s' "$PROMPT" | exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      -c 'mcp_servers.wsp.command="/opt/wb-agent-venv-stdlib/bin/python"' \
      -c 'mcp_servers.wsp.args=["-m","wsp_toolkit.mcp_server"]' \
      --dangerously-bypass-approvals-and-sandbox -
    ;;
  mcp_matched)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/mcp_matched.md)"
    printf '%s' "$PROMPT" | exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      -c 'mcp_servers.wsp.command="/opt/wb-agent-venv-stdlib/bin/python"' \
      -c 'mcp_servers.wsp.args=["-m","wsp_toolkit.mcp_server"]' \
      --dangerously-bypass-approvals-and-sandbox -
    ;;
  *)
    printf '%s' "$PROMPT" | exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox -
    ;;
esac
