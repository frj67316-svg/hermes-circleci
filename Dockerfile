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
# Secrets never appear in this image.
RUN mkdir -p /root/.hermes

# Entrypoint: if HERMES_MSG is set (passed from the relay bot via pipeline param),
# send it as the first message to Hermes; otherwise just run the gateway.
COPY entrypoint.sh /opt/hermes/entrypoint.sh
RUN chmod +x /opt/hermes/entrypoint.sh

CMD ["/opt/hermes/entrypoint.sh"]
