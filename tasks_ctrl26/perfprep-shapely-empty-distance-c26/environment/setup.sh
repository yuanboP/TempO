#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  build-essential \
  ca-certificates \
  cmake \
  git \
  ninja-build \
  pkg-config \
  python3-dev
rm -rf /var/lib/apt/lists/*

rm -rf /tmp/geos-src /tmp/geos-build /opt/geos
mkdir -p /tmp/geos-src
git -C /tmp/geos-src init -q
git -C /tmp/geos-src remote add origin https://github.com/libgeos/geos.git
git -C /tmp/geos-src fetch -q --depth 1 origin 8f2364fc2c3eecc915e224f5d0e8399bb96d4e4c
git -C /tmp/geos-src checkout -q --detach FETCH_HEAD
cmake -S /tmp/geos-src -B /tmp/geos-build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=/opt/geos \
  -DBUILD_TESTING=OFF \
  -DBUILD_DOCUMENTATION=OFF \
  -DBUILD_GEOSOP=OFF
cmake --build /tmp/geos-build --target install --parallel 2
printf '%s\n' /opt/geos/lib > /etc/ld.so.conf.d/geos-local.conf
ldconfig
rm -rf /tmp/geos-src /tmp/geos-build

rm -rf /app/shapely
mkdir -p /app/shapely
cd /app/shapely
git init -q
git remote add origin https://github.com/shapely/shapely.git
git fetch -q --depth 1 origin 703df27ec61bef4e2ebacfc791c0c01947ae47a8
git checkout -q --detach FETCH_HEAD
rm -rf .git

export GEOS_CONFIG=/opt/geos/bin/geos-config
python -m pip install --no-cache-dir --upgrade pip
python -m pip install --no-cache-dir \
  'setuptools>=77.0.3' \
  wheel \
  Cython \
  'numpy>=1.25,<3' \
  pytest
python -m pip install --no-cache-dir --no-build-isolation -e /app/shapely

cat > /etc/profile.d/shapely-task.sh <<'PROFILE'
export GEOS_CONFIG=/opt/geos/bin/geos-config
export LD_LIBRARY_PATH=/opt/geos/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}
cd /app/shapely
PROFILE

chmod -R a+rwX /app/shapely
