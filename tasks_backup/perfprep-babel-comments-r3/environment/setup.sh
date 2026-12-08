#!/usr/bin/env bash
set -euo pipefail

repo_dir="${1:-/app}"
rm -rf "$repo_dir"
git clone https://github.com/babel/babel.git "$repo_dir"
cd "$repo_dir"
git checkout 8a3e0fd960c4b9ca8b8b59276e2d48492f8c7226
rm -rf .git

cat > /usr/local/bin/yarn <<'YARN'
#!/usr/bin/env bash
set -euo pipefail
repo_root="$PWD"
while [[ "$repo_root" != "/" && ! -f "$repo_root/.yarn/releases/yarn-2.4.1.cjs" ]]; do
  repo_root="$(dirname "$repo_root")"
done
exec node "$repo_root/.yarn/releases/yarn-2.4.1.cjs" "$@"
YARN
chmod +x /usr/local/bin/yarn

yarn install --immutable
cat > /tmp/babel-build-cpus.cjs <<'CPUS'
const os = require("os");
const realCpus = os.cpus;
os.cpus = () => {
  const cpus = realCpus();
  if (cpus.length < 2) return [cpus[0], cpus[0]];
  return cpus.length % 2 === 0 ? cpus : cpus.slice(0, -1);
};
CPUS
NODE_OPTIONS="--require=/tmp/babel-build-cpus.cjs ${NODE_OPTIONS:-}" make build
rm -f /tmp/babel-build-cpus.cjs
