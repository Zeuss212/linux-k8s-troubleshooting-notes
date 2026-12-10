#!/bin/sh
set -eu

docker image inspect python:3.12-alpine >/dev/null 2>&1 || docker pull python:3.12-alpine
wrong_id=''
right_id=''
trap 'test -z "$wrong_id" || docker rm -f "$wrong_id" >/dev/null 2>&1 || true; test -z "$right_id" || docker rm -f "$right_id" >/dev/null 2>&1 || true' EXIT HUP INT TERM

wrong_id=$(docker run --rm -d -p 127.0.0.1::8080 python:3.12-alpine python -m http.server 8000 --bind 0.0.0.0)
wrong_port=$(docker port "$wrong_id" 8080/tcp | sed -n '1s/.*://p')
listener_ready=0
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if docker exec "$wrong_id" python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8000/", timeout=2)' >/dev/null 2>&1; then
    listener_ready=1
    break
  fi
  sleep 1
done
test "$listener_ready" -eq 1
if curl --noproxy '*' -fsS --max-time 3 "http://127.0.0.1:$wrong_port/" >/dev/null 2>&1; then
  echo 'Unexpected success through wrong target port' >&2
  exit 1
fi
printf 'Before: host request fails because Docker targets 8080 while process listens on 8000\n'
docker rm -f "$wrong_id" >/dev/null
wrong_id=''

right_id=$(docker run --rm -d -p 127.0.0.1::8000 python:3.12-alpine python -m http.server 8000 --bind 0.0.0.0)
right_port=$(docker port "$right_id" 8000/tcp | sed -n '1s/.*://p')
ready=0
for _ in 1 2 3 4 5 6 7 8 9 10; do
  if curl --noproxy '*' -fsS --max-time 2 "http://127.0.0.1:$right_port/" >/dev/null 2>&1; then
    ready=1
    break
  fi
  sleep 1
done
test "$ready" -eq 1
printf 'After: host request succeeds through target port 8000\n'
