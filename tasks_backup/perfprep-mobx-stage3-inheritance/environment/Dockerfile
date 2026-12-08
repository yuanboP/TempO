FROM node:24.16.0-bookworm

# node:24.16.0-bookworm ships git, which setup.sh uses to clone MobX.
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
