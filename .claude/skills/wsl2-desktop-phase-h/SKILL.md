---
name: wsl2-desktop-phase-h
description: Diagnose the Phase H log-corruption fixture when AI Warden runs under WSL2 with Docker Desktop.
---

# WSL2 Docker Desktop Phase H

## When to use

Use when running the Phase H corruption and recovery drill from Ubuntu on WSL2 with Docker Desktop.

## Preconditions

- Confirm `uname -r` identifies WSL2 and `docker info --format '{{.OperatingSystem}}'` is `Docker Desktop`.
- Run only in the project's authorized test environment; Phase H mutates the proxy log and the full suite operates the Warden stack.

## Steps

1. Confirm the proxy uses `json-file`, `docker info` reports `/var/lib/docker`, and get the proxy ID and `LogPath` with `docker inspect`. Do not read or print log contents.
2. Validate that the path is `/var/lib/docker/containers/<64-char-id>/<same-id>-json.log` and that the ID equals the current proxy container ID.
3. Build the corresponding path under `/mnt/docker-desktop-disk/data/docker` and verify the file with a read-only `docker.exe run --mount` probe. `docker.exe` must be available through WSL interop. A successful probe must show the exact file, not just its parent directory.

   ```bash
   wsl.exe -d docker-desktop -u root --exec sh -c \
     'test -f "$1" && test -w "$1"' sh \
     "/mnt/docker-desktop-disk/data/docker/containers/$proxy_id/$proxy_id-json.log"
   ```

4. Corrupt only that exact file through a bounded `docker.exe run` with a read-write mount, then run H1 refusal and H2 recreation. The suite runs Phase H before Docker-heavy phases on WSL2 so native Windows process interop is still available.
5. If the read-only probe reports that Docker cannot mount the exact file, Phase H reports `SKIP`; other probe errors fail the phase. Linux CI still runs the full assertion.
6. After the suite, verify the proxy is healthy and `warden-cli.sh status` reports the audit trail live.

## Verify

Run `bash scripts/verify-isolation.sh` after owner authorization. On the measured WSL2/Docker Desktop host, expect Phase H H1 and H2 to pass against the daemon's actual log and exit 0. Linux CI must continue exercising Phase H without a skip.

## Pitfalls

- Docker reports `/var/lib/docker` from the Ubuntu client, but the matching daemon data is under `/mnt/docker-desktop-disk/data/docker`; `docker.exe` can mount this exact path.
- Run H before phases A–G. Windows process interop may fail later in the same long-running WSL shell.
- A skipped Phase H is not a passing recovery drill. The exact ID and filename checks must pass before any write.

## Provenance

Measured on 2026-12-18 with Docker Desktop, Ubuntu under WSL2, kernel `6.18.58.1-microsoft-standard-WSL2`. Full A-M suite passed with real Phase H H1/H2 recovery checks; Linux CI must rerun after this follow-up is published.
