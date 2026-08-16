#!/usr/bin/env bash
set -uo pipefail

repo_dir="${FALCON_REPO:-/app/falcon}"
oracle_path="${FALCON_ORACLE:-/tests/oracle.py}"

if [[ ! -d "${repo_dir}" ]]; then
  printf '%s\n' '{"detail":"Falcon repository is unavailable","functional":false,"metric":{"name":"media_handler_serialize_calls","reads":1000,"value":null},"verdict":"FAIL(verifier-error)"}'
  exit 1
fi
if [[ ! -f "${oracle_path}" ]]; then
  printf '%s\n' '{"detail":"Falcon oracle is unavailable","functional":false,"metric":{"name":"media_handler_serialize_calls","reads":1000,"value":null},"verdict":"FAIL(verifier-error)"}'
  exit 1
fi
cd "${repo_dir}" || {
  printf '%s\n' '{"detail":"Falcon repository could not be entered","functional":false,"metric":{"name":"media_handler_serialize_calls","reads":1000,"value":null},"verdict":"FAIL(verifier-error)"}'
  exit 1
}
exec python "${oracle_path}"
