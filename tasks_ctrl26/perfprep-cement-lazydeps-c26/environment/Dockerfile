FROM python:3.12-bookworm
WORKDIR /root
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
# The verifier oracle needs PyYAML to author .generate.yml fixtures.
RUN python -m pip install --disable-pip-version-check --no-cache-dir pyyaml
WORKDIR /app
