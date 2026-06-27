# Updates

## Update From Git

```bash
cd CMBrain
git pull
sudo docker compose up -d --build api worker
```

## Run Migrations

The API startup script runs:

```bash
alembic upgrade head
```

So migrations apply automatically when the API starts.

## Update Models

If the configured Ollama model changes:

```bash
sudo docker compose exec ollama ollama pull gemma3:4b
sudo docker compose restart api worker
```

## Full Restart

```bash
sudo docker compose down
sudo docker compose up -d --build
```

## Before Updating

Always run a backup first:

```bash
mkdir -p backups
sudo docker compose exec -T postgres pg_dump -U cmbrain cmbrain > backups/cmbrain_postgres_before_update.sql
tar -czf backups/storage_before_update.tar.gz storage
```
