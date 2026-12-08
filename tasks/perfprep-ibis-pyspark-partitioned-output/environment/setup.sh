#!/usr/bin/env bash
set -euxo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  build-essential \
  ca-certificates \
  curl \
  git \
  openjdk-17-jdk-headless
rm -rf /var/lib/apt/lists/*

export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
export PATH="/root/.local/bin:${JAVA_HOME}/bin:${PATH}"

curl -LsSf https://astral.sh/uv/install.sh | sh
curl -L --fail --retry 3 \
  https://github.com/casey/just/releases/download/1.40.0/just-1.40.0-x86_64-unknown-linux-musl.tar.gz \
  -o /tmp/just.tar.gz
tar -xzf /tmp/just.tar.gz -C /usr/local/bin just
chmod +x /usr/local/bin/just

rm -rf /workspace/ibis
git clone https://github.com/ibis-project/ibis.git /workspace/ibis
cd /workspace/ibis
git checkout --detach fbe8c8bfea80a2d619c816f2aee17e7e3e9cd780

uv python install 3.11
uv sync --python 3.11 --group tests --extra pyspark --extra examples
just download-data
uv add --no-sync delta-spark==3.2.1
just download-iceberg-jar 3.5
just ci-check "--extra pyspark --extra examples" -m pyspark

rm -rf /workspace/ibis/.git
