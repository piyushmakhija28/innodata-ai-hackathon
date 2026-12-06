FROM python:3.11-slim

# Tools required by the verifier (patch applies the reference solution)
RUN apt-get update \
    && apt-get install -y --no-install-recommends patch \
    && rm -rf /var/lib/apt/lists/*

# Baseline repository snapshot: pallets/click @ 934813e4d421071a1b3db3973c02fe2721359a6e
WORKDIR /app
COPY repo.tar.gz /tmp/repo.tar.gz
RUN tar -xzf /tmp/repo.tar.gz -C /app && rm /tmp/repo.tar.gz

WORKDIR /app/repo
# NOTE: pytest is pinned: click 8.1.8's conftest is incompatible with pytest >= 9
RUN pip install --no-cache-dir pytest==8.3.4 \
    && pip install --no-cache-dir -e .
