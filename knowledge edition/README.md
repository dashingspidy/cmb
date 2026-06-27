# CMBrain Knowledge Edition

CMBrain Knowledge Edition is a self-hosted private document AI system for companies.

It lets employees upload internal documents and ask questions against company knowledge without sending private data to external AI APIs.

## Included

- User login and JWT authentication
- Document upload
- PDF, DOCX, TXT, CSV, XLSX extraction
- Local embeddings with Ollama
- Vector search with Qdrant
- Document chat with source citations
- Role-based document access
- Audit logging
- Admin UI
- Docker Compose deployment

## Not Included

- External SaaS hosting
- Public multi-tenant hosting
- Company database querying
- Email/report workflows
- Business automation tools

Those belong to CMBrain Operations Edition.

## Main URL

After deployment:

```txt
http://SERVER_IP:8000
```

With reverse proxy and domain:

```txt
https://cmbrain.company.com
```

## Recommended Reading

1. `01-requirements.md`
2. `02-deployment.md`
3. `03-first-admin.md`
4. `04-operations.md`
5. `05-backup-restore.md`
6. `06-updates.md`
7. `07-security.md`
8. `08-troubleshooting.md`
9. `09-license-template.md`
