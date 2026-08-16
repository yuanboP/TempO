#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
"$SCRIPT_DIR/reference_careful.sh"
cd /workspace/boost-json
base64 -d <<'PATCH' | gzip -d | patch -p1
H4sICI7bZWoCA25haXZlLWRlbHRhLnBhdGNoANWUzXLaMBDH7zzFnoipccDEfJkmwyP0DTSytQUl
RvJIMi3N8O6VkQk4IzqeTg9UF81oV9r/b7W7URQBHXGRFxXDUSalNqNXLcWIoaG8GJVUaSRcGPm4
LcteGIaQdXdfryGKx/FsOIPwtM9hve5Bvb59AeuMwpCVO9CGpanmv5AYoErRA2FYmi2BZxh7XGT2
irlp+YQfPntrkuqr8zeKi80LMK5zqhgywuSOCMlQ16Hdy3wjZO1GtlSwAlXw+QByKbTpD2wkhgUa
XPkv9kGWqKiN/tzlDZegSTJc1AmaTIdx8pGheqXnJAXlwJ2+H63mE+lecgYKc6nYCScYuPN3t9XL
x/yIu7KgOZKM5m/BLBnCw8+HQZO9Yy90YezXFiAFadKc4YaLQB+0wV2aolJSkdw+1z+rusRsKVpd
UMKw9WVXFoWmUgKMqs5ZPTaJSSaucpJlUzltca5M/om264rrJG325KTNY6+0Nzz4JA3BlSPZc/zR
XZ9PBjRC5o2QxcQrxMXzaQHM/1IO/x5A0OrRsN2PtsRtR8LgcuWKoqno6EXbBqEF2dOiwgDzm8CO
czF1nMupl9POnFnyB0w7CU4uxNw559LVfDx+8nJWHUCr/4R06UhjfwsxWWUF3iR15vtGtGOiQfQP
sHq/CVgb7xwvdrMnnsy9eKIqbuHdLdhvfvx/AxEJAAA=
PATCH
