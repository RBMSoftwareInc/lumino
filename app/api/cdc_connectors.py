"""
CDC Connector Management API
Proxies requests to Kafka Connect REST API for Debezium connector management
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, List, Optional
import requests
from app.utils.logger import get_logger
from app.utils.config_loader import load_config

logger = get_logger()
config = load_config()

router = APIRouter(prefix="/cdc/connectors", tags=["CDC Connectors"])

# Kafka Connect REST API base URL
KAFKA_CONNECT_URL = config.get("kafka_connect", {}).get("url", "http://localhost:8083")


class ConnectorConfig(BaseModel):
    """Connector configuration model"""
    connector_class: str = Field(..., alias="connector.class")
    tasks_max: str = Field("1", alias="tasks.max")
    
    # Database connection
    database_hostname: str = Field(..., alias="database.hostname")
    database_port: str = Field(..., alias="database.port")
    database_user: str = Field(..., alias="database.user")
    database_password: str = Field(..., alias="database.password")
    database_dbname: Optional[str] = Field(None, alias="database.dbname")
    database_server_name: str = Field(..., alias="database.server.name")
    
    # Oracle-specific
    log_mining_strategy: Optional[str] = Field(None, alias="log.mining.strategy")
    log_mining_username: Optional[str] = Field(None, alias="log.mining.username")
    
    # PostgreSQL-specific
    plugin_name: Optional[str] = Field(None, alias="plugin.name")
    slot_name: Optional[str] = Field(None, alias="slot.name")
    
    # MySQL-specific
    server_id: Optional[str] = Field(None, alias="database.server.id")
    
    # SQL Server-specific
    database_names: Optional[str] = Field(None, alias="database.names")
    
    # Common settings
    snapshot_mode: str = Field("initial", alias="snapshot.mode")
    schema_include_list: Optional[str] = Field(None, alias="schema.include.list")
    table_include_list: Optional[str] = Field(None, alias="table.include.list")
    topic_prefix: str = Field(..., alias="topic.prefix")
    
    # Schema history
    schema_history_internal_kafka_bootstrap_servers: str = Field(
        ..., alias="schema.history.internal.kafka.bootstrap.servers"
    )
    schema_history_internal_kafka_topic: str = Field(
        ..., alias="schema.history.internal.kafka.topic"
    )
    schema_history_internal_store_only_captured_tables_ddl: Optional[str] = Field(
        "true", alias="schema.history.internal.store.only.captured.tables.ddl"
    )
    schema_history_internal_store_only_captured_databases_ddl: Optional[str] = Field(
        "true", alias="schema.history.internal.store.only.captured.databases.ddl"
    )
    
    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True
    )


class ConnectorCreateRequest(BaseModel):
    name: str
    config: Dict[str, Any]


def _make_kafka_connect_request(
    method: str, endpoint: str, data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """Make a request to Kafka Connect REST API"""
    url = f"{KAFKA_CONNECT_URL}{endpoint}"
    
    try:
        if method == "GET":
            response = requests.get(url, timeout=10)
        elif method == "POST":
            response = requests.post(url, json=data, timeout=30)
        elif method == "DELETE":
            response = requests.delete(url, timeout=10)
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported method: {method}")
        
        response.raise_for_status()
        
        if response.content:
            return response.json()
        return {}
        
    except requests.exceptions.ConnectionError:
        logger.error(f"Could not connect to Kafka Connect at {KAFKA_CONNECT_URL}")
        raise HTTPException(
            status_code=503,
            detail=f"Kafka Connect service unavailable at {KAFKA_CONNECT_URL}"
        )
    except requests.exceptions.HTTPError as e:
        error_detail = "Unknown error"
        try:
            error_detail = response.json()
        except:
            error_detail = response.text
        
        logger.error(f"Kafka Connect API error: {e}, Detail: {error_detail}")
        raise HTTPException(
            status_code=response.status_code,
            detail=f"Kafka Connect API error: {error_detail}"
        )
    except Exception as e:
        logger.error(f"Unexpected error calling Kafka Connect: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
def list_connectors():
    """List all connectors"""
    return _make_kafka_connect_request("GET", "/connectors")


@router.get("/{connector_name}")
def get_connector(connector_name: str):
    """Get connector configuration"""
    return _make_kafka_connect_request("GET", f"/connectors/{connector_name}")


@router.get("/{connector_name}/status")
def get_connector_status(connector_name: str):
    """Get connector status"""
    return _make_kafka_connect_request("GET", f"/connectors/{connector_name}/status")


@router.post("/")
def create_connector(request: ConnectorCreateRequest):
    """Create a new connector"""
    payload = {
        "name": request.name,
        "config": request.config
    }
    return _make_kafka_connect_request("POST", "/connectors", payload)


@router.delete("/{connector_name}")
def delete_connector(connector_name: str):
    """Delete a connector"""
    return _make_kafka_connect_request("DELETE", f"/connectors/{connector_name}")


@router.put("/{connector_name}/pause")
def pause_connector(connector_name: str):
    """Pause a connector"""
    return _make_kafka_connect_request("PUT", f"/connectors/{connector_name}/pause")


@router.put("/{connector_name}/resume")
def resume_connector(connector_name: str):
    """Resume a connector"""
    return _make_kafka_connect_request("PUT", f"/connectors/{connector_name}/resume")


@router.get("/{connector_name}/tasks")
def get_connector_tasks(connector_name: str):
    """Get connector tasks"""
    return _make_kafka_connect_request("GET", f"/connectors/{connector_name}/tasks")

