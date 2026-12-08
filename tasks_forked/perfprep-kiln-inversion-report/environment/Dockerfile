FROM python:3.12-slim

COPY repo /app
COPY setup.sh /tmp/setup.sh
RUN sh /tmp/setup.sh && rm /tmp/setup.sh

WORKDIR /app
