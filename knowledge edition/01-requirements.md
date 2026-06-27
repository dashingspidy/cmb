# Requirements

## Minimum Server

```txt
CPU: 4 vCPU
RAM: 16 GB
Disk: 100 GB SSD
OS: Ubuntu 24.04 LTS
```

This is enough for small pilots with small local models.

## Recommended Server

```txt
CPU: 8 vCPU+
RAM: 32 GB+
Disk: 250 GB+ SSD
GPU: NVIDIA GPU or Apple Silicon GPU if local Mac deployment
OS: Ubuntu 24.04 LTS
```

## Local Office Deployment

A Mac mini can be used as an on-prem server.

Recommended:

```txt
Mac mini Apple Silicon
RAM: 24 GB+
Storage: 512 GB+
Docker Desktop or Colima
```

Avoid Intel Mac mini for production AI workloads.

## Required Software

- Docker
- Docker Compose
- Git

## Network

For company LAN use:

```txt
http://SERVER_LAN_IP:8000
```

For production domain use:

```txt
https://cmbrain.company.com
```

Do not expose port `8000` directly to the public internet without HTTPS and firewall rules.
