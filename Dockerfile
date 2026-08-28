# Hermes Agent - on-demand Telegram gateway image (built fresh from GitHub)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HERMES_HOME=/root/.hermes

WORKDIR /opt/hermes

# System deps (git to clone, plus runtime libs Hermes needs)
RUN apt-get update && apt-get install -y --no-install-recommends \
    git curl ca-certificates build-essential \
    && rm -rf /var/lib/apt/lists/*

# Clone official Hermes Agent from GitHub (fresh, no local machine state)
RUN git clone --depth 1 https://github.com/NousResearch/Hermes-Agent.git /opt/hermes/src

# Install Hermes (editable, official install path)
RUN cd /opt/hermes/src && pip install -e .

# Ensure the CLI is on PATH
ENV PATH="/opt/hermes/src/bin:$PATH"

# Config + env are injected at runtime via CircleCI env vars (never baked in).
# Defaults: model hy3-free via opencode-free (keyless free tier) — overridable.
RUN mkdir -p /root/.hermes

# The gateway long-polls Telegram. Keep the process in the foreground.
CMD ["hermes", "gateway", "run", "--replace"]
