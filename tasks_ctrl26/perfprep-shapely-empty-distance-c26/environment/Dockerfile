FROM python:3.12-bookworm
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
ENV GEOS_CONFIG=/opt/geos/bin/geos-config
ENV LD_LIBRARY_PATH=/opt/geos/lib
WORKDIR /app/shapely
