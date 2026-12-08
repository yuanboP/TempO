#!/usr/bin/env bash
set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/ionic-team/ionic-framework.git}"
BEFORE_SHA="${BEFORE_SHA:-439b10e10da4d0364b800a472c7f81992bd56a16}"
WORKSPACE="${WORKSPACE:-/workspace}"
REPO_DIR="$WORKSPACE/ionic-framework"
TOOLS_DIR="$WORKSPACE/.tools"
NODE_DIR="$TOOLS_DIR/node-v10.24.1-linux-x64"

mkdir -p "$WORKSPACE" "$TOOLS_DIR"
rm -rf "$REPO_DIR"
git clone --filter=blob:none --no-checkout "$REPO_URL" "$REPO_DIR"
git -C "$REPO_DIR" checkout --detach "$BEFORE_SHA"
rm -rf "$REPO_DIR/.git"

if [[ ! -x "$NODE_DIR/bin/node" ]]; then
  curl -fsSL "https://nodejs.org/dist/v10.24.1/node-v10.24.1-linux-x64.tar.xz" -o "$TOOLS_DIR/node-v10.24.1-linux-x64.tar.xz"
  tar -xJf "$TOOLS_DIR/node-v10.24.1-linux-x64.tar.xz" -C "$TOOLS_DIR"
  rm "$TOOLS_DIR/node-v10.24.1-linux-x64.tar.xz"
fi

export PATH="$NODE_DIR/bin:$PATH"
if [[ -w /usr/local/bin ]]; then
  ln -sf "$NODE_DIR/bin/node" /usr/local/bin/node
  ln -sf "$NODE_DIR/bin/npm" /usr/local/bin/npm
  ln -sf "$NODE_DIR/bin/npx" /usr/local/bin/npx
else
  mkdir -p "$HOME/.local/bin"
  ln -sf "$NODE_DIR/bin/node" "$HOME/.local/bin/node"
  ln -sf "$NODE_DIR/bin/npm" "$HOME/.local/bin/npm"
  ln -sf "$NODE_DIR/bin/npx" "$HOME/.local/bin/npx"
  for profile in "$HOME/.profile" "$HOME/.bashrc"; do
    touch "$profile"
    grep -Fq "$NODE_DIR/bin" "$profile" || printf '\nexport PATH="%s/bin:$PATH"\n' "$NODE_DIR" >> "$profile"
  done
fi

cd "$REPO_DIR/vue"
npm install --no-save \
  @ionic/core@4.0.0-beta.12 \
  rollup@0.62.0 \
  rollup-plugin-terser@1.0.1 \
  rollup-plugin-typescript2@0.17.1 \
  rollup-plugin-vue@4.3.0 \
  tslib@1.9.3 \
  tslint@5.11.0 \
  tslint-ionic-rules@0.0.19 \
  typescript@3.1.1 \
  vue@2.5.17 \
  vue-template-compiler@2.5.17 \
  vue-class-component@6.2.0 \
  vue-property-decorator@7.2.0 \
  vue-router@3.0.1
npm run build
npm install --no-save jsdom@16.7.0

cat > "$REPO_DIR/.task-env" <<EOF
export PATH="$NODE_DIR/bin:\$PATH"
EOF
