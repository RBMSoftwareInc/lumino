# Deployment Guide for Lumino

This guide covers deploying Lumino to Streamlit Cloud for public access.

## Prerequisites

1. GitHub account
2. Streamlit Cloud account (free at [share.streamlit.io](https://share.streamlit.io))
3. Your code pushed to a GitHub repository

## Step 1: Prepare Your Repository

1. Ensure all files are committed:
```bash
git add .
git commit -m "Prepare for deployment"
```

2. Push to GitHub:
```bash
git push origin main
```

## Step 2: Deploy to Streamlit Cloud

### Option A: Deploy Dashboard Only (Recommended for Quick Start)

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Click "Sign in" and authorize with GitHub
3. Click "New app"
4. Fill in the form:
   - **Repository**: Select your repository
   - **Branch**: `main` (or your default branch)
   - **Main file path**: `streamlit_app.py`
   - **App URL**: Choose a unique URL (e.g., `lumino-validation`)
5. Click "Deploy"

Your app will be available at: `https://lumino-validation.streamlit.app`

### Option B: Deploy with API Backend

For a fully functional deployment, you'll need both the dashboard and API:

#### Deploy API to a Cloud Platform

**Heroku:**
1. Install Heroku CLI
2. Login: `heroku login`
3. Create app: `heroku create lumino-api`
4. Deploy: `git push heroku main`

**Railway:**
1. Go to [railway.app](https://railway.app)
2. New Project → Deploy from GitHub
3. Select repository
4. Set start command: `uvicorn app.api.main:app --host 0.0.0.0 --port $PORT`

**Render:**
1. Go to [render.com](https://render.com)
2. New Web Service → Connect GitHub
3. Select repository
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn app.api.main:app --host 0.0.0.0 --port $PORT`

#### Update Streamlit Secrets

1. In Streamlit Cloud, go to your app settings
2. Click "Secrets"
3. Add:
```toml
[api]
BASE_URL = "https://your-api-url.herokuapp.com"  # or railway.app, render.com, etc.

[gx]
SUITE_NAME = "lumino_asset_suite"
```

#### Update Dashboard to Use Secrets

The dashboard already supports environment variables. Update the BASE_URL in `dashboard.py` to read from secrets:

```python
# In dashboard.py, update the env_urls section:
import streamlit as st

# Try to get from secrets first
if hasattr(st, 'secrets') and 'api' in st.secrets:
    BASE_URL = st.secrets['api'].get('BASE_URL', 'http://localhost:8000')
else:
    env_urls = {
        "Dev": "http://localhost:8888",
        "Staging": "https://staging.api.lumino.io",
        "Prod": "https://api.lumino.io"
    }
    BASE_URL = env_urls[st.session_state.environment]
```

## Step 3: Environment Variables (Optional)

If you need to override configuration, set these in Streamlit Cloud:

- `LUMINO_ENV`: Environment name (dev/stg/prod)
- `API_BASE_URL`: API base URL
- `GX_SUITE_NAME`: Great Expectations suite name

## Step 4: Verify Deployment

1. Visit your Streamlit app URL
2. Test the dashboard functionality
3. Check that API endpoints respond (if deployed)

## Troubleshooting

### App Won't Deploy

- Check that `streamlit_app.py` exists and is valid
- Verify `requirements.txt` is up to date
- Check build logs in Streamlit Cloud

### API Connection Errors

- Verify API is deployed and accessible
- Check CORS settings in `app/api/main.py`
- Verify BASE_URL in secrets/environment variables

### Great Expectations Errors

- GE context will be created automatically on first validation
- Ensure `great_expectations/` directory is in `.gitignore` (it will be created at runtime)
- Check logs for specific GE errors

### Import Errors

- Ensure all dependencies are in `requirements.txt`
- Check that Python version is compatible (3.8+)

## Making Changes

After making code changes:

1. Commit and push to GitHub
2. Streamlit Cloud automatically redeploys (watch the "Manage app" page)
3. API will need manual redeploy (depends on platform)

## Public Access

Once deployed, your Streamlit app is publicly accessible. However:

- **API**: Make sure to set proper CORS if exposing publicly
- **Authentication**: Consider adding authentication for production use
- **Rate Limiting**: Implement rate limiting for public APIs

## Next Steps

- Set up CI/CD for automatic deployments
- Add authentication/authorization
- Set up monitoring and alerts
- Configure custom domain (Streamlit Cloud Pro)
- Set up database for persistent storage (replace in-memory stores)

