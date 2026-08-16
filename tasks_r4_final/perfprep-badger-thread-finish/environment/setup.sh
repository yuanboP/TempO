#!/usr/bin/env bash
set -euo pipefail

export GH_TOKEN=

repo_dir=/workspace/badger
go_root=/workspace/.tools/go1.24.4
parent_commit=29a6485a7c9fbf5b96b637df3ed590a58f165ea6

rm -rf "$repo_dir"
git clone --quiet https://github.com/dgraph-io/badger.git "$repo_dir"
git -C "$repo_dir" checkout --quiet "$parent_commit"
rm -rf "$repo_dir/.git"

if [[ ! -x "$go_root/bin/go" ]]; then
  archive=$(mktemp)
  curl -fsSL https://go.dev/dl/go1.24.4.linux-amd64.tar.gz -o "$archive"
  rm -rf "$go_root"
  mkdir -p "$go_root"
  tar -xzf "$archive" -C "$go_root" --strip-components=1
  rm -f "$archive"
fi
export PATH="$go_root/bin:$PATH"
mkdir -p /workspace/.tools
printf 'export PATH=%q:$PATH\n' "$go_root/bin" > /workspace/.tools/env.sh
for shell_rc in "$HOME/.profile" "$HOME/.bash_profile" "$HOME/.bashrc"; do
  touch "$shell_rc"
  if ! grep -Fq '/workspace/.tools/env.sh' "$shell_rc"; then
    printf '\n. /workspace/.tools/env.sh\n' >> "$shell_rc"
  fi
done
if [[ -w /usr/local/bin ]]; then
  ln -sf "$go_root/bin/go" /usr/local/bin/go
  ln -sf "$go_root/bin/gofmt" /usr/local/bin/gofmt
fi

cd "$repo_dir"
GOTOOLCHAIN=local go mod download
GOTOOLCHAIN=local go test -run '^$' .
