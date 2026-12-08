# Pydantic v1 discriminated-unions perf-prep task. The old flat task had no base
# image; setup.sh installs the uv-managed Python 3.8 toolchain itself, so we only
# need git/curl/ca-certificates and a C toolchain. The full python:3.11-bookworm
# image already provides all of these.
FROM python:3.11-bookworm
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
