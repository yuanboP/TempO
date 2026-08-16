#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends ca-certificates g++ git python3 valgrind

rm -rf /root/doctest
git clone --quiet https://github.com/doctest/doctest.git /root/doctest
git -C /root/doctest checkout --quiet 2bca347f86318c70fdd3fb630463f527ad27b2bc
rm -rf /root/doctest/.git
chmod -R a+rwX /root/doctest
