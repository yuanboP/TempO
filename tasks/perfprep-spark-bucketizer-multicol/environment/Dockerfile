FROM ubuntu:24.04
ENV JAVA_HOME=/opt/jdk8
ENV SPARK_HOME=/workspace/spark
ENV MAVEN_OPTS="-Dmaven.repo.local=/workspace/.m2 -Xmx1536m -XX:MaxPermSize=512m"
ENV SPARK_LOCAL_IP=127.0.0.1
ENV PATH=/opt/jdk8/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/spark
