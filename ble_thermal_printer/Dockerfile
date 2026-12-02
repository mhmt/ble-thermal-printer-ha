ARG BUILD_FROM=ghcr.io/home-assistant/base-python:3.14-alpine3.24
FROM ${BUILD_FROM}

# The printer client (https://github.com/mhmt/ble-thermal-printer), pinned to a commit.
ARG CLIENT_REF=14d86adb84e0cee08fe4bf07c733b4c312131b92

# Build tools are only used if a dependency has no prebuilt wheel for this platform.
RUN apk add --no-cache font-dejavu \
    && apk add --no-cache --virtual .build-deps gcc musl-dev \
    && pip install --no-cache-dir --prefer-binary \
        "ble-thermal-printer[hass] @ https://github.com/mhmt/ble-thermal-printer/archive/${CLIENT_REF}.tar.gz" \
    && apk del .build-deps

COPY run.sh /
RUN chmod a+x /run.sh

CMD ["/run.sh"]
