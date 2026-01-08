import yaml
import os
from typing import Dict, Any

def load_config(env: str = None) -> Dict[str, Any]:
    """
    Load configuration from YAML file or environment variables.
    Environment variable takes precedence.
    """
    # Get environment from env var or default to dev
    if env is None:
        env = os.getenv("LUMINO_ENV", "dev")
    
    config_path = f"app/config/{env}.yml"
    
    # Load base config from YAML if file exists
    config = {}
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            config = yaml.safe_load(f) or {}
    
    # Override with environment variables if present
    # Kafka config
    if os.getenv("KAFKA_BOOTSTRAP_SERVERS"):
        if "kafka" not in config:
            config["kafka"] = {}
        config["kafka"]["bootstrap_servers"] = os.getenv("KAFKA_BOOTSTRAP_SERVERS")
    
    # GX config
    if os.getenv("GX_SUITE_NAME"):
        if "gx" not in config:
            config["gx"] = {}
        config["gx"]["suite_name"] = os.getenv("GX_SUITE_NAME")
    
    # API URL for Streamlit (can be set via env var)
    if "api" not in config:
        config["api"] = {}
    config["api"]["base_url"] = os.getenv("API_BASE_URL", "http://localhost:8000")
    
    return config

def validate_gx_config(cfg):
    """Validate that required GX config keys are present"""
    required = ["suite_name"]
    gx_config = cfg.get("gx", {})
    missing = [k for k in required if k not in gx_config]
    if missing:
        raise ValueError(f"Missing GX config keys: {missing}")
    return True
