#!/usr/bin/env bash
# Daily summary: count tries in the last 24h from catch-vm run logs, push via ntfy email relay.
set -uo pipefail
R=$GITHUB_REPOSITORY
state=$(gh workflow list -R "$R" --all --json name,state -q '.[]|select(.name=="catch-vm")|.state')
if [ "$state" != "active" ]; then msg="catch-vm is $state (VM caught or cron paused). Check the Oracle console / Actions tab."
else
  since=$(date -u -d '24 hours ago' +%FT%TZ)
  ids=$(gh run list -R "$R" -w catch-vm.yml -L 300 --json databaseId,createdAt -q ".[]|select(.createdAt>\"$since\")|.databaseId")
  runs=$(grep -c . <<<"$ids"); tries=0; cap=0; rl=0
  for id in $ids; do
    log=$(gh run view "$id" -R "$R" --log 2>/dev/null)
    tries=$((tries + $(grep -c '{"ocpus"' <<<"$log")))
    cap=$((cap + $(grep -c 'Out of host capacity' <<<"$log")))
    rl=$((rl + $(grep -c 'rate limited' <<<"$log")))
  done
  alive=OK; [ "$runs" -lt 60 ] && alive="BEHIND (GitHub skipped runs; expected ~144)"
  msg="Last 24h: $runs runs, $tries tries, $cap capacity errors, $((tries-cap)) other errors, $rl rate-limit stops. Cron: $alive. No VM yet."
fi
echo "$msg"
curl -fsS -H "Title: OCI VM catcher daily" -H "Email: $NOTIFY_EMAIL" -d "$msg" "https://ntfy.sh/$NTFY_TOPIC" >/dev/null && echo sent
