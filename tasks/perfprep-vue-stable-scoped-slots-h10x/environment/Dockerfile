# Vue stable-scoped-slots perf-prep task. Base carries the Playwright browsers used
# by the verifier; setup.sh additionally installs the legacy Node 10 toolchain that
# Vue 2.6-era builds require and clones + builds the repo.
FROM mcr.microsoft.com/playwright:v1.55.0-noble
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/vue
