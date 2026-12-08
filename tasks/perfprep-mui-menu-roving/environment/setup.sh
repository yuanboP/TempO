#!/usr/bin/env bash
set -euo pipefail

ROOT="${TASK_WORKSPACE:-/workspace}"
REPO="${ROOT}/material-ui"
BIN="${ROOT}/.local/bin"
SHA="709d92492573930ed07490374f5a9c593fa37b89"

rm -rf "${REPO}"
mkdir -p "${REPO}" "${BIN}"
git -C "${REPO}" init -q
git -C "${REPO}" remote add origin https://github.com/mui/material-ui.git
git -C "${REPO}" fetch -q --depth 1 origin "${SHA}"
git -C "${REPO}" checkout -q FETCH_HEAD
rm -rf "${REPO}/.git"

corepack prepare pnpm@10.33.0 --activate
corepack enable --install-directory "${BIN}"
export PATH="${BIN}:${PATH}"

cd "${REPO}"
pnpm install --frozen-lockfile
pnpm build
pnpm exec playwright install chromium

BROWSER="${HOME}/.cache/ms-playwright/chromium_headless_shell-1208/chrome-headless-shell-linux64/chrome-headless-shell"
if [[ -x "${BROWSER}" ]] && ldd "${BROWSER}" 2>/dev/null | grep -q 'not found'; then
  LIBROOT="${ROOT}/.harbor-browser-libs"
  mkdir -p "${LIBROOT}/debs" "${LIBROOT}/root"
  cd "${LIBROOT}/debs"
  # The Dockerfile strips /var/lib/apt/lists, so `apt download` has no package
  # index ("Unable to locate package"). Refresh the index first, and pin apt to
  # download the candidate that actually exists in the current pool.
  apt-get update
  apt download libglib2.0-0 libnspr4 libnss3 libatk1.0-0 libatk-bridge2.0-0 libdbus-1-3 libatspi2.0-0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libxkbcommon0 libasound2 libxi6 libxrender1 libdrm2 libwayland-server0
  for archive in ./*.deb; do
    dpkg-deb -x "${archive}" "${LIBROOT}/root"
  done
fi

cd "${REPO}"
