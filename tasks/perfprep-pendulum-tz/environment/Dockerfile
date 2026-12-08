FROM python:3.5

# python:3.5 is buildpack-deps based and already ships git/curl/ca-certificates,
# which setup.sh relies on for the clone.
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/pendulum
