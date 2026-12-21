ARG PLAYWRIGHT_VERSION
FROM mcr.microsoft.com/playwright:v${PLAYWRIGHT_VERSION}-noble

COPY tooling/versions.env /opt/toolchain/versions.env
COPY tooling/bin/setup /opt/toolchain/setup

ENV TOOLCHAIN_BIN=/usr/local/bin \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

RUN bash /opt/toolchain/setup --install && bash /opt/toolchain/setup --verify

WORKDIR /workspace
