# Install API Contract

Endpoint:

```txt
POST /v1/licenses/install/validate
```

Request body:

```json
{
  "email": "customer@example.com",
  "license_key": "LIC-XXXX-XXXX",
  "installer_version": "1.0.0",
  "machine": {
    "os": "ubuntu",
    "os_version": "24.04",
    "arch": "x86_64",
    "cpu_cores": 8,
    "ram_mb": 16384,
    "disk_free_mb": 120000,
    "gpu": {
      "vendor": "nvidia",
      "available": true,
      "count": 1,
      "driver_ok": true,
      "container_runtime_ok": true
    }
  }
}
```

Success response:

```json
{
  "valid": true,
  "customer_id": "cust_123",
  "edition": "knowledge",
  "version": "1.2.0",
  "profile": "nvidia-gpu",
  "download_url": "https://releases.example.com/cmbrain/1.2.0/cmbrain-release.tar.gz",
  "download_sha256": "abc123...",
  "license_file": {
    "payload": {
      "customer_id": "cust_123",
      "email": "customer@example.com",
      "edition": "knowledge",
      "issued_at": "2026-06-27T12:00:00Z",
      "expires_at": null,
      "version_range": ">=1.2.0 <2.0.0"
    },
    "signature": "base64..."
  }
}
```

Failure response:

```json
{
  "valid": false,
  "error": "license_not_found"
}
```

Expected installer behavior:

- If `valid` is `false`, abort immediately.
- Verify `download_sha256` before unpacking the release bundle.
- Persist `license_file` locally as `config/license.json`.
- Treat `profile` as a recommendation; the installer may downgrade to CPU if the host cannot satisfy GPU requirements.
