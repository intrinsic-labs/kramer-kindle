# The device-script environment: the repo's own Alpine armv7 userland plus stubs
# for the Kindle-only commands (they log every call).
ARG BASE=kpub-alpine:3.24.4-armv7
FROM ${BASE}
COPY stubs/ /usr/local/bin/
RUN chmod +x /usr/local/bin/*
