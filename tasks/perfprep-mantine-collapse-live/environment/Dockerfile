FROM node:20

# Build-time GitHub token for `gh api` source fetch (never hardcoded; supplied via
# --build-arg GH_TOKEN=... locally or injected by the runner). Unauthenticated
# builds will hit GitHub's 60/hr limit.
ARG GH_TOKEN=""
ENV GH_TOKEN=${GH_TOKEN}

# Base tools: git/curl/ca-certificates plus xz-utils (node .tar.xz) and the
# GitHub CLI used by setup.sh to fetch the pinned Mantine tarball.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git curl ca-certificates xz-utils gnupg \
    && curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg \
        | dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg \
    && chmod go+r /usr/share/keyrings/githubcli-archive-keyring.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
        > /etc/apt/sources.list.d/github-cli.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends gh \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/mantine
