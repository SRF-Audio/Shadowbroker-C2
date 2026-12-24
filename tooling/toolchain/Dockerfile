FROM mcr.microsoft.com/playwright:v1.64.1-noble@sha256:2f05f8a734509a7b3f26a912639488ee08f58a7b292d14d62271bcff9038768f

COPY tooling/versions.env /opt/toolchain/versions.env
COPY tooling/bin/setup /opt/toolchain/setup

ENV TOOLCHAIN_BIN=/usr/local/bin \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

RUN bash /opt/toolchain/setup --install && bash /opt/toolchain/setup --verify

WORKDIR /workspace
