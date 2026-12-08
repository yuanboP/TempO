FROM python:3.12-bookworm

ENV PYGLET_HEADLESS=1
ENV EGL_PLATFORM=surfaceless

# setup.sh installs the EGL/GL/fontconfig runtime libraries and git itself.
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /workspace/pyglet
