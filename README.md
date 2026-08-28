# Hermes on CircleCI — on-demand Telegram gateway

This repo builds a Docker image of [Hermes Agent](https://github.com/NousResearch/Hermes-Agent)
(cloned fresh from GitHub) and runs it as a CircleCI job that connects to Telegram.

## How it works

1. You message your Telegram bot.
2. A tiny bot (deployed on Render) calls the **CircleCI API** to trigger a pipeline.
3. CircleCI builds the Docker image and runs the `run-gateway` job.
4. Hermes connects to Telegram, does the work, replies to you.
5. When the job ends (or you stop it), the container is destroyed — no 24/7 cost.

## Secrets (never committed)

Set these as **CircleCI Project Environment Variables**:

- `GHCR_USER` — your GitHub username
- `GHCR_TOKEN` — GitHub PAT with `write:packages` (for GHCR)
- `TELEGRAM_BOT_TOKEN` — from @BotFather
- `TELEGRAM_ALLOWED_USERS` — your Telegram user id(s), comma-separated

The Render trigger bot needs:

- `CIRCLECI_TOKEN` — CircleCI personal API token
- `CIRCLECI_PROJECT_SLUG` — e.g. `gh/<user>/hermes-circleci`

## Build locally (optional)

```bash
docker build -t hermes-gateway .
docker run -e TELEGRAM_BOT_TOKEN=... -e TELEGRAM_ALLOWED_USERS=... hermes-gateway
```
