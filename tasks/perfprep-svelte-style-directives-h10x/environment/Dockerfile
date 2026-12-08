# Svelte style-directives perf-prep task. node:14-bullseye matches the toolchain the
# Svelte 3.x build expects; setup.sh installs yarn and builds the repo. The base
# already ships git, curl and a C/Python build toolchain.
FROM node:14-bullseye
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/svelte
