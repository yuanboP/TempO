# react-relay RSC-environment perf-prep task. The old flat task had no base image;
# setup.sh drives corepack yarn and (via a small python fallback) the GitHub tarball
# API. node:18-bullseye provides corepack, python3, git and curl, and supports the
# `--conditions=react-server` flag the RSC verifier needs.
FROM node:18-bullseye
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/relay
