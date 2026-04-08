#!/bin/bash

# NEXUS AI - Cloud Run Quick Deploy Script
# This script automates deploying NEXUS AI to Google Cloud Run

set -e  # Exit on error

echo "🚀 NEXUS AI - Cloud Run Deployment Script"
echo "=========================================="
echo ""

# Check prerequisites
echo "✅ Checking prerequisites..."

if ! command -v gcloud &> /dev/null; then
    echo "❌ gcloud CLI not found. Install it from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Install it from: https://www.docker.com/products/docker-desktop"
    exit 1
fi

echo "✅ Prerequisites OK"
echo ""

# Get configuration
echo "📋 Configuration"
echo "==============="

read -p "Enter your GCP Project ID (or press Enter to use current): " PROJECT_ID
if [ -z "$PROJECT_ID" ]; then
    PROJECT_ID=$(gcloud config get-value project)
    echo "Using project: $PROJECT_ID"
fi

read -p "Enter Cloud Run region (default: us-central1): " REGION
REGION=${REGION:-us-central1}

read -p "Enter your Groq API Key: " GROQ_API_KEY

if [ -z "$GROQ_API_KEY" ]; then
    echo "❌ Groq API Key is required"
    exit 1
fi

echo ""
echo "Configuration Summary:"
echo "  Project ID: $PROJECT_ID"
echo "  Region: $REGION"
echo "  Groq API Key: ***" (hidden for security)
echo ""

# Set project
echo "🔧 Setting up Google Cloud..."
gcloud config set project $PROJECT_ID

# Enable required APIs
echo "📡 Enabling required APIs..."
gcloud services enable \
    containerregistry.googleapis.com \
    cloudbuild.googleapis.com \
    run.googleapis.com \
    secretmanager.googleapis.com

# Configure Docker authentication
echo "🔐 Configuring Docker authentication..."
gcloud auth configure-docker

# Create secret
echo "🔑 Creating Groq API Key secret..."
if gcloud secrets versions list groq-api-key --quiet 2>/dev/null; then
    echo -n "$GROQ_API_KEY" | gcloud secrets versions add groq-api-key --data-file=-
else
    echo -n "$GROQ_API_KEY" | gcloud secrets create groq-api-key --data-file=-
fi

# Grant permissions
echo "👤 Granting permissions..."
gcloud secrets add-iam-policy-binding groq-api-key \
    --member=serviceAccount:$PROJECT_ID@appspot.gserviceaccount.com \
    --role=roles/secretmanager.secretAccessor \
    --condition=None \
    --quiet || true

# Build and push
echo ""
echo "🏗️ Building Docker image and pushing to Google Container Registry..."
gcloud builds submit --tag gcr.io/$PROJECT_ID/nexus-ai:latest

# Deploy to Cloud Run
echo ""
echo "🚀 Deploying to Cloud Run..."
gcloud run deploy nexus-ai \
    --image gcr.io/$PROJECT_ID/nexus-ai:latest \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --memory 1Gi \
    --timeout 3600 \
    --max-instances 10 \
    --set-env-vars=PORT=8080 \
    --update-secrets=GROQ_API_KEY=groq-api-key:latest

# Get URL
echo ""
echo "✅ Deployment complete!"
SERVICE_URL=$(gcloud run services describe nexus-ai --region $REGION --format='value(status.url)')
echo ""
echo "🎉 Your NEXUS AI is now live!"
echo "📍 URL: $SERVICE_URL"
echo ""
echo "Next steps:"
echo "1. Visit: $SERVICE_URL"
echo "2. API Docs: $SERVICE_URL/docs"
echo "3. View logs: gcloud run logs read nexus-ai --region $REGION --follow"
echo ""
echo "To update your deployment later, run:"
echo "  gcloud builds submit --tag gcr.io/$PROJECT_ID/nexus-ai:latest"
echo ""
