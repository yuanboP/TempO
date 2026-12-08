FROM node:20-bookworm

# Base tools. setup.sh fetches the pinned Gun tarball over public HTTPS (codeload),
# downloads its own node7 + Playwright, and uses `apt download` to stage browser
# libs — so we install git/curl/xz and run apt-get update, but keep the package
# lists in place (setup.sh's `apt download` needs the indexes).
RUN apt-get update && apt-get install -y --no-install-recommends \
        git ca-certificates curl xz-utils

WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/gun
