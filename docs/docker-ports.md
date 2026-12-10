# Docker published port reaches the wrong target

`-p HOST:TARGET` forwards traffic to a container port. The process inside must listen on `TARGET`.

```sh
sh scripts/docker-ports.sh
```

The lab starts a disposable Python HTTP server on container port `8000` and first publishes a random loopback host port to container port `8080`. `curl` to the published host port fails. It then starts a fresh disposable container with the same server and reuses the exact same host port and forwards it to `8000`. The same request succeeds. Both containers are removed by the script.

For a real workload, compare these independent observations:

```sh
docker ps --format '{{.ID}} {{.Ports}}'
docker port CONTAINER_ID
docker logs CONTAINER_ID
curl -v http://127.0.0.1:HOST_PORT/
```

The `docker port` output establishes the published host port and target. The application startup log or its configuration establishes the listener. A request to a different host port indicates a client-side address error. A matching host port with a different target and listener indicates a publishing error. A matching mapping with an unresponsive process needs application diagnostics.

Fix only the target mapping. Verify with a fresh request to the published host port and check the expected response body or status.
