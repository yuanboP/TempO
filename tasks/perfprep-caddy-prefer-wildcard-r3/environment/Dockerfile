FROM python:3.11
# setup.sh installs Go to /usr/local/go but only exports PATH within its own shell;
# persist it so the verifier's `go build` resolves `go` at test time.
ENV PATH="/usr/local/go/bin:${PATH}"
WORKDIR /root
COPY setup.sh /root/setup.sh
RUN bash /root/setup.sh
WORKDIR /app
