#!/usr/bin/env bash
# Entrypoint for the Hermes gateway container.
# If HERMES_MSG is provided (from the relay bot), feed it as the first prompt.
set -e
if [ -n "${HERMES_MSG:-}" ]; then
  echo "=== Hermes first message ==="
  echo "${HERMES_MSG}"
  echo "=============================="
  # Run the gateway with the initial message; the gateway long-polls Telegram
  # afterwards for follow-up replies.
  hermes gateway run --replace --message "${HERMES_MSG}"
else
  hermes gateway run --replace
fi
