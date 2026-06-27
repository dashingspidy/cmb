# Troubleshooting

## UI Does Not Load

Check API container:

```bash
sudo docker compose logs -f api
```

Check service status:

```bash
sudo docker compose ps
```

## Cannot Login

Check that user exists and password is correct.

Check API logs:

```bash
sudo docker compose logs -f api
```

## Admin Page Says Permission Denied

Assign admin role:

```bash
sudo docker compose exec -T -e ADMIN_EMAIL=user@company.com api python -m scripts.seed_permissions
```

Logout and login again.

## Document Stuck In Pending

Check worker:

```bash
sudo docker compose logs -f worker
```

Check RabbitMQ:

```bash
sudo docker compose logs -f rabbitmq
```

Restart worker:

```bash
sudo docker compose restart worker
```

## Qdrant Collection Missing

The collection is created during document processing.

Upload a document and check worker logs.

Check collection:

```bash
curl http://localhost:6333/collections/document_chunks
```

## Ollama Is Slow

Check loaded models:

```bash
curl http://localhost:11434/api/ps
```

Use a smaller model if needed:

```yaml
OLLAMA_CHAT_MODEL: gemma3:4b
```

For CPU-only servers, expect slower answers.

## Ollama Model Missing

Pull model manually:

```bash
sudo docker compose exec ollama ollama pull gemma3:4b
sudo docker compose exec ollama ollama pull nomic-embed-text
sudo docker compose restart api worker
```

## Too Many SQL Logs

SQL query logs are off by default.

To enable temporarily:

```yaml
SQL_ECHO: "true"
```

Then restart:

```bash
sudo docker compose restart api worker
```
