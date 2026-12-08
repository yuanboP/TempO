#!/usr/bin/env bash
set -euo pipefail

BEFORE_SHA="27ab46afb81faa1bc05a2558ac8f597432950053"
REPO="/root/plotly.py"
CONDA_DIR="/opt/conda"
ENV_NAME="plotly-py36"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
  ca-certificates curl git bzip2 xvfb \
  nodejs npm \
  libgtk2.0-0 libgtk-3-0 libnss3 libxss1 libasound2 \
  libxtst6 libx11-xcb1 libdrm2 libgbm1
rm -rf /var/lib/apt/lists/*

rm -rf "$REPO"
git clone --no-tags https://github.com/plotly/plotly.py.git "$REPO"
git -C "$REPO" checkout --detach "$BEFORE_SHA"
rm -rf "$REPO/.git"

if [[ ! -x "$CONDA_DIR/bin/conda" ]]; then
  curl -fsSL -o /tmp/miniconda.sh \
    https://repo.anaconda.com/miniconda/Miniconda3-py39_23.3.1-0-Linux-x86_64.sh
  bash /tmp/miniconda.sh -b -p "$CONDA_DIR"
  rm /tmp/miniconda.sh
fi

"$CONDA_DIR/bin/conda" config --system --set channel_priority flexible
"$CONDA_DIR/bin/conda" create -y -n "$ENV_NAME" -c plotly -c defaults \
  python=3.6 pip "plotly-orca>=1.1,<1.2" requests six pytz retrying \
  psutil pandas decorator pytest mock nose poppler
PYTHON="$CONDA_DIR/envs/$ENV_NAME/bin/python"
PIP="$CONDA_DIR/envs/$ENV_NAME/bin/pip"
"$PIP" install "tox<4"
cd "$REPO"
mkdir -p "$HOME/.plotly"
"$PIP" install -e . --no-deps
TOX_TESTENV_PASSENV=HOME PLOTLY_TOX_PYTHON_36="$PYTHON" "$CONDA_DIR/envs/$ENV_NAME/bin/tox" -e py36-core
"$PYTHON" setup.py build

cat > /etc/profile.d/plotly-benchmark.sh <<EOF
export PATH="$CONDA_DIR/envs/$ENV_NAME/bin:\$PATH"
export PLOTLY_REPO="$REPO"
export PLOTLY_PYTHON="$PYTHON"
EOF
