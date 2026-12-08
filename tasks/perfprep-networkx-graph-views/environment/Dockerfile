# bullseye ships OpenSSL 1.1.1, required so the Python 3.6 built from source in
# setup.sh gets a working ssl module (Python 3.6 fails to build ssl against
# OpenSSL 3.x, which would break its live pip install).
FROM python:3.12-bullseye
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/networkx
