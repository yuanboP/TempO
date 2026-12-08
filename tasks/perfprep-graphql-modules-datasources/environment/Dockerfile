FROM node:10.15.3
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN mkdir -p /app/graphql-modules && TARGET_DIR=/app/graphql-modules bash /root/setup.sh
WORKDIR /app/graphql-modules
