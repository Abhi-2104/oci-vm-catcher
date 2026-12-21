#!/usr/bin/env bash
# Try to create the free Arm VM a few times. Exit 10 = VM exists/created (stop the cron), 0 = no luck yet.
# Config comes from env (GitHub secrets). Never prints OCIDs or the raw API response.
set -uo pipefail
export SUPPRESS_LABEL_WARNING=True
ROUNDS=${ROUNDS:-3}; PAUSE=${PAUSE:-90}
SHAPES=${SHAPES:-'{"ocpus":1,"memoryInGBs":6} {"ocpus":2,"memoryInGBs":12}'}

mkdir -p ~/.oci && chmod 700 ~/.oci
printf '%s\n' "$OCI_API_KEY" > ~/.oci/key.pem && chmod 600 ~/.oci/key.pem
printf '%s\n' "$SSH_PUBKEY" > ~/.oci/ssh.pub
cat > ~/.oci/config <<CFG
[DEFAULT]
user=$OCI_USER
fingerprint=$OCI_FINGERPRINT
tenancy=$OCI_TENANCY
region=$OCI_REGION
key_file=$HOME/.oci/key.pem
CFG

# already have one? (any non-terminated instance named halfspace)
have=$(oci compute instance list -c "$OCI_TENANCY" --display-name halfspace --all 2>/dev/null \
  | python3 -c 'import sys,json
d=json.load(sys.stdin).get("data",[]) if sys.stdin.readable() else []
print(sum(1 for i in d if i["lifecycle-state"] not in ("TERMINATED","TERMINATING")))' 2>/dev/null || echo 0)
if [ "${have:-0}" -gt 0 ]; then echo "instance already exists"; exit 10; fi

sleep 20   # let the list call above clear Oracle's per-tenancy rate limit
for ((r=1; r<=ROUNDS; r++)); do
  for cfg in $SHAPES; do
    out=$(oci compute instance launch -c "$OCI_TENANCY" --availability-domain "$OCI_AD" \
      --shape VM.Standard.A1.Flex --shape-config "$cfg" --display-name halfspace \
      --subnet-id "$OCI_SUBNET" --assign-public-ip true --image-id "$OCI_IMAGE" \
      --boot-volume-size-in-gbs 100 --ssh-authorized-keys-file ~/.oci/ssh.pub --no-retry 2>&1)
    if grep -q '"lifecycle-state"' <<<"$out"; then echo "SUCCESS $cfg"; exit 10; fi
    echo "$(date -u +%T) $cfg: $(grep -E '"code"|"message"' <<<"$out" | tr -s ' ' | tr '\n' ' ' | cut -c1-120)"
    grep -qiE 'TooManyRequests|"status": 429' <<<"$out" && { echo "rate limited, stopping this run"; exit 0; }
    sleep "$PAUSE"   # Oracle throttles per tenancy: space every attempt, as the laptop loop did (120s)
  done
done
exit 0
