FROM ghcr.io/truenas/middleware:master

RUN FAKE_ENV=1 /usr/bin/install-dev-tools

# TrueNAS no longer ships the docker SDK, but apps libraries up to 2.3.22 import it and the catalog keeps
# app versions that use them. Middleware renders apps with its own stand-in for the SDK, use the same one.
# FIXME: Remove once middleware drops docker_sdk_shim (TrueNAS 29)
RUN python3 -c 'import importlib.util, os, sysconfig; \
shim = os.path.join(os.path.dirname(importlib.util.find_spec("middlewared").origin), "plugins/apps/ix_apps/docker_sdk_shim"); \
assert os.path.isdir(os.path.join(shim, "docker")), shim; \
site = sysconfig.get_path("purelib"); os.makedirs(site, exist_ok=True); \
open(os.path.join(site, "docker_sdk_shim.pth"), "w").write(shim + "\n")' \
    && python3 -c 'import docker; docker.from_env'

ENV PYTHONUNBUFFERED=1
ENV WORK_DIR=/app
RUN mkdir -p ${WORK_DIR}
WORKDIR ${WORK_DIR}

# Copy only dependency files first for better layer caching
COPY pyproject.toml ${WORK_DIR}/
RUN pip install --break-system-packages --no-cache-dir --ignore-installed .

# Copy the rest of the application code
COPY . ${WORK_DIR}/

# Reinstall in case any package metadata changed
RUN pip install --break-system-packages --no-cache-dir --no-deps --ignore-installed .
