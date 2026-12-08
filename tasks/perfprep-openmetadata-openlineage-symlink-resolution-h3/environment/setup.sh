#!/usr/bin/env bash
set -euo pipefail
export GH_TOKEN=
unset PYTHONPATH
export HOME=/tmp/harbor-home
mkdir -p "$HOME"
ROOT=/workspace/OpenMetadata
PARENT=45295b7d674e61273ab85ddbb43abba94d7d239d
rm -rf "$ROOT"
git clone --filter=blob:none --no-checkout https://github.com/open-metadata/OpenMetadata.git "$ROOT"
git -C "$ROOT" checkout --detach "$PARENT"
rm -rf "$ROOT/.git"
cd "$ROOT"
python -m venv .bootstrap
.bootstrap/bin/python -m pip install --disable-pip-version-check --quiet uv
.bootstrap/bin/uv venv .venv
.bootstrap/bin/uv pip install --python .venv/bin/python 'pydantic>=2.7,<2.12' pydantic-settings cachetools requests PyYAML python-dateutil typing-inspect sqlalchemy jsonpatch tenacity email-validator 'datamodel-code-generator==0.25.6'
rm -rf ingestion/src/metadata/generated
mkdir -p ingestion/src/metadata/generated
.venv/bin/python scripts/datamodel_generation.py
.bootstrap/bin/uv pip install --python .venv/bin/python -e ingestion
.venv/bin/python - <<'PY'
import json
import urllib.request
with urllib.request.urlopen("https://pypi.org/pypi/openmetadata-ingestion/1.13.1.1/json") as response:
    payload = json.load(response)
wheel = next(item for item in payload["urls"] if item["filename"].endswith(".whl"))
urllib.request.urlretrieve(wheel["url"], "/tmp/openmetadata-ingestion.whl")
PY
.venv/bin/python - <<'PY'
from pathlib import Path
from zipfile import ZipFile
target = Path("ingestion/src")
with ZipFile("/tmp/openmetadata-ingestion.whl") as archive:
    for name in archive.namelist():
        if name.startswith("metadata/generated/antlr/"):
            archive.extract(name, target)
PY
rm -f /tmp/openmetadata-ingestion.whl
rm -rf .bootstrap
PYTHONPATH=ingestion/src .venv/bin/python - <<'PY'
from metadata.ingestion.source.pipeline.openlineage.metadata import OpenlineageSource
assert OpenlineageSource.__name__ == "OpenlineageSource"
PY
