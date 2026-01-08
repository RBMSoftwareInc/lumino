# Lumino - Data Validation Platform

Lumino is a comprehensive data validation and monitoring platform built with Great Expectations, FastAPI, and Streamlit. It provides real-time data validation, CDC monitoring, and a modern web interface for managing data quality.

## Features

- ✅ **Great Expectations Integration**: Full implementation of GE v3 for data validation
- 🔄 **CDC Monitoring**: Kafka-based Change Data Capture monitoring
- 📊 **Real-time Dashboard**: Streamlit-based UI for monitoring and configuration
- 🚀 **REST API**: FastAPI backend for validation and data management
- 📧 **Notifications**: Slack and Email notifications for validation failures
- 🔌 **Multiple Sinks**: Support for Postgres, SingleStore, and more

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Kafka     │────▶│ Lumino Router│────▶│   Sinks     │
│   (CDC)     │     │  & Validator │     │(Postgres/   │
└─────────────┘     └──────────────┘     │ SingleStore)│
                          │               └─────────────┘
                          │
                          ▼
                   ┌──────────────┐
                   │ Great        │
                   │ Expectations │
                   └──────────────┘
                          │
                          ▼
                   ┌──────────────┐
                   │  FastAPI     │
                   │  Backend     │
                   └──────────────┘
                          │
                          ▼
                   ┌──────────────┐
                   │  Streamlit   │
                   │  Dashboard   │
                   └──────────────┘
```

## Installation

For detailed local setup instructions, see **[LOCAL_SETUP.md](LOCAL_SETUP.md)**.

### Quick Start

1. Clone the repository:
```bash
git clone <repository-url>
cd Lumino
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure the application:
   - Edit `app/config/dev.yml` with your settings
   - Update Kafka, database, and Great Expectations configuration

5. Run the application:
```bash
# Terminal 1: Start API
uvicorn app.api.main:app --reload --port 8000

# Terminal 2: Start Dashboard
streamlit run streamlit_app.py
```

For complete setup instructions, troubleshooting, and development workflow, see **[LOCAL_SETUP.md](LOCAL_SETUP.md)**.

## Configuration

Configuration is managed through YAML files in `app/config/`:
- `dev.yml` - Development environment
- `stg.yml` - Staging environment
- `prod.yml` - Production environment

Key configuration sections:
- **kafka**: Kafka connection settings
- **sinks**: Database sink configurations
- **gx**: Great Expectations settings
- **logging**: Logging configuration

### Environment Variables

You can override config values using environment variables:
- `LUMINO_ENV`: Environment name (dev/stg/prod)
- `KAFKA_BOOTSTRAP_SERVERS`: Kafka bootstrap servers
- `GX_SUITE_NAME`: Great Expectations suite name
- `API_BASE_URL`: API base URL for Streamlit dashboard

## Usage

### Running the API Server

```bash
uvicorn app.api.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

### Running the Streamlit Dashboard

```bash
streamlit run streamlit_app.py
# or
streamlit run app/ui/dashboard.py
```

The dashboard will be available at `http://localhost:8501`

### Running the Kafka Consumer (CDC Router)

```bash
python -m app.core.router
```

### API Endpoints

- `POST /validate` - Validate data (file upload)
- `POST /validate/json` - Validate data (JSON body)
- `GET /validations` - Get recent validation results
- `GET /validation/{project_id}` - Get validation details
- `GET /stats` - Get validation statistics
- `POST /expectation` - Add a new expectation
- `GET /expectations` - Get all expectations
- `GET /cdc/topics` - Get CDC topics
- `GET /cdc/last-scan` - Get last scan timestamps
- `GET /health` - Health check

## Deployment to Streamlit Cloud

### Step 1: Push to GitHub

1. Create a GitHub repository
2. Push your code:
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin <your-repo-url>
git push -u origin main
```

### Step 2: Deploy on Streamlit Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io)
2. Sign in with your GitHub account
3. Click "New app"
4. Select your repository
5. Set the main file path: `streamlit_app.py`
6. Configure environment variables (if needed):
   - `LUMINO_ENV`: Set to your environment
   - `API_BASE_URL`: Set to your API URL (or use default localhost for demo)
   - `KAFKA_BOOTSTRAP_SERVERS`: Your Kafka servers (if using CDC)
7. Click "Deploy"

### Step 3: Deploy the API (Optional)

For a fully functional deployment, you'll also need to deploy the FastAPI backend:

#### Option A: Deploy to Heroku/Railway/Render

1. Create a `Procfile`:
```
web: uvicorn app.api.main:app --host 0.0.0.0 --port $PORT
```

2. Deploy using your preferred platform

#### Option B: Use Streamlit Secrets for API URL

In Streamlit Cloud, you can set secrets in the app settings. Update `dashboard.py` to read from `st.secrets`:

```python
BASE_URL = st.secrets.get("API_BASE_URL", "http://localhost:8000")
```

### Public Access

Once deployed on Streamlit Cloud, your app will be publicly accessible at:
```
https://<your-app-name>.streamlit.app
```

## Great Expectations Integration

Lumino uses Great Expectations v3 for data validation. The implementation includes:

- **Dynamic Expectation Suites**: Create and manage expectation suites programmatically
- **Default Expectations**: Pre-configured expectations for common data quality checks
- **Runtime Validation**: Validate dataframes and individual records
- **Result Processing**: Structured validation results with detailed failure information

### Adding Expectations

You can add expectations via:
1. API: `POST /expectation`
2. Dashboard: Configuration page → Expectation Editor
3. Code: Use `add_expectation_to_suite()` function

### Default Expectations

- Column non-null checks
- Uniqueness validation
- Value set validation
- Range validation
- Regex pattern matching
- Data type validation

## Development

### Project Structure

```
Lumino/
├── app/
│   ├── api/           # FastAPI endpoints
│   ├── core/          # Core validation and routing logic
│   ├── gx/            # Great Expectations integration
│   ├── sinks/         # Database sink implementations
│   ├── ui/            # Streamlit dashboard
│   ├── utils/         # Utility functions
│   └── config/        # Configuration files
├── logs/              # Application logs
├── great_expectations/ # GE context (auto-generated)
├── requirements.txt   # Python dependencies
├── streamlit_app.py   # Streamlit entry point
└── README.md          # This file
```

### Running Tests

```bash
# Add test files and run
pytest
```

### Code Quality

```bash
# Format code
black app/

# Lint code
flake8 app/
```

## Troubleshooting

### Great Expectations Context Issues

If you encounter GE context errors:
1. Delete the `great_expectations/` directory
2. Restart the application (context will be recreated)

### API Connection Issues

If the Streamlit dashboard can't connect to the API:
1. Check that the API server is running
2. Verify `API_BASE_URL` in configuration
3. Check CORS settings in `app/api/main.py`

### Kafka Connection Issues

If CDC monitoring isn't working:
1. Verify Kafka is running
2. Check Kafka configuration in `app/config/*.yml`
3. Verify topic names and consumer group IDs

## License

[Your License Here]

## Contributing

[Contributing Guidelines]

## Support

For issues and questions, please open an issue on GitHub.

