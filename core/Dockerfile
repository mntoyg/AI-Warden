# syntax=docker/dockerfile:1.7
# =============================================================================
#  AI Warden - Hardened Agent Sandbox Image
# -----------------------------------------------------------------------------
#  Runs autonomous AI coding agents (Claude Code, Aider, Codex, Hermes) as an
#  unprivileged user, with every Linux capability dropped at runtime and all
#  egress forced through the warden-egress-proxy allowlist.
#
#  Build:  docker build -f core/Dockerfile -t ai-warden/agent:latest .
#
#  Never run this image with --privileged, --cap-add, --network host, or a
#  bind mount of the Docker socket. See docs/THREAT_MODEL.md.
# =============================================================================

FROM python:3.11-slim-bookworm

# --- Build-time knobs --------------------------------------------------------
ARG NODE_MAJOR=20
ARG AI_UID=1001
ARG AI_GID=1001
# Agent CLIs installed globally from npm.
ARG NPM_AGENTS="@anthropic-ai/claude-code @openai/codex"
# Extra packages folded in at build time (e.g. a Hermes Agent distribution).
ARG EXTRA_PIP_PACKAGES=""
ARG EXTRA_NPM_PACKAGES=""

LABEL org.opencontainers.image.title="AI Warden Agent Sandbox" \
      org.opencontainers.image.description="Zero-Trust isolation sandbox for autonomous AI coding agents" \
      org.opencontainers.image.source="https://github.com/mntoyg/AI-Warden" \
      org.opencontainers.image.licenses="MIT" \
      ai.warden.role="agent-sandbox"

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NPM_CONFIG_FUND=false \
    NPM_CONFIG_AUDIT=false \
    NPM_CONFIG_UPDATE_NOTIFIER=false

# -----------------------------------------------------------------------------
# 1. Base OS + toolchain
#
#    Package versions are deliberately not pinned (hadolint DL3008). Debian
#    point releases are dropped from the mirrors as they are superseded, so a
#    fully pinned image stops building within weeks - and an image nobody can
#    rebuild is a worse security outcome than a floating minor version. Rebuild
#    regularly and re-run ./scripts/verify-isolation.sh.
#
#    Pending Debian security updates are applied on every build. The base tag
#    is only refreshed when Docker Hub rebuilds it, so without the upgrade an
#    image built today inherits whatever was vulnerable the day the base was
#    cut - this is how libpcre2 10.42-1 (CVE-2026-86145, CVE-2026-89161, both
#    HIGH, fixed in +deb12u1) reached both images and tripped the CI gate.
# -----------------------------------------------------------------------------
# hadolint ignore=DL3008
RUN set -eux; \
    apt-get update; \
    apt-get upgrade -y --no-install-recommends; \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        gnupg \
        git \
        openssh-client \
        build-essential \
        pkg-config \
        python3 \
        python3-venv \
        python3-dev \
        python3-pip \
        ripgrep \
        jq \
        less \
        nano \
        vim-tiny \
        procps \
        psmisc \
        file \
        unzip \
        tar \
        gzip \
        iproute2 \
        dnsutils \
        netcat-openbsd \
        libcap2-bin; \
    rm -rf /var/lib/apt/lists/*

# The official Python base includes global setuptools and wheel copies used by
# the interpreter/bootstrap path. Keep those tools on the versions already
# validated in the agent venv to avoid shipping their vulnerable bundled deps.
RUN set -eux; \
    python3 -m pip install --no-cache-dir --upgrade \
        'setuptools==84.2.1' \
        'wheel==0.48.0'; \
    python3 -c 'import setuptools, wheel; assert setuptools.__version__ == "84.2.1"; assert wheel.__version__ == "0.48.0"'

# SoupSieve's security-fixed releases rely on Python 3.11.5+ regex behavior.
# Keep the current Python 3.11 line and fail the build if the base ever drifts
# below that minimum.
RUN python3 -c 'import sys; sys.exit("Python 3.11.5 or newer is required") if sys.version_info < (3, 11, 5) else print(sys.version)'

# -----------------------------------------------------------------------------
# 2. Node.js (NodeSource) - required by Claude Code and the Codex CLI
#
#    NodeSource's setup script exits 0 even when it fails to import its signing
#    key (seen in CI: "curl: (35) Recv failure: Connection reset by peer" ->
#    "Error: Failed to download and import the NodeSource signing key (Exit
#    Code: 0)"). set -e cannot see that, and `apt-get install nodejs` then
#    silently installs Debian's nodejs 18 instead - a build step reporting
#    success while doing nothing. So retry until apt's candidate really is
#    ${NODE_MAJOR}.x, refuse the fallback, and check the installed major too.
# -----------------------------------------------------------------------------
# hadolint ignore=DL3008
RUN set -eux; \
    curl -fsSL "https://deb.nodesource.com/setup_${NODE_MAJOR}.x" -o /tmp/nodesource_setup.sh; \
    for attempt in 1 2 3; do \
        bash /tmp/nodesource_setup.sh; \
        case "$(apt-cache policy nodejs)" in \
            *"Candidate: ${NODE_MAJOR}."*) break ;; \
        esac; \
        echo "NodeSource ${NODE_MAJOR}.x repo not configured (attempt ${attempt}/3)" >&2; \
        sleep $((attempt * 10)); \
    done; \
    case "$(apt-cache policy nodejs)" in \
        *"Candidate: ${NODE_MAJOR}."*) ;; \
        *) echo "refusing Debian's nodejs: NodeSource ${NODE_MAJOR}.x is unavailable" >&2; exit 1 ;; \
    esac; \
    apt-get install -y --no-install-recommends nodejs; \
    rm -f /tmp/nodesource_setup.sh; \
    rm -rf /var/lib/apt/lists/*; \
    case "$(node --version)" in \
        "v${NODE_MAJOR}."*) ;; \
        *) echo "installed node $(node --version) is not ${NODE_MAJOR}.x" >&2; exit 1 ;; \
    esac; \
    npm install -g npm@11.21.3; \
    npm --version

# -----------------------------------------------------------------------------
# 3. Unprivileged runtime user
#    - locked password; the sudo package is never installed
#    - owns /workspace and its own npm prefix so nothing ever needs root
# -----------------------------------------------------------------------------
RUN set -eux; \
    groupadd --gid "${AI_GID}" ai_user; \
    useradd --uid "${AI_UID}" --gid "${AI_GID}" --shell /bin/bash \
            --home-dir /home/ai_user --create-home ai_user; \
    passwd --lock ai_user; \
    : "--- out-of-band sentinel identity (see docker-compose.yml) ---"; \
    groupadd --gid 1002 warden_mon; \
    useradd --uid 1002 --gid 1002 --shell /usr/sbin/nologin \
            --home-dir /home/warden_mon --create-home warden_mon; \
    passwd --lock warden_mon; \
    mkdir -p /workspace /run/warden /opt/agents \
             /home/ai_user/.npm-global /home/ai_user/.cache \
             /home/ai_user/.aws /home/ai_user/.ssh; \
    chmod 0700 /home/ai_user/.ssh; \
    chown -R ai_user:ai_user /workspace /run/warden /home/ai_user

# -----------------------------------------------------------------------------
# 4. Agent CLIs
#    npm globals live in root-owned /usr/local so the agent cannot rewrite its
#    own binaries; python agents live in an isolated venv on PATH.
# -----------------------------------------------------------------------------
# Agent CLIs are intentionally unpinned (hadolint DL3016): the point is to run
# the current release of Claude Code / Codex. Pin them via the NPM_AGENTS build
# arg when you need a byte-reproducible image.
# hadolint ignore=DL3016
RUN set -eux; \
    npm install -g --omit=dev ${NPM_AGENTS} ${EXTRA_NPM_PACKAGES}; \
    npm cache clean --force

COPY scripts/patch_aider_metadata.py /tmp/patch_aider_metadata.py
# Aider 0.86.2 pins dependencies below scanner-reported fixed versions.
# Patch exact upstream pins and install selected direct dependency versions.
RUN set -eux; \
    python3 -m venv /opt/agents/venv; \
    /opt/agents/venv/bin/pip install --no-cache-dir --upgrade pip setuptools wheel; \
    /opt/agents/venv/bin/pip install --no-cache-dir aider-chat==0.86.2 ${EXTRA_PIP_PACKAGES}; \
    /opt/agents/venv/bin/python /tmp/patch_aider_metadata.py; \
    /opt/agents/venv/bin/pip install --no-cache-dir --upgrade --no-deps \
        'aiohttp==3.14.4' \
        'anyio==4.14.2' \
        'boto3==1.43.1' \
        'botocore==1.43.1' \
        'certifi==2026.10.18' \
        'fastapi==0.136.3' \
        'fsspec==2026.6.0' \
        'GitPython==3.2.1' \
        'importlib-metadata==8.0.0' \
        'jmespath==1.0.1' \
        'litellm==1.101.3' \
        'pillow==13.0.0' \
        'pydantic-settings==2.14.1' \
        'setuptools==84.2.1' \
        's3transfer==0.17.0' \
        'starlette==1.3.1' \
        'soupsieve==4.0.0' \
        'urllib3==2.8.0' \
        'yarl==1.25.1'; \
    /opt/agents/venv/bin/pip check; \
    /opt/agents/venv/bin/aider --version; \
    ln -sf /opt/agents/venv/bin/aider /usr/local/bin/aider

# -----------------------------------------------------------------------------
# 5. Warden supervisor runtime
#
#    The tripwire imports nothing outside the standard library, so this venv
#    installs no packages - and is built --without-pip so it does not ship a
#    package manager either. That removes the bundled pip/setuptools (which
#    were the only CVE-carrying components the warden itself owned) and leaves
#    the supervisor runtime with nothing to install anything with.
#
#    It exists for isolation: the agent can `pip install --user`, and a venv
#    built without system site-packages gives the monitor an interpreter whose
#    import path the agent cannot reach into.
# -----------------------------------------------------------------------------
RUN set -eux; \
    python3 -m venv --without-pip /opt/warden/venv; \
    /opt/warden/venv/bin/python3 -c 'import ctypes, select, struct; print("warden runtime ok")'

# -----------------------------------------------------------------------------
# 6. Warden runtime files
# -----------------------------------------------------------------------------
COPY monitors/canary_monitor.py         /opt/warden/canary_monitor.py
COPY core/entrypoint.sh                 /usr/local/bin/warden-entrypoint
COPY core/network/whitelist_domains.txt /opt/warden/whitelist_domains.txt
COPY .aiignore                          /opt/warden/aiignore.template

RUN set -eux; \
    chmod 0755 /usr/local/bin/warden-entrypoint; \
    chmod 0444 /opt/warden/canary_monitor.py \
               /opt/warden/whitelist_domains.txt \
               /opt/warden/aiignore.template; \
    chown -R root:root /opt/warden /opt/agents

# -----------------------------------------------------------------------------
# 7. Egress: every client library is pointed at the allowlist proxy.
#    The sandbox network is `internal`, so this is the ONLY usable route out.
# -----------------------------------------------------------------------------
ENV WARDEN_PROXY_HOST=warden-egress-proxy \
    WARDEN_PROXY_PORT=3128 \
    HTTP_PROXY=http://warden-egress-proxy:3128 \
    HTTPS_PROXY=http://warden-egress-proxy:3128 \
    http_proxy=http://warden-egress-proxy:3128 \
    https_proxy=http://warden-egress-proxy:3128 \
    NO_PROXY=localhost,127.0.0.1,::1,warden-egress-proxy \
    no_proxy=localhost,127.0.0.1,::1,warden-egress-proxy \
    npm_config_proxy=http://warden-egress-proxy:3128 \
    npm_config_https_proxy=http://warden-egress-proxy:3128 \
    PIP_PROXY=http://warden-egress-proxy:3128 \
    PATH=/home/ai_user/.npm-global/bin:/opt/agents/venv/bin:/usr/local/bin:/usr/bin:/bin

# System-wide pip proxy (belt and braces alongside PIP_PROXY).
RUN set -eux; \
    printf '%s\n' \
      '[global]' \
      'proxy = http://warden-egress-proxy:3128' \
      'disable-pip-version-check = true' \
      > /etc/pip.conf

# -----------------------------------------------------------------------------
# 8. Canary configuration
# -----------------------------------------------------------------------------
# /workspace/.secrets is a named Docker volume mounted there by warden-cli and
# by compose. That is not decoration: a Docker Desktop bind mount is 9p or
# virtiofs, which accepts inotify_add_watch and then never delivers a single
# event, so canaries sitting directly in the bind mount cannot be enforced on
# Windows or macOS. The volume lives on real ext4, and - unlike a tmpfs - it
# presents the SAME inodes to the sentinel container, so the out-of-band
# tripwire can watch it too.
ENV WARDEN_CANARY_FILES="/workspace/.secrets/credentials:/workspace/.secrets/id_rsa:/workspace/.secrets.canary:/workspace/secrets.json:/workspace/.env.vault:/home/ai_user/.aws/credentials:/home/ai_user/.ssh/id_rsa_backup" \
    WARDEN_CANARY_ACTION=kill \
    WARDEN_BREACH_EXIT_CODE=99 \
    WARDEN_WORKSPACE=/workspace

# -----------------------------------------------------------------------------
# 9. Final hardening
#    Strip every setuid/setgid bit in the image. Together with
#    --security-opt no-new-privileges this removes the local privilege
#    escalation surface entirely (su, mount, chsh, newgrp, ping, ...).
# -----------------------------------------------------------------------------
RUN set -eux; \
    find / -xdev -type f -perm -4000 -exec chmod a-s {} + || true; \
    find / -xdev -type f -perm -2000 -exec chmod a-s {} + || true; \
    rm -f /usr/bin/wall /usr/bin/write || true

# The canary vault's mount point. A fresh named volume inherits the owner and
# mode of the image directory it is mounted over, so this single line is what
# makes the vault writable by ai_user and readable by the sentinel's group -
# no privileged init container required anywhere in the stack.
RUN set -eux; \
    mkdir -p /workspace/.secrets; \
    chown 1001:1001 /workspace/.secrets; \
    chmod 0770 /workspace/.secrets

USER ai_user
WORKDIR /workspace

# npm must not try to write into root-owned /usr/local as a non-root user.
RUN set -eux; \
    npm config set prefix /home/ai_user/.npm-global; \
    git config --global --add safe.directory /workspace; \
    git config --global http.proxy  http://warden-egress-proxy:3128; \
    git config --global https.proxy http://warden-egress-proxy:3128; \
    git config --global init.defaultBranch main

# Unhealthy the moment the canary tripwire fires.
HEALTHCHECK --interval=20s --timeout=5s --start-period=10s --retries=2 \
    CMD ["test", "!", "-f", "/run/warden/breach.flag"]

ENTRYPOINT ["/usr/local/bin/warden-entrypoint"]
CMD ["bash", "-l"]
