# NEXUS AI - Cloud Run Deployment Guide

## Overview
This guide walks you through deploying NEXUS AI to Google Cloud Run - a serverless platform that automatically scales your FastAPI application.

## 📋 Prerequisites

1. **Google Cloud Account** - [Create one here](https://cloud.google.com/free)
2. **Google Cloud SDK** - [Install gcloud CLI](https://cloud.google.com/sdk/docs/install)
3. **Docker** - [Install Docker](https://www.docker.com/products/docker-desktop)
4. **Git** - For version control
5. **Groq API Key** - [Get free key](https://console.groq.com/)
6. **Active GCP Project** - With billing enabled

## 🚀 Deployment Steps

### Step 1: Prepare Your Environment

```bash
# Initialize Google Cloud CLI
gcloud init

# Set your project ID (replace YOUR_PROJECT_ID)
export PROJECT_ID="YOUR_PROJECT_ID"
gcloud config set project $PROJECT_ID

# Set your region (e.g., us-central1)
export REGION="us-central1"
gcloud config set compute/region $REGION
```

### Step 2: Build Docker Image Locally (Optional Testing)

```bash
# Build the image
docker build -t nexus-ai:latest .

# Test locally
docker run -p 8080:8080 \
  -e GROQ_API_KEY="your_api_key_here" \
  -e PORT=8080 \
  nexus-ai:latest

# Visit http://localhost:8080
```

### Step 3: Configure Google Cloud Registry

```bash
# Enable required APIs
gcloud services enable containerregistry.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com

# Configure Docker authentication
gcloud auth configure-docker
```

### Step 4: Push Docker Image to Google Container Registry

```bash
# Build and push in one command
gcloud builds submit --tag gcr.io/$PROJECT_ID/nexus-ai:latest

# Alternative: Build locally and push
# docker build -t gcr.io/$PROJECT_ID/nexus-ai:latest .
# docker push gcr.io/$PROJECT_ID/nexus-ai:latest
```

Monitor build progress at: [Google Cloud Console - Cloud Build](https://console.cloud.google.com/cloud-build)

### Step 5: Create Secret for API Keys (Recommended)

```bash
# Create a secret for Groq API key
echo -n "your_groq_api_key_here" | gcloud secrets create groq-api-key --data-file=-

# Grant Cloud Run service account access to the secret
gcloud secrets add-iam-policy-binding groq-api-key \
  --member=serviceAccount:$PROJECT_ID@appspot.gserviceaccount.com \
  --role=roles/secretmanager.secretAccessor
```

### Step 6: Deploy to Cloud Run

**Option A: Using gcloud CLI (Recommended)**

```bash
gcloud run deploy nexus-ai \
  --image gcr.io/$PROJECT_ID/nexus-ai:latest \
  --platform managed \
  --region $REGION \
  --allow-unauthenticated \
  --memory 1Gi \
  --timeout 3600 \
  --max-instances 10 \
  --set-env-vars=PORT=8080 \
  --set-secrets=GROQ_API_KEY=groq-api-key:latest \
  --update-secrets=GROQ_API_KEY=groq-api-key:latest
```

**Option B: Using Google Cloud Console**

1. Go to [Cloud Run](https://console.cloud.google.com/run)
2. Click "Create Service"
3. Select container image: `gcr.io/$PROJECT_ID/nexus-ai:latest`
4. Configure:
   - Service name: `nexus-ai`
   - Region: `us-central1`
   - Authentication: Allow unauthenticated invocations
   - Memory: 1GB
   - Timeout: 1 hour (3600s)
5. Add environment variables:
   - PORT: 8080
   - Add secret: GROQ_API_KEY
6. Click "Create"

### Step 7: Get Your Public URL

```bash
# After deployment completes, get the service URL
gcloud run services describe nexus-ai --region $REGION --format='value(status.url)'
```

Your public URL will be: `https://nexus-ai-XXXXX-REGION.a.run.app`

## ✅ Testing Your Deployment

```bash
# Test health endpoint
curl https://nexus-ai-XXXXX-REGION.a.run.app/health

# Test main endpoint
curl https://nexus-ai-XXXXX-REGION.a.run.app/

# View API documentation
# Visit: https://nexus-ai-XXXXX-REGION.a.run.app/docs
```

## 📊 Monitoring & Logging

### View Logs
```bash
gcloud run logs read nexus-ai --region $REGION --limit 50

# Stream logs in real-time
gcloud run logs read nexus-ai --region $REGION --limit 50 --follow
```

### Monitor in Cloud Console
- [Cloud Run Dashboard](https://console.cloud.google.com/run)
- [Cloud Monitoring](https://console.cloud.google.com/monitoring)
- [Cloud Logging](https://console.cloud.google.com/logs)

## 🔧 Updating Your Deployment

### Push New Version
```bash
# Make code changes locally, then:
gcloud builds submit --tag gcr.io/$PROJECT_ID/nexus-ai:v2

# Update the Cloud Run service
gcloud run deploy nexus-ai \
  --image gcr.io/$PROJECT_ID/nexus-ai:v2 \
  --region $REGION
```

### Update Secrets
```bash
# Update the API key secret
echo -n "new_api_key" | gcloud secrets versions add groq-api-key --data-file=-

# Cloud Run automatically picks up the new version
```

## 💾 Database Persistence

**Important**: SQLite on Cloud Run is **ephemeral** - data will be lost when the service scales down.

### Solution: Use Cloud SQL

```bash
# Create a PostgreSQL instance (recommended)
gcloud sql instances create nexus-db \
  --database-version POSTGRES_15 \
  --tier db-g1-small \
  --region $REGION

# Create database
gcloud sql databases create nexus_ai --instance=nexus-db

# Get connection string
gcloud sql instances describe nexus-db --format='value(connectionName)'
```

Then update `backend/database/db.py` to use PostgreSQL instead of SQLite.

## 💰 Cost Estimation

### Cloud Run Pricing
- **Compute**: $0.00002400 per CPU-second
- **Memory**: $0.0000025 per GiB-second  
- **Requests**: Free tier includes 2M requests/month
- **Data transfer**: $0.12/GB egress

### Estimated Monthly Cost (Light Usage)
- 100K requests/month: ~$0.50
- 1GB memory, 1 CPU: ~$5-10
- **Total**: ~$5-15/month (free tier often covers it)

### Reduce Costs
- Set `--max-instances 1` for low traffic
- Use `--memory 512Mi` instead of 1Gi
- Enable Cloud CDN for static assets
- Use Cloud Scheduler for background tasks

## 🔐 Security Considerations

### ✅ Already Configured
- CORS middleware enabled
- Environment variables secured via Cloud Secrets
- HTTPS by default
- Automatic SSL certificates

### 🔒 Recommended Additions
1. **Restrict CORS**: Update `allow_origins` in `main.py`
   ```python
   allow_origins=[
       "https://yourdomain.com",
       "https://www.yourdomain.com"
   ]
   ```

2. **Add Authentication**: Implement JWT tokens
3. **Rate Limiting**: Add API rate limiting middleware
4. **WAF**: Enable Cloud Armor for DDoS protection

## 🚨 Troubleshooting

### Issue: Service doesn't start
```bash
gcloud run logs read nexus-ai --limit 50
# Check for Python errors in logs
```

### Issue: 500 Internal Server Error
```bash
# Check environment variables are set correctly
gcloud run services describe nexus-ai

# Verify API key is valid
curl https://api.groq.com/health \
  -H "Authorization: Bearer $GROQ_API_KEY"
```

### Issue: Timeout errors
```bash
# Increase timeout
gcloud run services update nexus-ai \
  --timeout 3600 \
  --region $REGION
```

### Issue: Database not persisting
```bash
# Use Cloud SQL instead of SQLite
# Update connection string in backend/database/db.py
```

## 📱 Access Your Application

Once deployed, access at:
- **Main UI**: https://nexus-ai-XXXXX-REGION.a.run.app
- **API Docs**: https://nexus-ai-XXXXX-REGION.a.run.app/docs
- **OpenAPI JSON**: https://nexus-ai-XXXXX-REGION.a.run.app/openapi.json

## 🔄 CI/CD Integration (Optional)

### GitHub Actions Deployment
```yaml
name: Deploy to Cloud Run

on:
  push:
    branches: [main]

env:
  PROJECT_ID: ${{ secrets.GCP_PROJECT_ID }}
  REGION: us-central1

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v1
        with:
          service_account_key: ${{ secrets.GCP_SA_KEY }}
          project_id: ${{ env.PROJECT_ID }}
      
      - name: Build and Push
        run: gcloud builds submit --tag gcr.io/$PROJECT_ID/nexus-ai:latest
      
      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy nexus-ai \
            --image gcr.io/$PROJECT_ID/nexus-ai:latest \
            --region $REGION \
            --allow-unauthenticated
```

## 📚 Additional Resources

- [Cloud Run Documentation](https://cloud.google.com/run/docs)
- [FastAPI Deployment Guide](https://fastapi.tiangolo.com/deployment/)
- [Cloud Run Python Samples](https://github.com/GoogleCloudPlatform/python-docs-samples/tree/main/run)
- [Google Cloud SDK Reference](https://cloud.google.com/sdk/gcloud/reference/run)

## ✨ Next Steps

1. ✅ Deploy to Cloud Run (this guide)
2. 🔐 Add authentication and authorization
3. 📊 Migrate to Cloud SQL for production
4. 🚨 Set up monitoring and alerting
5. 🔄 Configure CI/CD pipeline
6. 📈 Enable Cloud CDN for caching

---

**Last Updated**: April 8, 2026  
**Status**: Ready for Deployment  
**Cloud Run Service URL**: Check after deployment with `gcloud run services list`
