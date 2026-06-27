# Backup and Restore

CMBrain stores data in Docker volumes and the local `storage` folder.

Important data:

- Postgres database
- Qdrant vector database
- Uploaded document files in `storage/`
- Ollama model volume, optional because models can be pulled again

## Backup Postgres

```bash
mkdir -p backups
sudo docker compose exec -T postgres pg_dump -U cmbrain cmbrain > backups/cmbrain_postgres.sql
```

## Backup Qdrant Volume

Stop services first for a consistent volume backup:

```bash
sudo docker compose stop api worker qdrant
sudo tar -czf backups/qdrant_data.tar.gz -C /var/lib/docker/volumes/cmbrain_qdrant_data/_data .
sudo docker compose start qdrant worker api
```

## Backup Uploaded Files

```bash
tar -czf backups/storage.tar.gz storage
```

## Restore Postgres

```bash
sudo docker compose exec -T postgres psql -U cmbrain cmbrain < backups/cmbrain_postgres.sql
```

## Restore Uploaded Files

```bash
tar -xzf backups/storage.tar.gz
```

## Restore Qdrant

Stop Qdrant first:

```bash
sudo docker compose stop qdrant
sudo tar -xzf backups/qdrant_data.tar.gz -C /var/lib/docker/volumes/cmbrain_qdrant_data/_data
sudo docker compose start qdrant
```

## Recommended Backup Schedule

```txt
Postgres: daily
storage/: daily
Qdrant: daily or after large document imports
Offsite copy: daily
Retention: 7 daily, 4 weekly, 3 monthly
```
