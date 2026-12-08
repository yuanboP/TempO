# bullseye ships OpenSSL 1.1.1, required to compile the Python 2.7 built from
# source in setup.sh (Python 2.7's ssl module does not build against OpenSSL 3.x).
FROM python:3.12-bullseye
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/jinja
