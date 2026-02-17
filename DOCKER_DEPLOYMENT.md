# 🐳 Docker Deployment Guide

Complete guide for building, pushing, and deploying the RAG application using Docker.

---

## 📋 Prerequisites

1. **Docker Installed** - [Download Docker Desktop](https://www.docker.com/products/docker-desktop/)
2. **Docker Hub Account** - [Sign up free](https://hub.docker.com/signup)
3. **Google API Key** - Get from [AI Studio](https://aistudio.google.com/app/apikey)

---

## 🚀 Quick Start

### Step 1: Login to Docker Hub
```bash
docker login
```

### Step 2: Build & Push (Choose Your Platform)

**Windows:**
```cmd
build-and-push.bat
```

**Linux/Mac:**
```bash
chmod +x build-and-push.sh
./build-and-push.sh
```

**Or Manual Commands:**
```bash
# Build
docker build -t YOUR_USERNAME/rag-app:latest .

# Push
docker push YOUR_USERNAME/rag-app:latest
```

### Step 3: Pull & Run Anywhere
```bash
# Pull the image
docker pull YOUR_USERNAME/rag-app:latest

# Run the container
docker run -d \
  -p 8001:8001 \
  -p 8000:8000 \
  -e GOOGLE_API_KEY=your_api_key_here \
  -v chroma_data:/app/data/chroma_db \
  YOUR_USERNAME/rag-app:latest
```

---

## 🎯 What You Get

### Docker Hub Image Includes:
✅ **FastAPI Backend** - Query API, document upload
✅ **Chainlit Frontend** - Beautiful chat UI
✅ **Chroma Vector DB** - Embedded (persistent storage)
✅ **e5-small-v2** - Pre-configured embeddings
✅ **All Dependencies** - No setup needed

### Image Size:
- **Base Image:** ~500MB
- **With Dependencies:** ~1.5GB
- **Optimized Layers:** Fast pulls and updates

---

## 📦 Docker Tags Strategy

Recommended tagging convention:

```bash
# Production releases
YOUR_USERNAME/rag-app:1.0.0
YOUR_USERNAME/rag-app:1.1.0
YOUR_USERNAME/rag-app:2.0.0

# Latest stable
YOUR_USERNAME/rag-app:latest

# Development versions
YOUR_USERNAME/rag-app:dev
YOUR_USERNAME/rag-app:beta
```

---

## 🌐 Deployment Platforms

Your Docker image works on ANY platform that supports Docker:

### 1. **Railway** (Recommended)
```bash
# Connect GitHub repo
# Railway auto-detects Dockerfile
# Set environment variables:
#   - GOOGLE_API_KEY
#   - DATABASE_URL (PostgreSQL addon)
```

### 2. **Render**
```bash
# Web Service
# Dockerfile Path: ./Dockerfile
# Environment Variables: GOOGLE_API_KEY
```

### 3. **AWS (ECS/EKS/App Runner)**
- Push to ECR (Elastic Container Registry)
- Deploy with one click

### 4. **Google Cloud (Cloud Run)**
- Push to GCR (Google Container Registry)
- Deploy to Cloud Run

### 5. **Azure (Container Instances)**
- Push to ACR (Azure Container Registry)
- Deploy to Container Instances

---

## 🔧 Configuration

### Environment Variables Required:
```bash
GOOGLE_API_KEY=your_gemini_api_key
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/db
```

### Optional Variables:
```bash
EMBEDDING_MODEL=intfloat/e5-small-v2
LLM_MODEL=models/gemini-2.5-flash
CHROMA_PERSIST_DIRECTORY=/app/data/chroma_db
CHUNK_SIZE=512
TOP_K=5
```

---

## 📊 Volumes (Persistent Data)

```bash
# Chroma vector database
-v chroma_db:/app/data/chroma_db

# Model cache (e5-small-v2 embeddings)
-v hf_cache:/app/data/models

# Uploaded documents
-v documents:/app/data/documents
```

---

## 🏥 Production Considerations

### Resource Requirements:
- **CPU:** 2+ cores recommended
- **RAM:** 2GB minimum (for Chroma + e5-small-v2)
- **Storage:** 5GB+ (for models + documents + vectors)

### Scaling:
- **Horizontal:** Run multiple containers behind load balancer
- **Vertical:** Increase CPU/RAM for better performance
- **Database:** Use managed PostgreSQL (Railway, AWS RDS, etc.)

---

## 🔄 CI/CD Integration

### GitHub Actions Example:
```yaml
name: Build and Push

on:
  push:
    tags:
      - 'v*'

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Login to Docker Hub
        uses: docker/login-action@v2
        with:
          username: ${{ secrets.DOCKERHUB_USERNAME }}
          password: ${{ secrets.DOCKERHUB_TOKEN }}

      - name: Build and push
        uses: docker/build-push-action@v4
        with:
          context: .
          push: true
          tags: |
            YOUR_USERNAME/rag-app:latest
            YOUR_USERNAME/rag-app:${{ github.ref_name }}
```

---

## 📝 Update Process

1. **Make code changes**
2. **Bump version** (if needed)
3. **Build & push:**
   ```bash
   ./build-and-push.sh v1.1.0
   ```
4. **Pull update:**
   ```bash
   docker pull YOUR_USERNAME/rag-app:v1.1.0
   ```
5. **Restart container**

---

## 🆚 Troubleshooting

### Build fails?
```bash
# Clear Docker cache
docker system prune -a

# Rebuild without cache
docker build --no-cache -t rag-app:latest .
```

### Container won't start?
```bash
# Check logs
docker logs rag-app

# Check environment variables
docker inspect rag-app | grep -A 20 Env
```

### Can't connect to database?
```bash
# Ensure postgres is running
docker-compose up -d postgres

# Check connection
docker exec -it rag-app curl http://postgres:5432
```

---

## 📚 Additional Resources

- [Docker Hub](https://hub.docker.com/)
- [Docker Documentation](https://docs.docker.com/)
- [Railway Docker Guide](https://docs.railway.app/guides/deploying-with-docker)
- [Render Docker Guide](https://render.com/docs/docker)

---

**Need help?** Check the main README.md or open an issue on GitHub! 🚀
