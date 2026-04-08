@echo off
REM NEXUS AI - Cloud Run Quick Deploy Script for Windows
REM This script automates deploying NEXUS AI to Google Cloud Run

echo.
echo 🚀 NEXUS AI - Cloud Run Deployment Script
echo ==========================================
echo.

REM Check prerequisites
echo ✅ Checking prerequisites...

where gcloud >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ gcloud CLI not found. Install it from: https://cloud.google.com/sdk/docs/install
    exit /b 1
)

where docker >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo ❌ Docker not found. Install it from: https://www.docker.com/products/docker-desktop
    exit /b 1
)

echo ✅ Prerequisites OK
echo.

REM Get configuration
echo 📋 Configuration
echo ===============
echo.

set /p PROJECT_ID="Enter your GCP Project ID (press Enter for current): "
if "%PROJECT_ID%"=="" (
    for /f "tokens=*" %%i in ('gcloud config get-value project') do set PROJECT_ID=%%i
    echo Using project: %PROJECT_ID%
)

set /p REGION="Enter Cloud Run region (default: us-central1): "
if "%REGION%"=="" (
    set REGION=us-central1
)

set /p GROQ_API_KEY="Enter your Groq API Key: "

if "%GROQ_API_KEY%"=="" (
    echo ❌ Groq API Key is required
    exit /b 1
)

echo.
echo Configuration Summary:
echo   Project ID: %PROJECT_ID%
echo   Region: %REGION%
echo   Groq API Key: *** (hidden for security)
echo.

REM Set project
echo 🔧 Setting up Google Cloud...
call gcloud config set project %PROJECT_ID%

REM Enable required APIs
echo 📡 Enabling required APIs...
call gcloud services enable containerregistry.googleapis.com cloudbuild.googleapis.com run.googleapis.com secretmanager.googleapis.com

REM Configure Docker authentication
echo 🔐 Configuring Docker authentication...
call gcloud auth configure-docker

REM Create secret
echo 🔑 Creating Groq API Key secret...
gcloud secrets versions list groq-api-key >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    echo %GROQ_API_KEY% | gcloud secrets versions add groq-api-key --data-file=-
) else (
    echo %GROQ_API_KEY% | gcloud secrets create groq-api-key --data-file=-
)

REM Grant permissions
echo 👤 Granting permissions...
gcloud secrets add-iam-policy-binding groq-api-key ^
    --member=serviceAccount:%PROJECT_ID%@appspot.gserviceaccount.com ^
    --role=roles/secretmanager.secretAccessor

REM Build and push
echo.
echo 🏗️ Building Docker image and pushing to Google Container Registry...
call gcloud builds submit --tag gcr.io/%PROJECT_ID%/nexus-ai:latest

REM Deploy to Cloud Run
echo.
echo 🚀 Deploying to Cloud Run...
call gcloud run deploy nexus-ai ^
    --image gcr.io/%PROJECT_ID%/nexus-ai:latest ^
    --platform managed ^
    --region %REGION% ^
    --allow-unauthenticated ^
    --memory 1Gi ^
    --timeout 3600 ^
    --max-instances 10 ^
    --set-env-vars=PORT=8080 ^
    --update-secrets=GROQ_API_KEY=groq-api-key:latest

REM Get URL
echo.
echo ✅ Deployment complete!

for /f "tokens=*" %%i in ('gcloud run services describe nexus-ai --region %REGION% --format="value(status.url)"') do set SERVICE_URL=%%i

echo.
echo 🎉 Your NEXUS AI is now live!
echo 📍 URL: %SERVICE_URL%
echo.
echo Next steps:
echo 1. Visit: %SERVICE_URL%
echo 2. API Docs: %SERVICE_URL%/docs
echo 3. View logs: gcloud run logs read nexus-ai --region %REGION% --follow
echo.
