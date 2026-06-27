# Deployment

## 1. Install Docker

Ubuntu:

```bash
sudo apt update
sudo apt install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker $USER
```

Log out and log back in after adding the Docker group.

## 2. Clone Project

```bash
git clone REPOSITORY_URL CMBrain
cd CMBrain
```

## 3. Configure Secrets

Edit `docker-compose.yml` before production use.

Change:

```yaml
JWT_SECRET: change-this-in-production-please-use-a-long-random-secret
POSTGRES_PASSWORD: cmbrain
```

Use strong random values.

## 4. Start Application

```bash
sudo docker compose up -d --build
```

## 5. Watch Startup

```bash
sudo docker compose logs -f api
sudo docker compose logs -f worker
sudo docker compose logs -f ollama-init
```

## 6. Open App

```txt
http://SERVER_IP:8000
```

## 7. Pull Model Manually If Needed

If `ollama-init` already completed before the model changed:

```bash
sudo docker compose exec ollama ollama pull gemma3:4b
sudo docker compose exec ollama ollama pull nomic-embed-text
sudo docker compose restart api worker
```

## 8. Verify Containers

```bash
sudo docker compose ps
```

Expected services:

```txt
api
worker
postgres
rabbitmq
qdrant
ollama
```
