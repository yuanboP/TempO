#!/usr/bin/env bash
set -euxo pipefail

rm -rf /workspace/graphql-modules
git clone https://github.com/graphql-hive/graphql-modules.git /workspace/graphql-modules
cd /workspace/graphql-modules
git checkout 9e98899231af8d9c50d6b89afb9ef86c7f13a262
rm -rf .git

rm -rf /workspace/.tools
npm install --prefix /workspace/.tools yarn@1.22.22
/workspace/.tools/node_modules/.bin/yarn install --frozen-lockfile --ignore-scripts --network-timeout 600000
/workspace/.tools/node_modules/.bin/yarn build
