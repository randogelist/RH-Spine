# syntax=docker/dockerfile:1
FROM debian:bookworm-slim

ARG LEAN_TOOLCHAIN=leanprover/lean4:v4.33.1
ARG WORK_UID=1001
ARG WORK_GID=1001

ENV DEBIAN_FRONTEND=noninteractive \
    HOME=/home/lean \
    ELAN_HOME=/home/lean/.elan \
    PATH=/home/lean/.elan/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    LEAN_TOOLCHAIN=${LEAN_TOOLCHAIN}

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       bash build-essential ca-certificates curl findutils git jq libgmp-dev \
       procps python3 rsync tar tini unzip xz-utils zstd \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --gid "${WORK_GID}" lean \
    && useradd --uid "${WORK_UID}" --gid "${WORK_GID}" --create-home --shell /bin/bash lean

USER lean
WORKDIR /home/lean

RUN curl --fail --location --retry 3 \
      https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh \
      -o /tmp/elan-init.sh \
    && sh /tmp/elan-init.sh -y --default-toolchain none \
    && rm -f /tmp/elan-init.sh \
    && elan toolchain install "${LEAN_TOOLCHAIN}" \
    && elan default "${LEAN_TOOLCHAIN}"

WORKDIR /workbench

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["bash", "-lc", "trap : TERM INT; sleep infinity & wait"]
