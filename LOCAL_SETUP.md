# Local Setup Guide

This guide will help you run Lumino locally on your machine.

## Prerequisites

Before you begin, make sure you have the following installed:

- **Python 3.8 or higher** (Python 3.11 recommended)
- **pip** (Python package installer)
- **Git** (for cloning the repository)
- **PostgreSQL** (optional, for database sink)
- **Kafka** (optional, for CDC functionality)

### Check Your Python Version

```bash
python --version
# or
python3 --version
```

You should see Python 3.8 or higher.

## Step 1: Clone the Repository

If you haven't already, clone the repository:

```bash
git clone <repository-url>
cd Lumino
```

Or if you're already in the project directory, skip this step.

## Step 2: Create a Virtual Environment

It's recommended to use a virtual environment to isolate dependencies:

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

You should see `(venv)` in your terminal prompt when the virtual environment is active.

## Step 3: Install Dependencies

Install all required Python packages:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

This will install:
- Great Expectations
- FastAPI and Uvicorn
- Streamlit
- Pandas
- And all other dependencies

## Step 4: Configure the Application

### Basic Configuration

The application uses YAML configuration files located in `app/config/`. The default configuration file is `app/config/dev.yml`.

1. **Review the configuration file**:
```bash
cat app/config/dev.yml
```

2. **Update configuration** (if needed):
   - Kafka settings (if using CDC)
   - Database connection details (if using database sinks)
   - Logging settings

### Configuration Options

Key configuration sections in `dev.yml`:

```yaml
kafka:
  bootstrap_servers: "localhost:9092"
  source_topic: "your-topic-name"
  group_id: "lumino-router"

sinks:
  postgres:
    enabled: true
    host: "localhost"
    port: 5432
    db: "your_database"
    user: "your_user"
    password: "your_password"

gx:
  enabled: true
  suite_name: "lumino_asset_suite"

logging:
  level: "INFO"
  file: "logs/lumino.log"
```

### Environment Variables (Optional)

You can also override configuration using environment variables:

```bash
# Set environment (dev/stg/prod)
export LUMINO_ENV=dev

# Override API URL
export API_BASE_URL=http://localhost:8000

# Override Kafka servers
export KAFKA_BOOTSTRAP_SERVERS=localhost:9092

# Override GE suite name
export GX_SUITE_NAME=lumino_asset_suite
```

## Step 5: Create Required Directories

Create directories that the application needs:

```bash
# Create logs directory
mkdir -p logs

# Great Expectations directory will be created automatically on first run
```

## Step 6: Running the Application

You can run different components of Lumino depending on what you need:

### Option A: Run API Server Only

Start the FastAPI backend server:

```bash
uvicorn app.api.main:app --reload --port 8000
```

The API will be available at:
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **Alternative Docs**: http://localhost:8000/redoc

### Option B: Run Streamlit Dashboard Only

Start the Streamlit dashboard (make sure API is running for full functionality):

```bash
streamlit run streamlit_app.py
# or
streamlit run app/ui/dashboard.py
```

The dashboard will be available at:
- **Dashboard**: http://localhost:8501

### Option C: Run Both (Recommended)

For full functionality, run both the API and Dashboard:

**Terminal 1 - API Server:**
```bash
uvicorn app.api.main:app --reload --port 8000
```

**Terminal 2 - Dashboard:**
```bash
streamlit run streamlit_app.py
```

Then open your browser to http://localhost:8501

### Option D: Run Kafka Consumer (CDC Router)

If you're using Kafka for Change Data Capture:

```bash
python -m app.core.router
```

**Note**: Make sure Kafka is running and configured before starting the consumer.

## Step 7: Verify Installation

### Test the API

1. **Health Check**:
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy", "service": "lumino-api"}
```

2. **Get Stats**:
```bash
curl http://localhost:8000/stats
```

3. **Test Validation** (with a sample file):
```bash
# Create a sample CSV file
echo "PRODUCT_ID,PROJECT_ID,ASSET_TYPE,FILE_SIZE_MB" > sample.csv
echo "PROD-001,PRJ-001,image,10.5" >> sample.csv

# Test validation via API
curl -X POST http://localhost:8000/validate \
  -F "project_id=TEST-001" \
  -F "asset_type=Product" \
  -F "file=@sample.csv"
```

### Test the Dashboard

1. Open http://localhost:8501 in your browser
2. You should see the Lumino Validation Console
3. Navigate through different pages:
   - Dashboard
   - CDC Monitoring
   - Stats & Trends
   - Configuration
   - Notifications

## Common Issues and Solutions

### Issue: Port Already in Use

**Error**: `Address already in use`

**Solution**:
```bash
# Find process using port 8000
lsof -i :8000
# or on Windows:
netstat -ano | findstr :8000

# Kill the process or use a different port
uvicorn app.api.main:app --reload --port 8001
```

### Issue: Module Not Found

**Error**: `ModuleNotFoundError: No module named 'app'`

**Solution**:
- Make sure you're in the project root directory
- Ensure virtual environment is activated
- Verify all dependencies are installed: `pip install -r requirements.txt`

### Issue: Great Expectations Context Errors

**Error**: GE context initialization errors

**Solution**:
```bash
# Delete and let GE recreate the context
rm -rf great_expectations/
# Restart the application - context will be recreated automatically
```

### Issue: Database Connection Errors

**Error**: Database connection failures

**Solution**:
- Verify PostgreSQL is running: `pg_isready` or `psql -U your_user -d your_db`
- Check database credentials in `app/config/dev.yml`
- Ensure database exists: `CREATE DATABASE your_database;`

### Issue: Kafka Connection Errors

**Error**: Kafka connection failures

**Solution**:
- Verify Kafka is running: `kafka-topics.sh --list --bootstrap-server localhost:9092`
- Check Kafka bootstrap servers in config
- Ensure topic exists (or disable Kafka if not needed)

### Issue: Permission Errors (logs directory)

**Error**: Permission denied writing to logs

**Solution**:
```bash
chmod 755 logs
# or create logs directory with proper permissions
mkdir -p logs && chmod 755 logs
```

## Development Workflow

### Making Changes

1. **Edit code** in your preferred editor
2. **API Server**: With `--reload` flag, changes are automatically reloaded
3. **Dashboard**: Streamlit auto-reloads on file changes (or click "Rerun" button)
4. **Test changes** by refreshing the browser/API calls

### Debugging

1. **API Logs**: Check terminal output from uvicorn
2. **Application Logs**: Check `logs/lumino.log`
3. **Streamlit Logs**: Check terminal output from streamlit
4. **Great Expectations Logs**: Check GE output in terminal

### Running Tests (if available)

```bash
# If you have pytest tests
pytest

# Run with coverage
pytest --cov=app
```

## Quick Start Script

You can create a simple startup script to run everything:

**start.sh** (macOS/Linux):
```bash
#!/bin/bash

# Activate virtual environment
source venv/bin/activate

# Start API in background
uvicorn app.api.main:app --reload --port 8000 &
API_PID=$!

# Wait for API to start
sleep 3

# Start Streamlit
streamlit run streamlit_app.py

# Cleanup on exit
trap "kill $API_PID" EXIT
```

**start.bat** (Windows):
```batch
@echo off
call venv\Scripts\activate
start "API Server" cmd /k "uvicorn app.api.main:app --reload --port 8000"
timeout /t 3
streamlit run streamlit_app.py
```

Make scripts executable:
```bash
chmod +x start.sh
```

## Next Steps

Once running locally:

1. **Explore the Dashboard**: Navigate through all pages
2. **Test Validation**: Upload sample files and validate data
3. **Add Expectations**: Use the Configuration page to add new expectations
4. **Review API Docs**: Visit http://localhost:8000/docs for API documentation
5. **Check Logs**: Monitor `logs/lumino.log` for application activity

## Additional Resources

- **API Documentation**: http://localhost:8000/docs (when API is running)
- **Streamlit Docs**: https://docs.streamlit.io
- **Great Expectations Docs**: https://docs.greatexpectations.io
- **FastAPI Docs**: https://fastapi.tiangolo.com

## Getting Help

If you encounter issues:

1. Check the logs in `logs/lumino.log`
2. Review error messages in terminal output
3. Verify all prerequisites are installed
4. Check configuration files for correct settings
5. Review the README.md for additional information

Happy coding! 🚀

