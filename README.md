# Microservices API Gateway & Auth Service

[![CI](https://github.com/YashShevkar30/api-gateway-auth-service/actions/workflows/ci.yml/badge.svg)](https://github.com/YashShevkar30/api-gateway-auth-service/actions)

A centralized API Gateway handling authentication, rate limiting, and reverse proxy routing
to downstream microservices. Shows strong system design and backend engineering skills.

## 🏗️ Architecture
```
Client Request → API Gateway → Rate Limiter (Redis)
                      ↓
                JWT Auth (SQLAlchemy/Postgres)
                      ↓
           Reverse Proxy (httpx)
             ↙        ↓        ↘
     Order Svc   Payment Svc  Inventory Svc
```

## 🔧 Features
1. **Authentication:** Secure JWT generation and validation using `python-jose` and `passlib`.
2. **Rate Limiting:** Redis-backed sliding window rate limiter to protect downstream services, with an in-memory fallback.
3. **Dynamic Proxying:** Forwards authenticated requests to internal microservices (e.g., `/proxy/orders/*`).
4. **Header Enrichment:** Automatically attaches verified user context (ID, username) for internal service consumption.

## 🚀 Quick Start
```bash
docker-compose up -d
curl -X POST http://localhost:8000/auth/login -d "username=admin&password=dev"
# Use token to query downstream mock
curl -H "Authorization: Bearer <TOKEN>" http://localhost:8000/proxy/orders/123
```

## 📄 Platform Stack
- **Framework:** FastAPI
- **Database:** PostgreSQL via SQLAlchemy ORM
- **Cache / Limiter:** Redis
- **Containerization:** Docker & Docker Compose
