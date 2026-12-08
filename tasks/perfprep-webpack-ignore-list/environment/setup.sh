#!/usr/bin/env bash
set -euo pipefail

REPO=/workspace/webpack
NODE_DIR=/opt/node-v8.17.0-linux-x64
YARN_JS=/opt/yarn-1.22.22.js

rm -rf "$REPO"
git clone https://github.com/webpack/webpack.git "$REPO"
cd "$REPO"
git checkout 3dc0d4e807f4828458bd01a82f8f3dcddc44b39e
rm -rf .git

if [ ! -x "$NODE_DIR/bin/node" ]; then
  curl -fsSL https://nodejs.org/dist/v8.17.0/node-v8.17.0-linux-x64.tar.xz -o /tmp/node-v8.17.0-linux-x64.tar.xz
  tar -xJf /tmp/node-v8.17.0-linux-x64.tar.xz -C /opt
  rm /tmp/node-v8.17.0-linux-x64.tar.xz
fi
if [ ! -f "$YARN_JS" ]; then
  curl -fsSL https://github.com/yarnpkg/yarn/releases/download/v1.22.22/yarn-1.22.22.js -o "$YARN_JS"
fi
ln -sf "$NODE_DIR/bin/node" /usr/local/bin/node
ln -sf "$NODE_DIR/bin/npm" /usr/local/bin/npm
cat > /usr/local/bin/yarn <<YARN
#!/usr/bin/env bash
exec "$NODE_DIR/bin/node" "$YARN_JS" "\$@"
YARN
chmod +x /usr/local/bin/yarn

node --version
yarn --version
yarn install --frozen-lockfile
