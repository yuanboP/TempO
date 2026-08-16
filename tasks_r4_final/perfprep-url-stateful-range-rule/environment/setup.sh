#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=

task_home="${HOME:-/root}"
rm -rf "$task_home/url" "$task_home/boost-1.90.0" /tmp/boost-1.90.0-cmake.tar.gz
git clone --filter=blob:none https://github.com/boostorg/url.git "$task_home/url"
git -C "$task_home/url" checkout --detach 142fe37745206463ea7cd0d117044422788860da
rm -rf "$task_home/url/.git"

curl -L --fail --retry 3 \
  -o /tmp/boost-1.90.0-cmake.tar.gz \
  https://github.com/boostorg/boost/releases/download/boost-1.90.0/boost-1.90.0-cmake.tar.gz
tar -xzf /tmp/boost-1.90.0-cmake.tar.gz -C "$task_home"
rm -f /tmp/boost-1.90.0-cmake.tar.gz
cd "$task_home/boost-1.90.0"
./bootstrap.sh --with-libraries=url
./b2 headers -q -j2
