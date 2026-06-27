# Operations

## Start

```bash
sudo docker compose up -d
```

## Stop

```bash
sudo docker compose down
```

## Restart

```bash
sudo docker compose restart
```

## Rebuild After Code Update

```bash
sudo docker compose up -d --build api worker
```

## View Logs

```bash
sudo docker compose logs -f api
sudo docker compose logs -f worker
sudo docker compose logs -f ollama
```

## Check Running Services

```bash
sudo docker compose ps
```

## Check Ollama Models

```bash
curl http://localhost:11434/api/ps
```

## Check Qdrant Collection

```bash
curl http://localhost:6333/collections/document_chunks
```

## Check Document Processing

In the UI:

```txt
Documents -> status should become ready
```

From logs:

```bash
sudo docker compose logs -f worker
```

Successful processing shows:

```txt
Task documents.process succeeded
```

## Supported Upload Formats

- PDF
- DOCX
- TXT
- CSV
- XLSX

OCR fallback is available for scanned PDFs if system packages are installed in the Docker image.
