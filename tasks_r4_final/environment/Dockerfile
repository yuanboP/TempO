FROM php:8.3-cli-bookworm

# git/ca-certificates: clone the upstream repository over https
# unzip: composer dist installs
# openssl: the grader generates a self-signed certificate for its local server
# python3 + python3-h2: the grader's HTTP/2 test server
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        git \
        ca-certificates \
        unzip \
        openssl \
        python3 \
        python3-h2 \
 && rm -rf /var/lib/apt/lists/*

COPY --from=composer:2 /usr/bin/composer /usr/bin/composer

COPY setup.sh /tmp/setup.sh
RUN bash /tmp/setup.sh && rm /tmp/setup.sh

WORKDIR /app/guzzle
