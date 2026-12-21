#!/usr/bin/env bash
# One-time: create the repo and upload secrets from your local ~/.oci files. Prints no secret values.
set -euo pipefail
gh auth status >/dev/null
REPO=${1:-oci-vm-catcher}
gh repo view "$REPO" >/dev/null 2>&1 || gh repo create "$REPO" --public --source . --push
cfg=~/.oci/config; getc(){ sed -n "s/^$1=//p" "$cfg" | head -1; }
rl=~/.oci/launch_retry.sh; getv(){ sed -n "s/^$1=//p" "$rl" | head -1 | tr -d '"'; }
set_s(){ gh secret set "$1" --repo "$(gh repo view --json nameWithOwner -q .nameWithOwner)" --body "$2" >/dev/null; echo "set $1"; }
set_s OCI_USER "$(getc user)"; set_s OCI_FINGERPRINT "$(getc fingerprint)"
set_s OCI_TENANCY "$(getc tenancy)"; set_s OCI_REGION "$(getc region)"
set_s OCI_API_KEY "$(cat "$(getc key_file | sed "s|^~|$HOME|")")"
set_s OCI_AD "$(getv AD)"; set_s OCI_SUBNET "$(getv SUBNET)"; set_s OCI_IMAGE "$(getv IMAGE)"
set_s SSH_PUBKEY "$(cat ~/.ssh/halfspace_oracle.pub)"
