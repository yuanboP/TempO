FROM python:3.11-bookworm
ENV PYTHONHASHSEED=0
ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/ibis
