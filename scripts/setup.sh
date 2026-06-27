#!/bin/sh
set -eu

ENV_FILE=".env"

read_env_value() {
  key="$1"
  if [ ! -f "$ENV_FILE" ]; then
    return 0
  fi

  awk -F= -v target="$key" '$1 == target {sub(/^[^=]*=/, ""); print; exit}' "$ENV_FILE"
}

generate_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 48
    return
  fi

  python3 -c "import secrets; print(secrets.token_hex(48))"
}

prompt_value() {
  label="$1"
  default_value="${2:-}"

  if [ -n "$default_value" ]; then
    printf "%s [%s]: " "$label" "$default_value" >&2
  else
    printf "%s: " "$label" >&2
  fi

  IFS= read -r value
  if [ -z "$value" ]; then
    value="$default_value"
  fi
  printf "%s" "$value"
}

prompt_secret() {
  label="$1"

  printf "%s: " "$label" >&2
  stty -echo
  IFS= read -r value
  stty echo
  printf "\n" >&2

  printf "%s" "$value"
}

validate_env_scalar() {
  key="$1"
  value="$2"

  case "$value" in
    *[!A-Za-z0-9@._~+=:/-]* | "")
      echo "Invalid value for $key. Use only letters, digits, and @ . _ ~ + = : / -" >&2
      exit 1
      ;;
  esac
}

existing_jwt_secret="$(read_env_value JWT_SECRET || true)"
existing_admin_name="$(read_env_value ADMIN_NAME || true)"
existing_admin_email="$(read_env_value ADMIN_EMAIL || true)"
existing_admin_bootstrap_password="$(read_env_value ADMIN_BOOTSTRAP_PASSWORD || true)"

if [ -n "$existing_jwt_secret" ]; then
  jwt_secret="$existing_jwt_secret"
else
  jwt_secret="$(generate_secret)"
fi

if [ -n "$existing_admin_name" ]; then
  admin_name="$existing_admin_name"
else
  admin_name="$(prompt_value "Admin name" "Admin")"
fi

if [ -n "$existing_admin_email" ]; then
  admin_email="$existing_admin_email"
else
  admin_email="$(prompt_value "Admin email")"
fi

if [ -n "$existing_admin_bootstrap_password" ]; then
  admin_bootstrap_password="$existing_admin_bootstrap_password"
else
  admin_bootstrap_password="$(prompt_secret "Initial admin password")"
fi

validate_env_scalar "JWT_SECRET" "$jwt_secret"
validate_env_scalar "ADMIN_NAME" "$admin_name"
validate_env_scalar "ADMIN_EMAIL" "$admin_email"
validate_env_scalar "ADMIN_BOOTSTRAP_PASSWORD" "$admin_bootstrap_password"

cat > "$ENV_FILE" <<EOF
JWT_SECRET=$jwt_secret
ADMIN_NAME=$admin_name
ADMIN_EMAIL=$admin_email
ADMIN_BOOTSTRAP_PASSWORD=$admin_bootstrap_password
OLLAMA_CPU_LIMIT=$(read_env_value OLLAMA_CPU_LIMIT || printf "4.0")
OLLAMA_MEMORY_LIMIT=$(read_env_value OLLAMA_MEMORY_LIMIT || printf "6g")
OLLAMA_INIT_CPU_LIMIT=$(read_env_value OLLAMA_INIT_CPU_LIMIT || printf "2.0")
OLLAMA_INIT_MEMORY_LIMIT=$(read_env_value OLLAMA_INIT_MEMORY_LIMIT || printf "2g")
EOF

echo "Wrote $ENV_FILE"
echo "Next step: docker compose up --build"
echo "After the first successful startup, you can remove ADMIN_BOOTSTRAP_PASSWORD from $ENV_FILE."
