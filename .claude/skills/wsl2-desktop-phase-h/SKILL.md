---
name: wsl2-desktop-phase-h
description: Diagnose the Phase H log-corruption fixture when AI Warden runs under WSL2 with Docker Desktop.
---

# WSL2 Docker Desktop Phase H

## When to use

Use when `scripts/verify-isolation.sh` reports that corrupting the proxy log did not break `docker logs` on WSL2.

## Preconditions

- Confirm `uname -r` identifies WSL2 and `docker info --format '{{.OperatingSystem}}'` is `Docker Desktop`.
- Run only in the project's authorized test environment; Phase H mutates the proxy log and the full suite operates the Warden stack.

## Steps

1. Confirm the proxy uses `json-file` and get its `LogPath` with `docker inspect`; do not read or print log contents.
2. Check whether the exact file is visible to a read-only helper mount:

   ```bash
   docker run --rm --user 0:0 --network none \
     --mount "type=bind,source=$log_path,target=/warden-proxy-log,readonly" \
     --entrypoint sh "$AGENT_IMAGE" -c 'test -f /warden-proxy-log'
   ```

3. If this fails specifically on WSL2 + Docker Desktop, report Phase H as `SKIP`; do not call the corruption helper. Linux CI must still run the full corruption and recovery assertion.
4. If the exact file is accessible, run the ordinary Phase H drill and preserve its existing failure assertion.
5. After the suite, verify the proxy is healthy and `warden-cli.sh status` reports the audit trail live.

## Verify

Run `bash scripts/verify-isolation.sh` after owner authorization. On the measured WSL2/Docker Desktop host, expect exit 0 with Phase H `SKIP`; this does not verify recovery there. Linux CI must exercise Phase H without a skip.

## Pitfalls

- The short `-v "$dir:/logdir"` form can create a missing source path. In the measured WSL2 run, the helper created an unrelated 521-byte file and returned success while `docker logs` still returned the probe.
- A skipped Phase H is not a passing recovery drill. Keep the skip restricted to WSL2 + Docker Desktop + inaccessible daemon log path.

## Provenance

Measured on 2026-12-11 with Docker Desktop 29.9.3, Ubuntu 24.04.5 under WSL2, kernel `6.18.58.1-microsoft-standard-WSL2`. Full suite passed with Phase H skipped; Linux CI for this unpublished patch remains unverified.
