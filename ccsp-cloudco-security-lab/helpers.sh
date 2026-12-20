# shellcheck shell=bash
source "$HOME/seclab/.env"
export LAB="$HOME/seclab"
export BAO_URL="http://127.0.0.1:8200"
bao() {
  docker exec -i -e BAO_ADDR=http://127.0.0.1:8200 -e BAO_TOKEN="${BAO_ROOT_TOKEN:-root}" openbao bao "$@"
}
export -f bao
