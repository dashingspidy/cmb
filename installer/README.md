# CMBrain Installer

This folder contains a separate installer scaffold for customer VPS deployments.

Intended flow:

1. Customer runs a one-line bootstrap command from your server.
2. Bootstrap prompts for email and license key.
3. Bootstrap downloads the real installer and passes the collected inputs to it.
4. Installer:
   - profiles the machine
   - validates the license against your API
   - downloads a pinned release bundle
   - writes `.env`, `license.json`, and an install manifest
   - chooses CPU or GPU compose overlays
   - starts the deployment

Files:

- `bootstrap.sh`
  Minimal remote entrypoint to host on your install server.
- `install.sh`
  Main installer runner that should be bundled into each release.
- `api-contract.md`
  Expected request/response contract for install-time license validation.
- `license-format.md`
  Concrete local signed license file format and runtime verification rules.
- `release/docker-compose.cpu.yml`
  Example CPU overlay expected in release bundles.
- `release/docker-compose.gpu-nvidia.yml`
  Example NVIDIA GPU overlay expected in release bundles.

Expected release bundle layout:

```txt
cmbrain-release/
├── docker-compose.yml
├── docker-compose.cpu.yml
├── docker-compose.gpu-nvidia.yml
├── .env.example
├── VERSION
├── scripts/
│   ├── start_api.sh
│   ├── start_worker.sh
│   └── wait_for_services.py
└── ...
```

Typical hosted bootstrap command:

```sh
curl -fsSL https://install.example.com/cmbrain/bootstrap.sh | sh
```

Suggested install root:

```txt
/opt/cmbrain
```

Created files on the target VPS:

```txt
/opt/cmbrain/current
/opt/cmbrain/current/.env
/opt/cmbrain/current/config/license.json
/opt/cmbrain/current/.cmbrain-install.json
```

Notes:

- This installer intentionally assumes install-time license validation only.
- Runtime license enforcement should use the signed local `license.json`.
- The bootstrap script should remain small and stable.
- The main installer should be versioned with each release bundle.
- The overlay examples in `release/` are reference templates for packaging, not automatically used by the current app repo.
