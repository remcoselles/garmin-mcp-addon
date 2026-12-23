FROM python:3.12-slim

# Pinned commit of Taxuspt/garmin_mcp. To update: see README.
ARG GARMIN_MCP_COMMIT=479a332f621787fc84123039c2abab5f4eb4a993
ARG BUILD_VERSION=dev
ARG BUILD_ARCH=aarch64

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1

# requirements.txt is exported from the uv.lock of that same commit (with hashes).
COPY requirements.txt /tmp/requirements.txt
RUN pip install --require-hashes -r /tmp/requirements.txt \
 && pip install --no-deps "https://github.com/Taxuspt/garmin_mcp/archive/${GARMIN_MCP_COMMIT}.tar.gz"

COPY run.py /run.py

LABEL io.hass.type="app" \
      io.hass.version="${BUILD_VERSION}" \
      io.hass.arch="${BUILD_ARCH}"

CMD ["python", "/run.py"]
