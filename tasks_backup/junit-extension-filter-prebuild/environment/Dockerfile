FROM eclipse-temurin:21-jdk
WORKDIR /root
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
ENV JAVA_HOME=/workspace/.jdk-21
ENV PATH=/workspace/.jdk-21/bin:/usr/local/bin:/usr/bin:/bin
WORKDIR /workspace/junit-framework
