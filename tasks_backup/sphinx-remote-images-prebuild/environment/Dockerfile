# Python (Sphinx) task. Base is the flat task's docker_image (debian:12-slim).
# setup.sh runs its own `apt-get update && apt-get install` (bzip2 ca-certificates
# curl git) and provisions a Python 3.6 micromamba venv, so no extra apt layer is
# needed here.
FROM debian:12-slim
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN sh /root/setup.sh
WORKDIR /app
