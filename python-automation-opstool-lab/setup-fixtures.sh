#!/usr/bin/env bash
set -euo pipefail

mkdir -p ~/opstool/{src/opstool/templates,tests,scripts,bin,data,logs,reports}

DOCKER=(docker)
if ! docker info >/dev/null 2>&1; then
  if command -v sg >/dev/null 2>&1 && id -nG "$USER" | grep -qw docker; then
    DOCKER=(sg docker -c)
  else
    DOCKER=(sudo docker)
  fi
fi

run_docker() {
  if [ "${DOCKER[0]}" = "sg" ]; then
    local cmd=""
    printf -v cmd '%q ' "$@"
    sg docker -c "$cmd"
  else
    "${DOCKER[@]}" "$@"
  fi
}

run_docker pull kennethreitz/httpbin
run_docker pull nginx:1.25-alpine
run_docker pull lscr.io/linuxserver/openssh-server

: > ~/opstool/image-pins.txt
for img in kennethreitz/httpbin nginx:1.25-alpine lscr.io/linuxserver/openssh-server; do
  pin=$(run_docker image inspect --format '{{if .RepoDigests}}{{index .RepoDigests 0}}{{else}}{{.Id}}{{end}}' "$img")
  printf '%s=%s\n' "$img" "$pin" | tee -a ~/opstool/image-pins.txt
done

HTTPBIN_IMG=$(awk -F= '$1=="kennethreitz/httpbin"{print $2}' ~/opstool/image-pins.txt)
NGINX_IMG=$(awk -F= '$1=="nginx:1.25-alpine"{print $2}' ~/opstool/image-pins.txt)
SSH_IMG=$(awk -F= '$1=="lscr.io/linuxserver/openssh-server"{print $2}' ~/opstool/image-pins.txt)

echo "HTTPBIN_IMG=$HTTPBIN_IMG"
echo "NGINX_IMG=$NGINX_IMG"
echo "SSH_IMG=$SSH_IMG"

run_docker rm -f httpbin >/dev/null 2>&1 || true
run_docker run -d --name httpbin --restart unless-stopped \
  -p 127.0.0.1:8080:80 "$HTTPBIN_IMG"

curl -fsS --retry 20 --retry-delay 2 --retry-all-errors \
  http://127.0.0.1:8080/get | jq '.url'
