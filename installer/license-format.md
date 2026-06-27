# Local License Format

File path:

```txt
config/license.json
```

Suggested public key path in the release bundle:

```txt
config/license_public_key.txt
```

Purpose:

- allow install-time validation against your server
- allow runtime enforcement locally without calling your server
- bind the deployed edition and version range to a signed payload

Recommended signing algorithm:

- `Ed25519`

Key model:

- private signing key stays only on your licensing server
- public verification key ships with the product

Suggested file shape:

```json
{
  "payload": {
    "schema_version": 1,
    "customer_id": "cust_123",
    "license_id": "lic_123",
    "email": "customer@example.com",
    "edition": "knowledge",
    "issued_at": "2026-06-27T12:00:00Z",
    "expires_at": null,
    "version_range": ">=1.2.0 <2.0.0",
    "features": {
      "documents": true,
      "knowledge_chat": true,
      "operations": false,
      "database_connectors": false,
      "reports": false,
      "workflows": false
    },
    "limits": {
      "max_users": 250,
      "max_documents": null
    }
  },
  "signature": "base64-ed25519-signature"
}
```

Payload rules:

- `schema_version`
  Allows future license format changes.
- `customer_id`
  Your internal customer identifier.
- `license_id`
  Your internal license identifier.
- `email`
  Purchase or primary admin email used during install.
- `edition`
  `knowledge` or `operations`.
- `issued_at`
  UTC timestamp of issue.
- `expires_at`
  UTC timestamp if the license expires, otherwise `null`.
- `version_range`
  Semver-style constraint the installed app must satisfy.
- `features`
  Explicit feature flags for local enforcement.
- `limits`
  Optional installation limits if needed later.

Runtime verification steps:

1. Load `config/license.json`
2. Canonically serialize `payload`
3. Verify `signature` using embedded Ed25519 public key
4. Reject startup if verification fails
5. Reject startup if `expires_at` is in the past
6. Reject startup if app version is outside `version_range`
7. Enable or disable product modules from `features`

Canonicalization requirement:

- use stable JSON key ordering
- use UTF-8 encoding
- avoid whitespace-sensitive signing ambiguity

Suggested signing input:

```txt
json.dumps(payload, separators=(",", ":"), sort_keys=True)
```

Recommended runtime behavior:

- fail closed if the license file is missing or invalid
- log the reason clearly
- do not call your licensing API during normal runtime

Recommended installer behavior:

- write the server-provided license file unchanged
- do not try to re-sign or mutate the payload locally
