# Deployment Guide

## Frontend (Netlify) - ✅ Deployed
**URL**: https://self-improving-prompt-optimization.netlify.app/

### Current Issue: Network Error
The frontend is deployed but showing "Network Error" because:
1. **REACT_APP_API_URL is not set** in Netlify environment variables
2. **Backend API is not deployed** - The frontend needs a backend API to connect to

### Fix Steps:

#### Step 1: Deploy Backend API
The backend needs to be deployed to a service that supports Python/FastAPI:
- **Railway** (Recommended): https://railway.app
- **Render**: https://render.com
- **Heroku**: https://heroku.com
- **DigitalOcean App Platform**: https://www.digitalocean.com/products/app-platform

#### Step 2: Set Environment Variables in Netlify
1. Go to https://app.netlify.com
2. Select your site: `self-improving-prompt-optimization`
3. Go to **Site settings** → **Environment variables**
4. Click **Add variable**
5. Add:
   - **Key**: `REACT_APP_API_URL`
   - **Value**: Your deployed backend URL (e.g., `https://your-api.railway.app/api/v1`)
6. Click **Save**
7. Go to **Deploys** → **Trigger deploy** → **Deploy site** (to rebuild with new env var)

## Backend Deployment Options

### Option 1: Railway (Recommended)

1. **Sign up**: https://railway.app
2. **Create new project** → **Deploy from GitHub repo**
3. **Select this repository**
4. **Add environment variables**:
   ```
   DATABASE_URL=postgresql://... (Railway provides this)
   REDIS_URL=redis://... (Add Redis service in Railway)
   OPENAI_API_KEY=your-key
   ANTHROPIC_API_KEY=your-key
   JUDGE_OPENAI_API_KEY=your-key
   SECRET_KEY=your-secret-key
   ENVIRONMENT=production
   ```
5. **Set start command**: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
6. **Add PostgreSQL service** in Railway
7. **Add Redis service** in Railway
8. **Deploy** - Railway will provide a URL like `https://your-app.railway.app`

### Option 2: Render

1. **Sign up**: https://render.com
2. **New** → **Web Service**
3. **Connect GitHub** → Select repository
4. **Configure**:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
5. **Add environment variables** (same as Railway)
6. **Add PostgreSQL** database
7. **Add Redis** instance
8. **Deploy**

### Option 3: DigitalOcean App Platform

1. **Sign up**: https://www.digitalocean.com
2. **Create App** → **GitHub** → Select repository
3. **Configure**:
   - **Type**: Web Service
   - **Build Command**: `pip install -r requirements.txt`
   - **Run Command**: `uvicorn src.main:app --host 0.0.0.0 --port $PORT`
4. **Add PostgreSQL** database
5. **Add Redis** instance
6. **Add environment variables**
7. **Deploy**

## Quick Fix for Testing

If you want to test the frontend quickly with a local backend:

1. **Run backend locally**:
   ```bash
   cd /Users/arnobrizwan/Self-Improving-Prompt-Optimization-Api
   source venv/bin/activate
   uvicorn src.main:app --host 0.0.0.0 --port 8000
   ```

2. **Use ngrok to expose local backend**:
   ```bash
   ngrok http 8000
   ```
   This gives you a public URL like `https://abc123.ngrok.io`

3. **Set in Netlify**:
   - `REACT_APP_API_URL=https://abc123.ngrok.io/api/v1`
   - Redeploy

## Database Migration

After deploying backend, run migrations:
```bash
# On your deployment platform, run:
alembic upgrade head
```

Or add to startup script:
```python
# In src/main.py startup event
from src.database.connection import init_db
init_db()
```

## Verification

1. **Backend health check**: `https://your-api-url.com/health`
2. **Backend docs**: `https://your-api-url.com/docs`
3. **Frontend**: Should connect to backend after setting `REACT_APP_API_URL`

## Troubleshooting

### Network Error
- ✅ Check `REACT_APP_API_URL` is set in Netlify
- ✅ Check backend is deployed and accessible
- ✅ Check CORS is configured (already set to `allow_origins=["*"]`)

### CORS Errors
- Backend already has CORS enabled for all origins
- If issues persist, update `src/main.py` to include specific Netlify domain

### Database Connection
- Ensure `DATABASE_URL` is set correctly
- Run migrations: `alembic upgrade head`

