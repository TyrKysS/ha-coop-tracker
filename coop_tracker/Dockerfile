FROM python:3.13-slim-trixie

ARG BUILD_VERSION=dev
ARG BUILD_ARCH=amd64

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY model ./model
COPY coop ./coop

CMD ["python", "-m", "coop"]

LABEL \
    org.opencontainers.image.licenses="Apache-2.0" \
    io.hass.version="${BUILD_VERSION}" \
    io.hass.type="app" \
    io.hass.arch="${BUILD_ARCH}"
