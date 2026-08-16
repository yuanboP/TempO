FROM node:16-bullseye
COPY setup.sh /tmp/setup.sh
RUN bash /tmp/setup.sh /app && rm -f /tmp/setup.sh
WORKDIR /app
