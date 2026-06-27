#!/bin/sh
set -eu

INSTALLER_BASE_URL="${INSTALLER_BASE_URL:-https://install.example.com/cmbrain}"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT INT TERM

prompt_value() {
  label="$1"
  printf "%s: " "$label" >&2
  IFS= read -r value
  if [ -z "$value" ]; then
    echo "$label is required" >&2
    exit 1
  fi
  printf "%s" "$value"
}

email="$(prompt_value "Email")"
license_key="$(prompt_value "License key")"

curl -fsSL "$INSTALLER_BASE_URL/install.sh" -o "$TMP_DIR/install.sh"
chmod +x "$TMP_DIR/install.sh"

exec "$TMP_DIR/install.sh" \
  --email "$email" \
  --license-key "$license_key" \
  --api-base-url "$INSTALLER_BASE_URL"
