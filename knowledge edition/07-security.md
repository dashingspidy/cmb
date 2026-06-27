# Security

## Required Production Changes

Change these before production:

```yaml
JWT_SECRET: use-a-long-random-secret
POSTGRES_PASSWORD: use-a-strong-password
```

## Network

Do not expose internal service ports publicly:

- Postgres `5432`
- RabbitMQ `5672`, `15672`
- Qdrant `6333`
- Ollama `11434`

Only expose the web app through HTTPS.

## Firewall Example

Allow SSH and web:

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

If using only LAN access, allow port `8000` only inside the company network.

## HTTPS

Use Caddy or Nginx as a reverse proxy.

Recommended public URL:

```txt
https://cmbrain.company.com
```

## Accounts

- Create one admin user.
- Give normal employees only document permissions they need.
- Review audit logs regularly.
- Disable or remove unused accounts.

## Data Privacy

CMBrain Knowledge Edition is local-first.

Documents, embeddings, and answers stay on the deployed server unless the customer exposes the system or uploads data elsewhere.
