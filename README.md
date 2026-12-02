# Reliable HTTP Service

A local Python HTTP service with a liveness endpoint and a release version. It uses the Python standard library and runs in the container as UID 10001.

## Start and verify

With Docker running, start the service from the repository root.

```sh
docker compose up --build -d
```

Run `docker compose ps` until `api` reports `healthy`, then check both endpoints. In Windows PowerShell, use `curl.exe` if `curl` is an alias.

```sh
curl --fail http://127.0.0.1:8080/healthz
curl --fail http://127.0.0.1:8080/version
```

Both return HTTP 200. `/healthz` returns `{"status": "ok"}` and `/version` returns `{"version": "0.1.0"}`.

The health check runs Python inside the container and probes `/healthz` to determine the health status shown by Compose. The `on-failure` restart policy reacts to a nonzero container exit, independently of the health status.

## Verify crash recovery

Run `docker compose ps -q api` to get the container ID. Substitute it for `CONTAINER_ID` below and note the restart count and health status.

```sh
docker inspect --format '{{.RestartCount}} {{.State.Health.Status}}' CONTAINER_ID
```

Once the container has been up for at least 10 seconds, send `SIGKILL` to the Python service, which is the Compose init process's child. The init process exits with the child's failure status, which triggers the restart policy.

```sh
docker compose exec -d -T api python -c "import os, signal; from pathlib import Path; pid, = map(int, Path('/proc/1/task/1/children').read_text().split()); os.kill(pid, signal.SIGKILL)"
```

Repeat the `docker inspect` command with the same container ID until the restart count increases and the status is `healthy` again. Repeat both HTTP requests to confirm recovery.

## Run tests

```sh
python -B -m unittest -v
```

`test_unknown_route_returns_404` checks that `GET /does-not-exist` returns HTTP 404. To reproduce the regression check, change `HTTPStatus.NOT_FOUND` to `HTTPStatus.OK` in the unknown-route branch of `service.py` and run the single test.

```sh
python -B -m unittest -v test_service.ServiceTests.test_unknown_route_returns_404
```

The test should fail. Restore `HTTPStatus.NOT_FOUND` and run the full suite again.

## Clean up

```sh
docker compose down
```

## Local verification results

### Endpoint tests

On Python 3.15.2, the 404 test failed when the unknown route returned HTTP 200. Restoring HTTP 404 made all three tests pass.

### Clean checkout

The startup command ran from a disposable local Git clone using Docker Engine 29.9.3 and Compose 5.7.1. The service ran as UID 10001. Docker recorded exit code 137 after `SIGKILL`. The same container went from `0 healthy` to `1 healthy`, and both endpoints returned HTTP 200 with the expected JSON before and after the crash. `docker compose down` removed the container and network.
