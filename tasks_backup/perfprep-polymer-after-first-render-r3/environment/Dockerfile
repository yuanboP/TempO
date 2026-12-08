FROM node:4.9.1
# node:4.9.1 is built on Debian jessie (EOL): its apt mirrors 404. Repoint to the archive so the
# harness's agent-install step (apt-get install curl ripgrep) works. Release files are expired → skip the check.
RUN sed -i -e 's|deb.debian.org|archive.debian.org|g' -e 's|security.debian.org|archive.debian.org|g' \
    -e 's|httpredir.debian.org|archive.debian.org|g' -e '/jessie-updates/d' /etc/apt/sources.list \
    && echo 'Acquire::Check-Valid-Until "false";' > /etc/apt/apt.conf.d/99no-check-valid
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
