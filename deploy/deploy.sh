#!/usr/bin/env bash
# Deploys the newest commit of DEPLOY_BRANCH once CI has passed it. Run from a timer on the server.
# The server pulls; nothing outside connects to it and no secret is stored in GitHub.
set -euo pipefail

setting() { # setting NAME DEFAULT, read from .env without executing it
  local value
  value=$(sed -n "s/^$1=//p" .env | tail -n 1 | tr -d '\r')
  echo "${value:-$2}"
}

ci_passed() {
  curl -fsS "https://api.github.com/repos/$2/actions/workflows/ci.yml/runs?head_sha=$1&event=push" |
    python3 -c 'import json,sys; r=json.load(sys.stdin)["workflow_runs"]; sys.exit(not (r and r[0]["conclusion"] == "success"))'
}

start() {
  git checkout -q --detach "$1"
  docker compose up -d --build --wait
}

backup() {
  [ -n "$(docker compose ps -q db)" ] || return 0
  mkdir -p backups
  (umask 077 && docker compose exec -T db pg_dump -U fairvision fairvision | gzip > "backups/$(date +%Y%m%d-%H%M%S).sql.gz")
  ls -1t backups/*.sql.gz | tail -n +8 | xargs -r rm --
}

main() {
  cd "$(dirname "${BASH_SOURCE[0]}")/.."
  exec 9> .git/deploy.lock
  flock -n 9 || exit 0

  local branch repo target previous
  branch=$(setting DEPLOY_BRANCH main)
  repo=$(setting GITHUB_REPOSITORY Shaikh-Areeb41/Fair-Vision-)
  git fetch -q origin "$branch"
  target=$(git rev-parse FETCH_HEAD)
  previous=$(cat .git/deployed 2>/dev/null || true)
  [ "$target" != "$previous" ] || exit 0
  [ "$target" != "$(cat .git/failed 2>/dev/null || true)" ] || exit 0
  if ! ci_passed "$target" "$repo"; then
    echo "Waiting: CI has not passed for ${target:0:7}."
    exit 0
  fi

  previous=${previous:-$(git rev-parse HEAD)}
  backup
  echo "Deploying ${target:0:7}."
  if start "$target"; then
    echo "$target" > .git/deployed
    echo "Deployed ${target:0:7}."
  else
    echo "$target" > .git/failed
    echo "${target:0:7} did not start. Going back to ${previous:0:7}." >&2
    start "$previous"
    exit 1
  fi
}

# Read the whole file before running, because the checkout may replace it.
main "$@"; exit
