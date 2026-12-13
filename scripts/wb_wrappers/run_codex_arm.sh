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

case "$ARM" in
  hints)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/hints.md)"
    exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      --disable responses_websockets_v2 \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox "$PROMPT"
    ;;
  sdk|stdlib)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/sdk.md)"
    exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      --disable responses_websockets_v2 \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox "$PROMPT"
    ;;
  cli)
    export WB_CLI_ENABLED=1
    export PATH="/opt/wb-cli-bin:$PATH"
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/cli.md)"
    exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      --disable responses_websockets_v2 \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox "$PROMPT"
    ;;
  mcp)
    PROMPT="${PROMPT}

$(cat /opt/wb-wrappers/mcp.md)"
    exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      --disable responses_websockets_v2 \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      -c 'mcp_servers.wsp.command="/opt/wb-agent-venv-stdlib/bin/python"' \
      -c 'mcp_servers.wsp.args=["-m","wsp_toolkit.mcp_server"]' \
      --dangerously-bypass-approvals-and-sandbox "$PROMPT"
    ;;
  *)
    exec codex exec --model "$MODEL" --json --skip-git-repo-check \
      --disable responses_websockets_v2 \
      -c 'model_providers.openai.supports_websockets=false' \
      -c 'shell_environment_policy.inherit=all' \
      --dangerously-bypass-approvals-and-sandbox "$PROMPT"
    ;;
esac
