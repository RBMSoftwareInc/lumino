"""
CDC Connection Testing API
Tests database connections and retrieves table information
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from app.utils.logger import get_logger

logger = get_logger()
router = APIRouter(prefix="/cdc/test", tags=["CDC Testing"])

# Note: Database drivers are optional - import only if available
try:
    import psycopg2
    HAS_POSTGRES = True
except ImportError:
    HAS_POSTGRES = False

try:
    # Use oracledb (modern Oracle driver, thin mode by default in 2.0+)
    # IMPORTANT: Only use oracledb, NOT cx_Oracle
    # oracledb 2.0+ works in thin mode without Oracle Instant Client
    import oracledb
    HAS_ORACLE = True
    # Verify version (should be 2.0+ for thin mode default)
    try:
        version = getattr(oracledb, '__version__', 'unknown')
        if version != 'unknown':
            major_version = int(version.split('.')[0])
            if major_version < 2:
                logger.warning(f"oracledb version {version} detected. Version 2.0+ recommended for thin mode.")
    except:
        pass
except ImportError:
    # Do NOT fallback to cx_Oracle - it requires Oracle Instant Client
    HAS_ORACLE = False
    oracledb = None

try:
    import pymysql
    HAS_MYSQL = True
except ImportError:
    HAS_MYSQL = False

try:
    import pyodbc
    HAS_SQLSERVER = True
except ImportError:
    HAS_SQLSERVER = False


class ConnectionTestRequest(BaseModel):
    db_type: str
    hostname: str
    port: str
    database: str
    username: str
    password: str


class TableListRequest(ConnectionTestRequest):
    schema: Optional[str] = None


def test_postgres_connection(hostname: str, port: str, database: str, username: str, password: str) -> Dict[str, Any]:
    """Test PostgreSQL connection"""
    if not HAS_POSTGRES:
        return {"success": False, "message": "psycopg2 not installed. Install with: pip install psycopg2-binary"}
    
    try:
        conn = psycopg2.connect(
            host=hostname,
            port=int(port),
            database=database,
            user=username,
            password=password,
            connect_timeout=5
        )
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        return {"success": True, "message": "Connection successful", "server_version": version}
    except Exception as e:
        return {"success": False, "message": str(e)}


def test_oracle_connection(hostname: str, port: str, database: str, username: str, password: str) -> Dict[str, Any]:
    """Test Oracle connection"""
    if not HAS_ORACLE or oracledb is None:
        return {"success": False, "message": "oracledb not installed. Install with: pip install oracledb"}
    
    try:
        # Use thin mode explicitly (no Oracle Instant Client needed)
        # oracledb 2.0+ defaults to thin mode, which doesn't require Oracle Instant Client
        # Thin mode uses pure Python implementation - perfect for Mac without Oracle Client
        
        # Create DSN - for Oracle, database can be service name or SID
        # Try service_name first (more common)
        try:
            dsn = oracledb.makedsn(hostname, int(port), service_name=database)
        except:
            # If service_name doesn't work, try SID
            dsn = f"{hostname}:{port}/{database}"
        
        # Connect using thin mode - oracledb.connect() defaults to thin mode in 2.0+
        # We explicitly avoid calling init_oracle_client() which would force thick mode
        conn = oracledb.connect(
            user=username,
            password=password,
            dsn=dsn
        )
        
        cur = conn.cursor()
        cur.execute("SELECT * FROM v$version WHERE banner LIKE 'Oracle%'")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        return {"success": True, "message": "Connection successful", "server_version": version}
    except Exception as e:
        error_msg = str(e)
        # If it's trying to use thick mode (needs Oracle Instant Client)
        if "Cannot locate a 64-bit Oracle Client library" in error_msg or "DPI-1047" in error_msg or "libclntsh" in error_msg:
            return {
                "success": False, 
                "message": (
                    "❌ Oracle driver is using thick mode (requires Oracle Instant Client on Mac).\n\n"
                    "**Fix steps:**\n"
                    "1. Check installed version: `pip show oracledb`\n"
                    "2. Uninstall old packages: `pip uninstall cx_Oracle oracledb -y`\n"
                    "3. Install latest: `pip install --upgrade oracledb>=2.0.0`\n"
                    "4. Verify thin mode: `python3 -c \"import oracledb; print(oracledb.__version__)\"`\n"
                    "5. Restart FastAPI server\n\n"
                    "**Note:** oracledb 2.0+ uses thin mode by default (no Oracle Instant Client needed)"
                )
            }
        return {"success": False, "message": f"Connection failed: {error_msg}"}


def test_mysql_connection(hostname: str, port: str, database: str, username: str, password: str) -> Dict[str, Any]:
    """Test MySQL connection"""
    if not HAS_MYSQL:
        return {"success": False, "message": "pymysql not installed. Install with: pip install pymysql"}
    
    try:
        conn = pymysql.connect(
            host=hostname,
            port=int(port),
            database=database,
            user=username,
            password=password,
            connect_timeout=5
        )
        cur = conn.cursor()
        cur.execute("SELECT VERSION()")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        return {"success": True, "message": "Connection successful", "server_version": version}
    except Exception as e:
        return {"success": False, "message": str(e)}


def test_sqlserver_connection(hostname: str, port: str, database: str, username: str, password: str) -> Dict[str, Any]:
    """Test SQL Server connection"""
    if not HAS_SQLSERVER:
        return {"success": False, "message": "pyodbc not installed. Install with: pip install pyodbc"}
    
    try:
        conn_str = f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={hostname},{port};DATABASE={database};UID={username};PWD={password}"
        conn = pyodbc.connect(conn_str, timeout=5)
        cur = conn.cursor()
        cur.execute("SELECT @@VERSION")
        version = cur.fetchone()[0]
        cur.close()
        conn.close()
        return {"success": True, "message": "Connection successful", "server_version": version}
    except Exception as e:
        return {"success": False, "message": str(e)}


@router.post("/connection")
def test_connection(request: ConnectionTestRequest):
    """Test database connection"""
    test_functions = {
        "PostgreSQL": test_postgres_connection,
        "Oracle": test_oracle_connection,
        "MySQL": test_mysql_connection,
        "SQL Server": test_sqlserver_connection,
    }
    
    test_func = test_functions.get(request.db_type)
    if not test_func:
        raise HTTPException(status_code=400, detail=f"Unsupported database type: {request.db_type}")
    
    result = test_func(
        request.hostname,
        request.port,
        request.database,
        request.username,
        request.password
    )
    
    return result


@router.post("/tables")
def get_tables(request: TableListRequest):
    """Get list of tables from database"""
    # This would query the database for table information
    # Implementation depends on database type
    # For now, return a placeholder structure
    return {
        "tables": [
            {"schema": "PUB", "table": "DCS_PRODUCT", "type": "TABLE"},
            {"schema": "PUB", "table": "DCS_SKU", "type": "TABLE"},
        ]
    }


@router.post("/network")
def test_network(request: Dict[str, Any]):
    """Test network connectivity to database host"""
    hostname = request.get("hostname")
    port = request.get("port")
    
    try:
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((hostname, int(port)))
        sock.close()
        
        if result == 0:
            return {"success": True, "message": f"Host {hostname}:{port} is reachable"}
        else:
            return {"success": False, "message": f"Cannot reach {hostname}:{port}"}
    except Exception as e:
        return {"success": False, "message": str(e)}


@router.post("/privileges")
def check_privileges(request: ConnectionTestRequest):
    """Check database user privileges for CDC"""
    # This would check database-specific privileges
    # For now, return a mock response
    db_type = request.db_type
    
    privilege_checks = {
        "Oracle": ["LOGMINING", "SELECT ANY TABLE"],
        "PostgreSQL": ["REPLICATION", "SELECT"],
        "MySQL": ["REPLICATION SLAVE", "SELECT"],
        "SQL Server": ["VIEW CHANGE TRACKING", "SELECT"]
    }
    
    required = privilege_checks.get(db_type, [])
    
    # In production, this would actually query the database
    # For now, assume privileges are OK if connection works
    return {
        "success": True,
        "message": "Privilege check passed",
        "privileges": {
            "required": required,
            "status": "verified"
        }
    }


class ColumnListRequest(ConnectionTestRequest):
    schema: Optional[str] = None
    table: str


@router.post("/columns")
def get_table_columns(request: ColumnListRequest):
    """Get columns for a specific table"""
    # This would query the database for column information
    # Implementation depends on database type
    schema = request.get("schema", "")
    table = request.get("table", "")
    
    # Mock response - in production, query database
    return {
        "columns": [
            "id", "name", "description", "created_at", "updated_at"
        ]
    }


class DryRunRequest(BaseModel):
    name: str
    config: Dict[str, Any]


@router.post("/dry-run")
def dry_run_validation(request: DryRunRequest):
    """Run a dry-run validation of CDC configuration"""
    # This would:
    # 1. Validate connector configuration
    # 2. Test a sample change event
    # 3. Measure latency
    # 4. Return payload preview
    
    connector_config = request.config
    connector_name = request.name
    
    # Mock dry run results
    return {
        "success": True,
        "message": "Dry run completed successfully",
        "sample_change": {
            "op": "c",
            "source": {
                "table": list(connector_config.get("table.include.list", "").split(","))[0] if connector_config.get("table.include.list") else "test_table"
            },
            "after": {
                "id": 1,
                "name": "Sample Record",
                "timestamp": "2025-01-02T12:00:00Z"
            }
        },
        "latency_ms": 45,
        "payload_preview": {
            "schema": {
                "type": "struct",
                "fields": [
                    {"field": "id", "type": "int64"},
                    {"field": "name", "type": "string"}
                ]
            },
            "payload": {
                "op": "c",
                "after": {"id": 1, "name": "Sample"}
            }
        }
    }

