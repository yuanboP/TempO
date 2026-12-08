#!/usr/bin/env bash
set -euo pipefail

readonly REPO_URL="https://github.com/ClickHouse/ClickHouse.git"
readonly BEFORE_SHA="ab0f4e6d7e153776ac43b3fc207f604610936564"
readonly ROOT="${TASK_WORKDIR:-/workspace}"
readonly REPO="${ROOT}/ClickHouse"
readonly MARKER="${ROOT}/.clickhouse_benchmark_ready"

if [[ -f "${MARKER}" && -x "${REPO}/build/programs/clickhouse" ]]; then
    exit 0
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    build-essential ca-certificates ccache cmake curl gawk git gnupg \
    lsb-release nasm ninja-build python3 software-properties-common wget yasm

if ! command -v clang-21 >/dev/null 2>&1; then
    curl -fsSL https://apt.llvm.org/llvm.sh -o /tmp/llvm.sh
    chmod +x /tmp/llvm.sh
    /tmp/llvm.sh 21
    rm -f /tmp/llvm.sh
fi

rm -rf "${REPO}"
mkdir -p "${REPO}"
git -C "${REPO}" init
git -C "${REPO}" remote add origin "${REPO_URL}"
git -C "${REPO}" fetch --depth=1 --filter=blob:none origin "${BEFORE_SHA}"
git -C "${REPO}" checkout --detach FETCH_HEAD
git -C "${REPO}" submodule update --init --recursive --depth=1 --jobs 16

export CC=clang-21
export CXX=clang++-21
export CCACHE_DIR="${ROOT}/.ccache"
cmake -S "${REPO}" -B "${REPO}/build" -G Ninja \
    -DCMAKE_BUILD_TYPE=Debug \
    -DDEBUG_O_LEVEL=0 \
    -DENABLE_TESTS=OFF \
    -DENABLE_EXAMPLES=OFF \
    -DENABLE_RUST=OFF
cmake --build "${REPO}/build" --target clickhouse --parallel "${BUILD_JOBS:-16}"

find "${REPO}" -name .git -print0 | xargs -0 -r rm -rf
printf '%s\n' "${BEFORE_SHA}" > "${REPO}/.benchmark_base_sha"
touch "${MARKER}"
