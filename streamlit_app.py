"""
Streamlit App Entry Point
This file serves as the main entry point for Streamlit Cloud deployment.

Usage:
    streamlit run streamlit_app.py

Or for Streamlit Cloud, point to this file as the entry point.
"""
import sys
from pathlib import Path

# Add app directory to path if needed
app_dir = Path(__file__).parent / "app"
if str(app_dir) not in sys.path:
    sys.path.insert(0, str(Path(__file__).parent))

# Import and run the dashboard - Streamlit will execute the file
import app.ui.dashboard

