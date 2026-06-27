#!/bin/sh
set -eu

INSTALLER_VERSION="1.0.0"
INSTALL_ROOT="${INSTALL_ROOT:-/opt/cmbrain}"
API_BASE_URL="${API_BASE_URL:-https://install.example.com/cmbrain}"
EMAIL=""
LICENSE_KEY=""

usage() {
  cat <<'EOF'
Usage: install.sh --email EMAIL --license-key KEY [--api-base-url URL] [--install-root PATH]
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --email)
      EMAIL="$2"
      shift 2
      ;;
    --license-key)
      LICENSE_KEY="$2"
      shift 2
      ;;
    --api-base-url)
      API_BASE_URL="$2"
      shift 2
      ;;
    --install-root)
      INSTALL_ROOT="$2"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [ -z "$EMAIL" ] || [ -z "$LICENSE_KEY" ]; then
  usage >&2
  exit 1
fi

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT INT TERM

require_command() {
  command -v "$1" >/dev/null 2>&1 || {
    echo "Missing required command: $1" >&2
    exit 1
  }
}

run_as_root() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    require_command sudo
    sudo "$@"
  fi
}

detect_os() {
  if [ ! -f /etc/os-release ]; then
    echo "Unsupported system: missing /etc/os-release" >&2
    exit 1
  fi

  OS_ID="$(awk -F= '$1 == "ID" {gsub(/"/, "", $2); print $2}' /etc/os-release)"
  OS_VERSION="$(awk -F= '$1 == "VERSION_ID" {gsub(/"/, "", $2); print $2}' /etc/os-release)"
  ARCH="$(uname -m)"
}

cpu_cores() {
  nproc
}

ram_mb() {
  awk '/MemTotal/ {printf "%d", $2 / 1024}' /proc/meminfo
}

disk_free_mb() {
  target="$INSTALL_ROOT"
  while [ ! -e "$target" ]; do
    parent="$(dirname "$target")"
    if [ "$parent" = "$target" ]; then
      target="/"
      break
    fi
    target="$parent"
  done
  df -Pm "$target" | awk 'NR == 2 {print $4}'
}

gpu_vendor() {
  if command -v nvidia-smi >/dev/null 2>&1; then
    printf "nvidia"
    return
  fi
  printf "none"
}

gpu_count() {
  if command -v nvidia-smi >/dev/null 2>&1; then
    nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null | awk 'END {print NR + 0}'
    return
  fi
  printf "0"
}

gpu_available() {
  if [ "$(gpu_vendor)" = "nvidia" ] && [ "$(gpu_count)" -gt 0 ]; then
    printf "true"
    return
  fi
  printf "false"
}

docker_runtime_ok() {
  if ! command -v docker >/dev/null 2>&1; then
    printf "false"
    return
  fi
  if docker info >/dev/null 2>&1; then
    printf "true"
    return
  fi
  printf "false"
}

nvidia_runtime_ok() {
  if [ "$(gpu_available)" != "true" ]; then
    printf "false"
    return
  fi
  if docker info 2>/dev/null | grep -qi nvidia; then
    printf "true"
    return
  fi
  printf "false"
}

collect_machine_facts() {
  detect_os
  MACHINE_CPU_CORES="$(cpu_cores)"
  MACHINE_RAM_MB="$(ram_mb)"
  MACHINE_DISK_FREE_MB="$(disk_free_mb)"
  MACHINE_GPU_VENDOR="$(gpu_vendor)"
  MACHINE_GPU_COUNT="$(gpu_count)"
  MACHINE_GPU_AVAILABLE="$(gpu_available)"
  MACHINE_DOCKER_RUNTIME_OK="$(docker_runtime_ok)"
  MACHINE_NVIDIA_RUNTIME_OK="$(nvidia_runtime_ok)"
}

assert_machine_requirements() {
  if [ "$MACHINE_RAM_MB" -lt 8192 ]; then
    echo "This VPS has less than 8 GB RAM. Installation aborted." >&2
    exit 1
  fi

  if [ "$MACHINE_DISK_FREE_MB" -lt 30720 ]; then
    echo "This VPS has less than 30 GB free disk. Installation aborted." >&2
    exit 1
  fi

  case "$OS_ID" in
    ubuntu|debian)
      ;;
    *)
      echo "Unsupported Linux distribution: $OS_ID" >&2
      exit 1
      ;;
  esac

  case "$ARCH" in
    x86_64|amd64|aarch64|arm64)
      ;;
    *)
      echo "Unsupported CPU architecture: $ARCH" >&2
      exit 1
      ;;
  esac
}

json_value() {
  file_path="$1"
  python3 - "$file_path" "$2" <<'PY'
import json
import sys

path = sys.argv[2].split(".")
with open(sys.argv[1], "r", encoding="utf-8") as handle:
    value = json.load(handle)

for item in path:
    if isinstance(value, dict):
        value = value.get(item)
    else:
        value = None
        break

if value is None:
    sys.exit(1)

if isinstance(value, bool):
    print("true" if value else "false")
elif isinstance(value, (dict, list)):
    print(json.dumps(value))
else:
    print(value)
PY
}

build_validation_payload() {
  export INSTALLER_INPUT_EMAIL="$EMAIL"
  export INSTALLER_INPUT_LICENSE_KEY="$LICENSE_KEY"
  export INSTALLER_INPUT_VERSION="$INSTALLER_VERSION"
  export INSTALLER_MACHINE_OS="$OS_ID"
  export INSTALLER_MACHINE_OS_VERSION="$OS_VERSION"
  export INSTALLER_MACHINE_ARCH="$ARCH"
  export INSTALLER_MACHINE_CPU_CORES="$MACHINE_CPU_CORES"
  export INSTALLER_MACHINE_RAM_MB="$MACHINE_RAM_MB"
  export INSTALLER_MACHINE_DISK_FREE_MB="$MACHINE_DISK_FREE_MB"
  export INSTALLER_MACHINE_GPU_VENDOR="$MACHINE_GPU_VENDOR"
  export INSTALLER_MACHINE_GPU_AVAILABLE="$MACHINE_GPU_AVAILABLE"
  export INSTALLER_MACHINE_GPU_COUNT="$MACHINE_GPU_COUNT"
  export INSTALLER_MACHINE_GPU_RUNTIME_OK="$MACHINE_NVIDIA_RUNTIME_OK"

  python3 <<'PY' > "$TMP_DIR/validate.json"
import json
import os

payload = {
    "email": os.environ["INSTALLER_INPUT_EMAIL"],
    "license_key": os.environ["INSTALLER_INPUT_LICENSE_KEY"],
    "installer_version": os.environ["INSTALLER_INPUT_VERSION"],
    "machine": {
        "os": os.environ["INSTALLER_MACHINE_OS"],
        "os_version": os.environ["INSTALLER_MACHINE_OS_VERSION"],
        "arch": os.environ["INSTALLER_MACHINE_ARCH"],
        "cpu_cores": int(os.environ["INSTALLER_MACHINE_CPU_CORES"]),
        "ram_mb": int(os.environ["INSTALLER_MACHINE_RAM_MB"]),
        "disk_free_mb": int(os.environ["INSTALLER_MACHINE_DISK_FREE_MB"]),
        "gpu": {
            "vendor": os.environ["INSTALLER_MACHINE_GPU_VENDOR"],
            "available": os.environ["INSTALLER_MACHINE_GPU_AVAILABLE"] == "true",
            "count": int(os.environ["INSTALLER_MACHINE_GPU_COUNT"]),
            "driver_ok": os.environ["INSTALLER_MACHINE_GPU_AVAILABLE"] == "true",
            "container_runtime_ok": os.environ["INSTALLER_MACHINE_GPU_RUNTIME_OK"] == "true",
        },
    },
}

print(json.dumps(payload))
PY
}

validate_license() {
  build_validation_payload
  curl -fsSL \
    -H "Content-Type: application/json" \
    -X POST \
    --data @"$TMP_DIR/validate.json" \
    "$API_BASE_URL/v1/licenses/install/validate" > "$TMP_DIR/validate-response.json"

  if [ "$(json_value "$TMP_DIR/validate-response.json" valid)" != "true" ]; then
    error_message="$(json_value "$TMP_DIR/validate-response.json" error 2>/dev/null || printf "license validation failed")"
    echo "License validation failed: $error_message" >&2
    exit 1
  fi
}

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

prompt_secret() {
  label="$1"
  printf "%s: " "$label" >&2
  stty -echo
  IFS= read -r value
  stty echo
  printf "\n" >&2
  if [ -z "$value" ]; then
    echo "$label is required" >&2
    exit 1
  fi
  printf "%s" "$value"
}

generate_secret() {
  if command -v openssl >/dev/null 2>&1; then
    openssl rand -hex 48
    return
  fi
  python3 -c "import secrets; print(secrets.token_hex(48))"
}

install_docker() {
  if command -v docker >/dev/null 2>&1; then
    return
  fi

  case "$OS_ID" in
    ubuntu|debian)
      run_as_root apt-get update
      run_as_root apt-get install -y ca-certificates curl gnupg
      run_as_root install -m 0755 -d /etc/apt/keyrings
      curl -fsSL https://download.docker.com/linux/"$OS_ID"/gpg | run_as_root gpg --dearmor -o /etc/apt/keyrings/docker.gpg
      run_as_root chmod a+r /etc/apt/keyrings/docker.gpg
      echo \
        "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/$OS_ID \
        $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | run_as_root tee /etc/apt/sources.list.d/docker.list >/dev/null
      run_as_root apt-get update
      run_as_root apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
      run_as_root systemctl enable --now docker
      ;;
    *)
      echo "Automatic Docker installation is not implemented for $OS_ID" >&2
      exit 1
      ;;
  esac
}

verify_bundle() {
  archive_path="$1"
  expected_sha="$2"
  actual_sha="$(sha256sum "$archive_path" | awk '{print $1}')"
  if [ "$actual_sha" != "$expected_sha" ]; then
    echo "Release bundle checksum mismatch" >&2
    exit 1
  fi
}

choose_profile() {
  requested_profile="$(json_value "$TMP_DIR/validate-response.json" profile 2>/dev/null || printf "")"
  case "$requested_profile" in
    nvidia-gpu)
      if [ "$MACHINE_GPU_AVAILABLE" = "true" ] && [ "$MACHINE_NVIDIA_RUNTIME_OK" = "true" ]; then
        printf "nvidia-gpu"
        return
      fi
      ;;
  esac

  if [ "$MACHINE_GPU_AVAILABLE" = "true" ] && [ "$MACHINE_NVIDIA_RUNTIME_OK" = "true" ]; then
    printf "nvidia-gpu"
    return
  fi

  printf "cpu"
}

download_release_bundle() {
  bundle_url="$(json_value "$TMP_DIR/validate-response.json" download_url)"
  bundle_sha="$(json_value "$TMP_DIR/validate-response.json" download_sha256)"
  curl -fsSL "$bundle_url" -o "$TMP_DIR/cmbrain-release.tar.gz"
  verify_bundle "$TMP_DIR/cmbrain-release.tar.gz" "$bundle_sha"
}

prepare_install_dir() {
  run_as_root mkdir -p "$INSTALL_ROOT"
  run_as_root rm -rf "$INSTALL_ROOT/current"
  run_as_root mkdir -p "$INSTALL_ROOT/current"
  run_as_root tar -xzf "$TMP_DIR/cmbrain-release.tar.gz" -C "$INSTALL_ROOT/current" --strip-components=1
  run_as_root mkdir -p "$INSTALL_ROOT/current/config"
  run_as_root chown -R "$(id -u):$(id -g)" "$INSTALL_ROOT"
}

write_license_file() {
  python3 - "$TMP_DIR/validate-response.json" "$INSTALL_ROOT/current/config/license.json" <<'PY'
import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as handle:
    response = json.load(handle)

license_file = response["license_file"]

with open(sys.argv[2], "w", encoding="utf-8") as handle:
    json.dump(license_file, handle, indent=2)
    handle.write("\n")
PY
}

write_env_file() {
  admin_email="$(prompt_value "Admin email")"
  admin_password="$(prompt_secret "Initial admin password")"
  jwt_secret="$(generate_secret)"
  app_version="$(json_value "$TMP_DIR/validate-response.json" version)"

  cat > "$INSTALL_ROOT/current/.env" <<EOF
LICENSE_ENFORCEMENT=required
LICENSE_FILE_PATH=config/license.json
LICENSE_PUBLIC_KEY_PATH=config/license_public_key.txt
APP_VERSION=$app_version
JWT_SECRET=$jwt_secret
ADMIN_NAME=Admin
ADMIN_EMAIL=$admin_email
ADMIN_BOOTSTRAP_PASSWORD=$admin_password
OLLAMA_CPU_LIMIT=$(cpu_limit_for_profile "$SELECTED_PROFILE")
OLLAMA_MEMORY_LIMIT=$(memory_limit_for_profile "$SELECTED_PROFILE")
OLLAMA_INIT_CPU_LIMIT=2.0
OLLAMA_INIT_MEMORY_LIMIT=2g
EOF
}

cpu_limit_for_profile() {
  profile="$1"
  case "$profile" in
    nvidia-gpu)
      printf "6.0"
      ;;
    *)
      if [ "$MACHINE_RAM_MB" -ge 32768 ]; then
        printf "6.0"
      elif [ "$MACHINE_RAM_MB" -ge 16384 ]; then
        printf "4.0"
      else
        printf "2.0"
      fi
      ;;
  esac
}

memory_limit_for_profile() {
  profile="$1"
  case "$profile" in
    nvidia-gpu)
      printf "8g"
      ;;
    *)
      if [ "$MACHINE_RAM_MB" -ge 32768 ]; then
        printf "8g"
      elif [ "$MACHINE_RAM_MB" -ge 16384 ]; then
        printf "6g"
      else
        printf "4g"
      fi
      ;;
  esac
}

write_manifest() {
  version="$(json_value "$TMP_DIR/validate-response.json" version)"
  customer_id="$(json_value "$TMP_DIR/validate-response.json" customer_id)"
  edition="$(json_value "$TMP_DIR/validate-response.json" edition)"

  export INSTALL_MANIFEST_VERSION="$version"
  export INSTALL_MANIFEST_EDITION="$edition"
  export INSTALL_MANIFEST_PROFILE="$SELECTED_PROFILE"
  export INSTALL_MANIFEST_CUSTOMER_ID="$customer_id"
  export INSTALL_MANIFEST_OS="$OS_ID"
  export INSTALL_MANIFEST_OS_VERSION="$OS_VERSION"
  export INSTALL_MANIFEST_ARCH="$ARCH"
  export INSTALL_MANIFEST_CPU_CORES="$MACHINE_CPU_CORES"
  export INSTALL_MANIFEST_RAM_MB="$MACHINE_RAM_MB"
  export INSTALL_MANIFEST_DISK_FREE_MB="$MACHINE_DISK_FREE_MB"
  export INSTALL_MANIFEST_GPU_AVAILABLE="$MACHINE_GPU_AVAILABLE"
  export INSTALL_MANIFEST_GPU_VENDOR="$MACHINE_GPU_VENDOR"
  export INSTALL_MANIFEST_GPU_COUNT="$MACHINE_GPU_COUNT"

  python3 <<'PY' > "$INSTALL_ROOT/current/.cmbrain-install.json"
import json
import os
from datetime import datetime, timezone

manifest = {
    "installed_version": os.environ["INSTALL_MANIFEST_VERSION"],
    "edition": os.environ["INSTALL_MANIFEST_EDITION"],
    "profile": os.environ["INSTALL_MANIFEST_PROFILE"],
    "installed_at": datetime.now(timezone.utc).isoformat(),
    "customer_id": os.environ["INSTALL_MANIFEST_CUSTOMER_ID"],
    "machine": {
        "os": os.environ["INSTALL_MANIFEST_OS"],
        "os_version": os.environ["INSTALL_MANIFEST_OS_VERSION"],
        "arch": os.environ["INSTALL_MANIFEST_ARCH"],
        "cpu_cores": int(os.environ["INSTALL_MANIFEST_CPU_CORES"]),
        "ram_mb": int(os.environ["INSTALL_MANIFEST_RAM_MB"]),
        "disk_free_mb": int(os.environ["INSTALL_MANIFEST_DISK_FREE_MB"]),
        "gpu_available": os.environ["INSTALL_MANIFEST_GPU_AVAILABLE"] == "true",
        "gpu_vendor": os.environ["INSTALL_MANIFEST_GPU_VENDOR"],
        "gpu_count": int(os.environ["INSTALL_MANIFEST_GPU_COUNT"]),
    },
}

print(json.dumps(manifest, indent=2))
PY
}

compose_up() {
  cd "$INSTALL_ROOT/current"

  profile_file="docker-compose.cpu.yml"
  if [ "$SELECTED_PROFILE" = "nvidia-gpu" ]; then
    profile_file="docker-compose.gpu-nvidia.yml"
  fi

  run_as_root docker compose \
    -f docker-compose.yml \
    -f "$profile_file" \
    up -d --build
}

wait_for_port() {
  host="$1"
  port="$2"
  attempts=60

  while [ "$attempts" -gt 0 ]; do
    if python3 - "$host" "$port" <<'PY'
import socket
import sys

with socket.socket() as sock:
    sock.settimeout(2)
    try:
        sock.connect((sys.argv[1], int(sys.argv[2])))
        sys.exit(0)
    except OSError:
        sys.exit(1)
PY
    then
      return
    fi
    attempts=$((attempts - 1))
    sleep 2
  done

  echo "Timed out waiting for CMBrain API on port $port" >&2
  exit 1
}

cleanup_bootstrap_password() {
  env_file="$INSTALL_ROOT/current/.env"
  python3 - "$env_file" <<'PY'
import sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as handle:
    lines = handle.readlines()

with open(path, "w", encoding="utf-8") as handle:
    for line in lines:
        if not line.startswith("ADMIN_BOOTSTRAP_PASSWORD="):
            handle.write(line)
PY
}

print_summary() {
  cat <<EOF
CMBrain installation complete.

Install root: $INSTALL_ROOT/current
Edition: $(json_value "$TMP_DIR/validate-response.json" edition)
Version: $(json_value "$TMP_DIR/validate-response.json" version)
Profile: $SELECTED_PROFILE
URL: http://$(hostname -I 2>/dev/null | awk '{print $1}' || printf "localhost"):8000

The bootstrap admin password has been removed from .env for future restarts.
EOF
}

require_command curl
require_command tar
require_command python3
require_command sha256sum

collect_machine_facts
assert_machine_requirements
validate_license
install_docker
download_release_bundle
prepare_install_dir
write_license_file
SELECTED_PROFILE="$(choose_profile)"
write_env_file
write_manifest
compose_up
wait_for_port 127.0.0.1 8000
cleanup_bootstrap_password
print_summary
