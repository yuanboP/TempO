FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/postgraphile
