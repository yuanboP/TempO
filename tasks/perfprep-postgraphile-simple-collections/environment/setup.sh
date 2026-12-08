#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends ca-certificates curl git build-essential bzip2 python3
rm -rf /var/lib/apt/lists/*

NODE_VERSION=v9.11.2
curl -fsSL "https://nodejs.org/dist/${NODE_VERSION}/node-${NODE_VERSION}-linux-x64.tar.xz" -o /tmp/node.tar.xz
tar -xJf /tmp/node.tar.xz -C /opt
ln -sf "/opt/node-${NODE_VERSION}-linux-x64/bin/node" /usr/local/bin/node
ln -sf "/opt/node-${NODE_VERSION}-linux-x64/bin/npm" /usr/local/bin/npm
ln -sf "/opt/node-${NODE_VERSION}-linux-x64/bin/npx" /usr/local/bin/npx
curl -fsSL https://registry.npmjs.org/yarn/-/yarn-1.22.22.tgz -o /tmp/yarn.tgz
mkdir -p /opt/yarn
tar -xzf /tmp/yarn.tgz -C /opt/yarn --strip-components=1
ln -sf /opt/yarn/bin/yarn.js /usr/local/bin/yarn

rm -rf /workspace/postgraphile
git clone https://github.com/graphile/crystal.git /workspace/postgraphile
cd /workspace/postgraphile
git checkout --detach 840abd0aa32faa28937c524c11f36d763a74b4fd
rm -rf .git
yarn install --frozen-lockfile --ignore-engines

mkdir -p /tmp/postgraphile-prefetch
cat > /tmp/postgraphile-prefetch/package.json <<'JSON'
{"private":true,"dependencies":{"postgraphile-core":"4.0.0-beta.7.1","lru-cache":"4.1.2"}}
JSON
(cd /tmp/postgraphile-prefetch && yarn install --ignore-engines)
rm -rf /tmp/postgraphile-prefetch

curl -fsSL https://ftp.postgresql.org/pub/source/v9.6.24/postgresql-9.6.24.tar.bz2 -o /tmp/postgresql.tar.bz2
tar -xjf /tmp/postgresql.tar.bz2 -C /tmp
(cd /tmp/postgresql-9.6.24 && ./configure --prefix=/opt/pgsql96 --without-readline --without-zlib && make -j"$(nproc)" && make install)
useradd -m postgres || true
rm -rf /var/lib/postgraphile-pg
mkdir -p /var/lib/postgraphile-pg /var/run/postgraphile-pg
chown -R postgres:postgres /var/lib/postgraphile-pg /var/run/postgraphile-pg
su -s /bin/bash postgres -c "/opt/pgsql96/bin/initdb -D /var/lib/postgraphile-pg --auth=trust"
cat >> /var/lib/postgraphile-pg/postgresql.conf <<'PGCONF'
listen_addresses = '127.0.0.1'
port = 55432
unix_socket_directories = '/var/run/postgraphile-pg'
PGCONF
chown postgres:postgres /var/lib/postgraphile-pg/postgresql.conf
# -w makes pg_ctl block until the server actually accepts connections. Without it
# pg_ctl returns as soon as it forks the postmaster ("server starting"), and the
# immediately-following createdb races the still-initializing server and dies with
# "could not connect ... Connection refused". Poll pg_isready as a belt-and-suspenders.
su -s /bin/bash postgres -c "/opt/pgsql96/bin/pg_ctl -D /var/lib/postgraphile-pg -l /var/lib/postgraphile-pg/server.log -w -t 60 start"
for _ in $(seq 1 60); do
  /opt/pgsql96/bin/pg_isready -h 127.0.0.1 -p 55432 -U postgres && break
  sleep 1
done
/opt/pgsql96/bin/createdb -h 127.0.0.1 -p 55432 -U postgres postgraphile_test
/opt/pgsql96/bin/createdb -h 127.0.0.1 -p 55432 -U postgres postgraphile_bench
scripts/build
