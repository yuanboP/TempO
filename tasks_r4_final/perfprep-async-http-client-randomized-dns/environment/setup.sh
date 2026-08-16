#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq ca-certificates curl git clang openssl libxml2 libncurses6 libssl-dev zlib1g-dev
rm -rf /workspace/async-http-client /opt/swift-6.2
mkdir -p /workspace /opt/swift-6.2
export GH_TOKEN=
git clone -q https://github.com/swift-server/async-http-client.git /workspace/async-http-client
git -C /workspace/async-http-client checkout -q 8cfd301b4163e7009c1b6a2b35feaf6812c2157a
rm -rf /workspace/async-http-client/.git
curl -fsSL --retry 3 https://download.swift.org/swift-6.2-release/debian12/swift-6.2-RELEASE/swift-6.2-RELEASE-debian12.tar.gz \
  | tar -xz -C /opt/swift-6.2 --strip-components=1
for tool in /opt/swift-6.2/usr/bin/*; do ln -sf "$tool" "/usr/local/bin/$(basename "$tool")"; done
cd /workspace/async-http-client
swift package resolve
