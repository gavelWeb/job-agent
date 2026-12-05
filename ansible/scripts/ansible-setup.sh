#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ANSIBLE_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"

if ! command -v ansible-playbook >/dev/null 2>&1; then
    echo "[ERROR] Ansible is not installed."
    echo "Install it with: sudo apt update && sudo apt install ansible"
    exit 1
fi

cd "$ANSIBLE_DIR"
exec ansible-playbook playbooks/site.yml --ask-become-pass "$@"
