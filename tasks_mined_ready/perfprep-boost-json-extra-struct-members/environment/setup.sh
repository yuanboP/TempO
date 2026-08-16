#!/usr/bin/env bash
export GH_TOKEN=
set -euo pipefail

missing=()
for command_name in g++ git curl bzip2 patch base64 gzip; do
  command -v "$command_name" >/dev/null 2>&1 || missing+=("$command_name")
done
if ((${#missing[@]})); then
  if [ "$(id -u)" -ne 0 ]; then
    printf 'Missing required setup tools: %s\n' "${missing[*]}" >&2
    exit 1
  fi
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq
  apt-get install -y -qq build-essential git curl ca-certificates bzip2 patch
fi

rm -rf /workspace/boost-json /workspace/deps
mkdir -p /workspace/deps
git clone --quiet https://github.com/boostorg/json.git /workspace/boost-json
git -C /workspace/boost-json checkout --quiet 3c04cc603adb33137f78fef486486c7308c73c11
rm -rf /workspace/boost-json/.git

curl -L --fail --silent --show-error \
  https://archives.boost.io/release/1.86.0/source/boost_1_86_0.tar.bz2 \
  -o /workspace/deps/boost_1_86_0.tar.bz2
tar -xjf /workspace/deps/boost_1_86_0.tar.bz2 -C /workspace/deps
rm /workspace/deps/boost_1_86_0.tar.bz2
rm -rf /workspace/deps/boost_1_86_0/libs/json /workspace/deps/boost_1_86_0/boost/json*

cat >/tmp/boost_json_smoke.cpp <<'CPP'
#include <boost/describe/class.hpp>
#include <boost/json/parse_into.hpp>
struct smoke_record { int id; };
BOOST_DESCRIBE_STRUCT(smoke_record, (), (id))
int main() {
    smoke_record value{};
    boost::system::error_code error;
    boost::json::parse_into(value, "{\"id\":1}", error);
    return error || value.id != 1;
}
CPP
g++ -std=c++17 -O0 \
  -I/workspace/boost-json/include \
  -I/workspace/deps/boost_1_86_0 \
  /tmp/boost_json_smoke.cpp /workspace/boost-json/src/src.cpp \
  -o /tmp/boost_json_smoke
/tmp/boost_json_smoke
rm -f /tmp/boost_json_smoke /tmp/boost_json_smoke.cpp
