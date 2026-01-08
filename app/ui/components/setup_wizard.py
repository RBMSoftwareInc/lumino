"""
CDC Setup Wizard Component
Comprehensive first-time setup wizard for configuring CDC pipelines
Follows production-grade setup flow with validation and dry-run
"""
import streamlit as st
import requests
from typing import Dict, Any, List, Optional
import time
import json

# Database connector classes
CONNECTOR_CLASSES = {
    "Oracle": "io.debezium.connector.oracle.OracleConnector",
    "PostgreSQL": "io.debezium.connector.postgresql.PostgresConnector",
    "MySQL": "io.debezium.connector.mysql.MySqlConnector",
    "SQL Server": "io.debezium.connector.sqlserver.SqlServerConnector",
}

# Default ports
DEFAULT_PORTS = {
    "Oracle": "1521",
    "PostgreSQL": "5432",
    "MySQL": "3306",
    "SQL Server": "1433",
}

# Log mining strategies (Oracle)
LOG_MINING_STRATEGIES = [
    "redo_log_catalog",
    "redo_log_online_catalog",
    "redo_log_file",
]

# Plugin names (PostgreSQL)
POSTGRES_PLUGINS = [
    "pgoutput",
    "decoderbufs",
    "wal2json",
]

# Snapshot modes per Debezium documentation
# Oracle: https://debezium.io/documentation/reference/stable/connectors/oracle.html#oracle-property-snapshot-mode
# PostgreSQL: https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-snapshot-mode
# MySQL: https://debezium.io/documentation/reference/stable/connectors/mysql.html#mysql-property-snapshot-mode
# SQL Server: https://debezium.io/documentation/reference/stable/connectors/sqlserver.html#sqlserver-property-snapshot-mode
SNAPSHOT_MODES = {
    "Oracle": [
        # Valid values per Kafka Connect API validation (as returned in error messages)
        "initial",              # Take snapshot then start streaming (most common, recommended)
        "always",               # Always take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "when_needed",          # Take snapshot when needed
        "configuration_based",  # Based on connector configuration
        "custom",               # Custom snapshot mode
        "no_data",              # Schema only, no data
        "recovery",             # Recovery snapshot mode
    ],
    "PostgreSQL": [
        "initial",              # Take snapshot then start streaming (most common)
        "always",               # Always take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "never",                # Never take snapshot
        "exported",             # Use exported snapshot
        "custom",               # Custom snapshot mode
    ],
    "MySQL": [
        "initial",              # Take snapshot then start streaming (most common)
        "when_needed",          # Take snapshot when needed
        "never",                # Never take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "schema_only",          # Schema only, no data
        "schema_only_recovery", # Schema only recovery snapshot
    ],
    "SQL Server": [
        "initial",              # Take snapshot then start streaming (most common)
        "always",               # Always take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "schema_only",          # Schema only, no data
        "never",                # Never take snapshot
        "when_needed",          # Take snapshot when needed
        "configuration_based",  # Based on connector configuration
    ],
}

# Change capture methods
CAPTURE_METHODS = {
    "Debezium (Kafka)": {
        "description": "Industry-standard CDC via Debezium and Kafka",
        "recommended": True
    },
    "Native CDC": {
        "description": "Database-native change capture (if supported)",
        "recommended": False
    },
    "Log-based": {
        "description": "Transaction log-based capture",
        "recommended": False
    },
    "Trigger-based": {
        "description": "Database trigger-based capture (fallback)",
        "recommended": False
    }
}


def test_database_connection(
    base_url: str,
    db_type: str,
    hostname: str,
    port: str,
    database: str,
    username: str,
    password: str
) -> Dict[str, Any]:
    """Test database connection via API"""
    try:
        test_payload = {
            "db_type": db_type,
            "hostname": hostname,
            "port": port,
            "database": database,
            "username": username,
            "password": password
        }
        
        response = requests.post(
            f"{base_url}/cdc/test/connection",
            json=test_payload,
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "success": False,
                "message": f"API error: {response.status_code} - {response.text}"
            }
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "message": "Cannot connect to API. Ensure the API server is running."
        }
    except Exception as e:
        return {
            "success": False,
            "message": str(e)
        }


def validate_network_connectivity(base_url: str, hostname: str, port: str) -> Dict[str, Any]:
    """Validate network connectivity to database host"""
    try:
        # This would ping or test network connectivity
        # For now, simulate network test
        response = requests.post(
            f"{base_url}/cdc/test/network",
            json={"hostname": hostname, "port": port},
            timeout=5
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"success": False, "message": "Network test failed"}
    except Exception as e:
        return {"success": False, "message": str(e)}


def check_database_privileges(
    base_url: str,
    db_type: str,
    hostname: str,
    port: str,
    database: str,
    username: str,
    password: str
) -> Dict[str, Any]:
    """Check if database user has required CDC privileges"""
    try:
        payload = {
            "db_type": db_type,
            "hostname": hostname,
            "port": port,
            "database": database,
            "username": username,
            "password": password
        }
        
        response = requests.post(
            f"{base_url}/cdc/test/privileges",
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"success": False, "message": "Privilege check failed"}
    except Exception as e:
        return {"success": False, "message": str(e)}


def get_available_tables(
    base_url: str,
    db_type: str,
    hostname: str,
    port: str,
    database: str,
    username: str,
    password: str,
    schema: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Get list of available tables from database via API"""
    try:
        table_payload = {
            "db_type": db_type,
            "hostname": hostname,
            "port": port,
            "database": database,
            "username": username,
            "password": password,
            "schema": schema
        }
        
        response = requests.post(
            f"{base_url}/cdc/test/tables",
            json=table_payload,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get("tables", [])
        else:
            return []
    except Exception as e:
        return []


def get_table_columns(
    base_url: str,
    db_type: str,
    schema: str,
    table: str,
    connection_data: Dict[str, Any]
) -> List[str]:
    """Get columns for a specific table"""
    try:
        payload = {
            "db_type": db_type,
            "hostname": connection_data.get('hostname'),
            "port": connection_data.get('port'),
            "database": connection_data.get('database'),
            "username": connection_data.get('username'),
            "password": connection_data.get('password'),
            "schema": schema,
            "table": table
        }
        
        response = requests.post(
            f"{base_url}/cdc/test/columns",
            json=payload,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            return result.get("columns", [])
        else:
            return []
    except Exception as e:
        return []


def run_dry_run(
    base_url: str,
    connector_name: str,
    connector_config: Dict[str, Any]
) -> Dict[str, Any]:
    """Run a dry-run validation of the CDC setup"""
    try:
        payload = {
            "name": connector_name,
            "config": connector_config
        }
        
        response = requests.post(
            f"{base_url}/cdc/test/dry-run",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"success": False, "message": f"Dry run failed: {response.text}"}
    except Exception as e:
        return {"success": False, "message": str(e)}


def render_setup_wizard(base_url: str):
    """Main setup wizard renderer - comprehensive production setup flow"""
    
    # Note: Page title is set in dashboard.py before calling this function
    # The page title should be "RBM Lumino" as set in the dashboard
    
    # Validate base_url
    if not base_url:
        st.error("⚠️ Base URL is required but not provided.")
        st.info("Please configure the API base URL in your settings.")
        return
    
    # Initialize setup state
    if 'setup_complete' not in st.session_state:
        st.session_state.setup_complete = False
    if 'setup_step' not in st.session_state:
        st.session_state.setup_step = 1
    if 'setup_data' not in st.session_state:
        st.session_state.setup_data = {}
    
    # If setup is complete, don't show wizard
    if st.session_state.setup_complete:
        return
    
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Roboto:wght@300;400;500;700&display=swap');
    @import url('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css');
    
    /* Hide sidebar completely */
    section[data-testid="stSidebar"] {
        display: none !important;
        width: 0 !important;
    }
    
    /* Hide header menu */
    header[data-testid="stHeader"] {
        display: none !important;
    }
    
    /* Setup Wizard Header - Fixed at top */
    .wizard-header {
        background: linear-gradient(180deg, #ffffff 0%, #f8f9fa 100%);
        border-bottom: 2px solid #e9ecef;
        padding: 1.5rem 4rem;
        margin: -2rem -4rem 2rem -4rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
        position: sticky;
        top: 0;
        z-index: 100;
    }
    
    .wizard-header-content {
        max-width: 1400px;
        margin: 0 auto;
        display: flex;
        align-items: center;
        gap: 1rem;
        flex-wrap: wrap;
    }
    
    .wizard-logo-title {
        display: flex;
        align-items: center;
        gap: 1rem;
        flex: 1;
    }
    
    .wizard-logo {
        height: 40px;
        width: auto;
    }
    
    .wizard-title {
        margin: 0;
        color: #2c3e50;
        font-weight: 700;
        font-size: 2em;
        letter-spacing: -0.5px;
    }
    
    .wizard-subtitle {
        margin: 0;
        color: #495057;
        font-weight: 600;
        font-size: 1.2em;
        letter-spacing: -0.3px;
    }
    
    /* Force full page width - override ALL Streamlit defaults */
    .main {
        flex: 1 1 100% !important;
        width: 100% !important;
        max-width: 100% !important;
        background: linear-gradient(180deg, #f8f9fa 0%, #ffffff 100%);
    }
    
    .main .block-container {
        padding-top: 1rem !important;
        padding-left: 4rem !important;
        padding-right: 4rem !important;
        padding-bottom: 4rem !important;
        max-width: 1400px !important;
        width: 100% !important;
        margin: 0 auto !important;
    }
    
    /* Remove Streamlit's default max-width */
    .stApp > div {
        max-width: 100% !important;
        width: 100% !important;
    }
    
    /* Professional typography */
    * {
        font-family: 'Inter', 'Roboto', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    }
    
    /* Full width for all elements */
    .element-container {
        max-width: 100% !important;
        width: 100% !important;
    }
    
    /* Make columns use full available width */
    .stColumn {
        width: 100% !important;
    }
    
    /* Ensure form elements span full width */
    div[data-testid="column"] {
        width: 100% !important;
    }
    
    /* Force full width on all containers */
    div[class*="block-container"] {
        max-width: 100% !important;
        width: 100% !important;
    }
    
    /* Step indicator - elegant design */
    .step-indicator {
        display: flex;
        justify-content: space-between;
        margin-bottom: 3rem;
        gap: 0.5rem;
        padding: 0;
        background: #ffffff;
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
    }
    .step {
        flex: 1;
        text-align: center;
        padding: 1rem 0.8rem;
        border-radius: 8px;
        background: #f5f7fa;
        font-size: 0.9em;
        color: #8e9aaf;
        border: 2px solid #e9ecef;
        transition: all 0.3s ease;
        font-weight: 500;
        position: relative;
    }
    .step.active {
        background: linear-gradient(135deg, #a8b2c1 0%, #8e9aaf 100%);
        color: white;
        font-weight: 600;
        border: 2px solid #8e9aaf;
        box-shadow: 0 4px 12px rgba(142, 154, 175, 0.3);
        transform: translateY(-2px);
    }
    .step.completed {
        background: linear-gradient(135deg, #6c7a89 0%, #5a6878 100%);
        color: white;
        border: 2px solid #6c7a89;
    }
    .step:before {
        content: '✓';
        margin-right: 0.5rem;
        font-weight: bold;
        opacity: 0;
        transition: opacity 0.3s ease;
    }
    .step.completed:before {
        opacity: 1;
    }
    .step.active:before {
        content: '';
    }
    
    /* Validation boxes - elegant design */
    .validation-box {
        padding: 1.4rem;
        border-radius: 8px;
        margin: 1rem 0;
        border-left: 4px solid;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
        font-size: 0.95em;
        line-height: 1.6;
    }
    .validation-success {
        background: linear-gradient(135deg, #f0f9f4 0%, #e8f5e9 100%);
        border-left-color: #4caf50;
        color: #1b5e20;
    }
    .validation-error {
        background: linear-gradient(135deg, #fef2f2 0%, #ffebee 100%);
        border-left-color: #f44336;
        color: #b71c1c;
    }
    .validation-warning {
        background: linear-gradient(135deg, #fffbf0 0%, #fff8e1 100%);
        border-left-color: #ff9800;
        color: #e65100;
    }
    
    /* Professional headings */
    h1 {
        color: #2c3e50 !important;
        font-weight: 700 !important;
        margin-bottom: 0.5rem !important;
        letter-spacing: -0.5px;
    }
    
    h2 {
        color: #495057 !important;
        font-weight: 600 !important;
        letter-spacing: -0.3px;
    }
    
    h3 {
        color: #495057 !important;
        font-weight: 600 !important;
        margin-top: 2rem !important;
        letter-spacing: -0.2px;
    }
    
    /* Info boxes */
    .stInfo {
        background: linear-gradient(135deg, #f8f9fa 0%, #e9ecef 100%);
        border-left: 4px solid #a8b2c1;
        border-radius: 8px;
        padding: 1rem !important;
    }
    
    /* Buttons - elegant silver/light theme */
    .stButton > button {
        background: linear-gradient(135deg, #a8b2c1 0%, #8e9aaf 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.65rem 1.8rem;
        font-weight: 600;
        font-size: 0.95em;
        transition: all 0.3s ease;
        box-shadow: 0 2px 6px rgba(142, 154, 175, 0.2);
        letter-spacing: 0.3px;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #8e9aaf 0%, #7a8799 100%);
        box-shadow: 0 4px 12px rgba(142, 154, 175, 0.35);
        transform: translateY(-1px);
    }
    
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #7a8799 0%, #6c7a89 100%);
        color: white;
        box-shadow: 0 3px 10px rgba(108, 122, 137, 0.3);
    }
    
    .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #6c7a89 0%, #5a6878 100%);
        box-shadow: 0 5px 15px rgba(108, 122, 137, 0.4);
        transform: translateY(-2px);
    }
    
    /* Form elements - elegant styling */
    .stSelectbox label, .stTextInput label, .stNumberInput label {
        color: #495057;
        font-weight: 600;
        font-size: 0.9em;
        margin-bottom: 0.5rem;
        letter-spacing: 0.2px;
    }
    
    .stTextInput > div > div > input, .stSelectbox > div > div > select {
        border: 2px solid #e9ecef;
        border-radius: 8px;
        padding: 0.65rem 1rem;
        font-size: 0.95em;
        transition: all 0.3s ease;
    }
    
    .stTextInput > div > div > input:focus, .stSelectbox > div > div > select:focus {
        border-color: #a8b2c1;
        box-shadow: 0 0 0 3px rgba(168, 178, 193, 0.1);
    }
    
    /* Section dividers */
    hr {
        border: none;
        border-top: 2px solid #e9ecef;
        margin: 2.5rem 0;
        border-radius: 2px;
    }
    
    /* Footer styling */
    .footer {
        margin-top: 4rem;
        padding-top: 2rem;
        border-top: 2px solid #e9ecef;
        text-align: center;
        color: #8e9aaf;
        font-size: 0.85em;
        background: linear-gradient(180deg, #ffffff 0%, #f8f9fa 100%);
        padding: 2rem;
        border-radius: 12px;
    }
    
    .footer a {
        color: #6c7a89;
        text-decoration: none;
        transition: color 0.3s ease;
    }
    
    .footer a:hover {
        color: #5a6878;
        text-decoration: underline;
    }
    </style>
    """, unsafe_allow_html=True)
    
    # Setup Wizard Header - Logo + Title at top
    st.markdown("""
    <div class="wizard-header">
        <div class="wizard-header-content">
            <div class="wizard-logo-title">
                <img src="https://rbmsoft.com/wp-content/uploads/2024/03/rbm-logo.svg" 
                     alt="RBM Software Logo" 
                     class="wizard-logo">
                <h1 class="wizard-title">RBM Lumino</h1>
            </div>
            <div style="flex: 0 0 auto; text-align: right;">
                <h2 class="wizard-subtitle">🔌 Product Setup Wizard</h2>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Description
    st.markdown("<p style='color:#6c757d;font-size:1.1em;margin-bottom:2rem;text-align: center;'>Configure your Change Data Capture pipeline step by step</p>", unsafe_allow_html=True)
    
    # Step indicator - updated with 6 steps including Signal Store
    steps = ["Data Source", "Capture Method", "Stream Setup", "Tables & Events", "Signal Store", "Validation"]
    step_icons = ["<i class='fas fa-database'></i>", "<i class='fas fa-exchange-alt'></i>", "<i class='fas fa-stream'></i>", 
                  "<i class='fas fa-table'></i>", "<i class='fas fa-store'></i>", "<i class='fas fa-check-circle'></i>"]
    step_html = "<div class='step-indicator'>"
    for i, (step_name, icon) in enumerate(zip(steps, step_icons), 1):
        step_class = "active" if i == st.session_state.setup_step else ("completed" if i < st.session_state.setup_step else "")
        step_html += f"<div class='step {step_class}'>{icon} {i}. {step_name}</div>"
    step_html += "</div>"
    st.markdown(step_html, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # ========== STEP 1: DATA SOURCE CONNECTION ==========
    if st.session_state.setup_step == 1:
        st.markdown("### Step 1: Data Source Connection (CDC)")
        st.info("🔒 **VPN Note**: If your database is behind a VPN, ensure VPN is connected before proceeding. The connection test will validate network access.")
        
        col1, col2 = st.columns([1, 1], gap="large")
        
        with col1:
            db_type = st.selectbox(
                "Database Type *",
                options=list(CONNECTOR_CLASSES.keys()),
                index=0,
                help="Select your database type"
            )
            hostname = st.text_input(
                "Database Hostname *",
                placeholder="10.0.0.79 or your-aws-rds-endpoint.rds.amazonaws.com",
                help="Database hostname or IP address"
            )
            port = st.text_input(
                "Database Port *",
                value=DEFAULT_PORTS.get(db_type, ""),
                help="Database port number"
            )
        
        with col2:
            database = st.text_input(
                "Database Name *",
                placeholder="RHWDEV or database name",
                help="Database name, service name (Oracle), or SID"
            )
            username = st.text_input(
                "Database Username *",
                placeholder="cdc_user",
                help="Database user with CDC privileges"
            )
            password = st.text_input(
                "Database Password *",
                type="password",
                help="Database user password"
            )
        
        # Database-specific fields
        if db_type == "Oracle":
            col3, col4 = st.columns([1, 1], gap="large")
            with col3:
                log_mining_strategy = st.selectbox(
                    "Log Mining Strategy *",
                    options=LOG_MINING_STRATEGIES,
                    index=0,
                    help="Strategy for reading Oracle redo logs"
                )
            with col4:
                log_mining_username = st.text_input(
                    "Log Mining Username",
                    placeholder="CDC_USER",
                    help="Optional: Different user for log mining"
                )
            st.session_state.setup_data['log_mining_strategy'] = log_mining_strategy
            st.session_state.setup_data['log_mining_username'] = log_mining_username
        
        if db_type == "PostgreSQL":
            plugin_name = st.selectbox(
                "Logical Replication Plugin *",
                options=POSTGRES_PLUGINS,
                index=0,
                help="PostgreSQL logical replication plugin"
            )
            st.session_state.setup_data['plugin_name'] = plugin_name
        
        st.session_state.setup_data.update({
            'db_type': db_type,
            'hostname': hostname,
            'port': port,
            'database': database,
            'username': username,
            'password': password
        })
        
        # Validation section
        st.markdown("#### 🔍 Connection Validation")
        
        col_test1, col_test2, col_test3 = st.columns([1, 1, 1], gap="medium")
        
        connection_validated = st.session_state.setup_data.get('connection_validated', False)
        network_validated = st.session_state.setup_data.get('network_validated', False)
        privileges_validated = st.session_state.setup_data.get('privileges_validated', False)
        
        with col_test1:
            if st.button("🔌 Test Connection", use_container_width=True):
                if all([hostname, port, database, username, password]):
                    with st.spinner("Testing database connection..."):
                        test_result = test_database_connection(
                            base_url, db_type, hostname, port, database, username, password
                        )
                        st.session_state.setup_data['connection_test'] = test_result
                        st.session_state.setup_data['connection_validated'] = test_result.get('success', False)
                        st.rerun()
                else:
                    st.error("Please fill in all connection fields first")
        
        with col_test2:
            if st.button("🌐 Validate Network", use_container_width=True):
                if hostname and port:
                    with st.spinner("Validating network connectivity..."):
                        network_result = validate_network_connectivity(base_url, hostname, port)
                        st.session_state.setup_data['network_test'] = network_result
                        st.session_state.setup_data['network_validated'] = network_result.get('success', False)
                        st.rerun()
                else:
                    st.error("Please enter hostname and port first")
        
        with col_test3:
            if st.button("🔐 Check Privileges", use_container_width=True):
                if all([hostname, port, database, username, password]):
                    with st.spinner("Checking database privileges..."):
                        priv_result = check_database_privileges(
                            base_url, db_type, hostname, port, database, username, password
                        )
                        st.session_state.setup_data['privileges_test'] = priv_result
                        st.session_state.setup_data['privileges_validated'] = priv_result.get('success', False)
                        st.rerun()
                else:
                    st.error("Please fill in all connection fields first")
        
        # Display validation results
        if 'connection_test' in st.session_state.setup_data:
            result = st.session_state.setup_data['connection_test']
            if result.get('success'):
                st.markdown(f"""
                <div class="validation-box validation-success">
                    <strong>✅ Connection Test:</strong> {result.get('message', 'Success')}<br>
                    <small>Server Version: {result.get('server_version', 'N/A')}</small>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="validation-box validation-error">
                    <strong>❌ Connection Test Failed:</strong> {result.get('message', 'Unknown error')}
                </div>
                """, unsafe_allow_html=True)
        
        if 'network_test' in st.session_state.setup_data:
            result = st.session_state.setup_data['network_test']
            if result.get('success'):
                st.markdown(f"""
                <div class="validation-box validation-success">
                    <strong>✅ Network Validation:</strong> Host {hostname}:{port} is reachable
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="validation-box validation-error">
                    <strong>❌ Network Validation Failed:</strong> {result.get('message', 'Cannot reach host')}<br>
                    <small>💡 Tip: Verify VPN connection is active for AWS-hosted databases</small>
                </div>
                """, unsafe_allow_html=True)
        
        if 'privileges_test' in st.session_state.setup_data:
            result = st.session_state.setup_data['privileges_test']
            if result.get('success'):
                privileges = result.get('privileges', {})
                st.markdown(f"""
                <div class="validation-box validation-success">
                    <strong>✅ Privilege Check:</strong> User has required CDC privileges<br>
                    <small>Details: {json.dumps(privileges, indent=2) if privileges else 'All checks passed'}</small>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="validation-box validation-warning">
                    <strong>⚠️ Privilege Check:</strong> {result.get('message', 'Some privileges may be missing')}<br>
                    <small>Required: LOGMINING (Oracle), REPLICATION (PostgreSQL/MySQL), CDC (SQL Server)</small>
                </div>
                """, unsafe_allow_html=True)
        
        # Navigation
        col_btn1, col_btn2 = st.columns([1, 4])
        with col_btn2:
            if st.button("Next: Capture Method →", type="primary", use_container_width=True):
                if all([hostname, port, database, username, password]):
                    if connection_validated:
                        st.session_state.setup_step = 2
                        st.rerun()
                    else:
                        st.warning("⚠️ Please test the connection before proceeding")
                else:
                    st.error("Please fill in all required fields")
    
    # ========== STEP 2: CHANGE CAPTURE METHOD ==========
    elif st.session_state.setup_step == 2:
        st.markdown("### Step 2: Change Capture Method")
        st.info("Select the method for capturing database changes")
        
        capture_method = st.radio(
            "Capture Method *",
            options=list(CAPTURE_METHODS.keys()),
            help="Choose how to capture database changes"
        )
        
        method_info = CAPTURE_METHODS[capture_method]
        
        st.markdown(f"""
        <div class="validation-box {'validation-success' if method_info['recommended'] else 'validation-warning'}">
            <strong>{capture_method}</strong><br>
            {method_info['description']}<br>
            {'✅ Recommended for production' if method_info['recommended'] else '⚠️ Use only if Debezium is not available'}
        </div>
        """, unsafe_allow_html=True)
        
        st.session_state.setup_data['capture_method'] = capture_method
        
        # Additional configuration based on method
        if capture_method == "Debezium (Kafka)":
            st.markdown("#### Debezium Configuration")
            db_type = st.session_state.setup_data.get('db_type', 'Oracle')
            # Get database-specific snapshot modes
            available_modes = SNAPSHOT_MODES.get(db_type, SNAPSHOT_MODES["Oracle"])
            snapshot_mode = st.selectbox(
                "Snapshot Mode *",
                options=available_modes,
                index=0,
                help=f"When to take initial snapshot. Available modes for {db_type}: {', '.join(available_modes)}"
            )
            st.session_state.setup_data['snapshot_mode'] = snapshot_mode
        
        elif capture_method == "Native CDC":
            st.info("Native CDC uses database-specific change capture features. Configuration will be database-dependent.")
        
        elif capture_method == "Trigger-based":
            st.warning("⚠️ Trigger-based capture may impact database performance. Use only as fallback.")
            trigger_schema = st.text_input(
                "Trigger Schema",
                placeholder="cdc_triggers",
                help="Schema where CDC triggers will be created"
            )
            st.session_state.setup_data['trigger_schema'] = trigger_schema
        
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
        with col_btn1:
            if st.button("← Back", use_container_width=True):
                st.session_state.setup_step = 1
                st.rerun()
        with col_btn2:
            if st.button("Next: Kafka Setup →", type="primary", use_container_width=True):
                st.session_state.setup_step = 3
                st.rerun()
    
    # ========== STEP 3: STREAM SETUP (Kafka/Redpanda/Custom) ==========
    elif st.session_state.setup_step == 3:
        st.markdown("### Step 3: Stream Setup")
        st.info("Configure your stream platform (Kafka, Redpanda, or Custom)")
        
        # Stream platform selection
        stream_platform = st.radio(
            "Stream Platform *",
            options=["Apache Kafka", "Redpanda", "Custom"],
            help="Select the stream platform for CDC events",
            horizontal=True
        )
        st.session_state.setup_data['stream_platform'] = stream_platform
        
        col1, col2 = st.columns([1, 1], gap="large")
        
        with col1:
            if stream_platform == "Custom":
                stream_connect_url = st.text_input(
                    "Stream Connect REST API URL *",
                    placeholder="http://localhost:8083",
                    help="URL of your custom stream platform Connect REST API"
                )
                stream_bootstrap_servers = st.text_input(
                    "Stream Bootstrap Servers *",
                    placeholder="localhost:9092",
                    help="Stream broker addresses (comma-separated for cluster)"
                )
            else:
                # For Kafka and Redpanda, use standard naming
                platform_name = "Kafka" if stream_platform == "Apache Kafka" else "Redpanda"
                stream_connect_url = st.text_input(
                    f"{platform_name} Connect REST API URL *",
                    value="http://localhost:8083" if stream_platform == "Apache Kafka" else "http://localhost:8083",
                    help=f"URL of your {platform_name} Connect REST API"
                )
                stream_bootstrap_servers = st.text_input(
                    f"{platform_name} Bootstrap Servers *",
                    value="localhost:9092" if stream_platform == "Apache Kafka" else "localhost:9093",
                    help=f"{platform_name} broker addresses (comma-separated for cluster)"
                )
            
            topic_prefix = st.text_input(
                "Topic Prefix *",
                placeholder="rh-79",
                help="Prefix for all topics created by this connector"
            )
        
        with col2:
            schema_history_topic = st.text_input(
                "Schema History Topic *",
                placeholder="rh-79-cdc-history",
                help="Topic for storing schema change history"
            )
            topic_replication_factor = st.number_input(
                "Topic Replication Factor",
                min_value=1,
                max_value=10,
                value=3,
                help="Number of replicas for topics (for high availability)"
            )
            topic_partitions = st.number_input(
                "Default Topic Partitions",
                min_value=1,
                max_value=100,
                value=6,
                help="Number of partitions per topic (affects parallelism)"
            )
        
        st.markdown("#### Topic Retention & Cleanup")
        col3, col4 = st.columns(2)
        with col3:
            retention_hours = st.number_input(
                "Retention Period (hours)",
                min_value=1,
                max_value=8760,
                value=168,
                help="How long to keep messages (default: 7 days)"
            )
        with col4:
            cleanup_policy = st.selectbox(
                "Cleanup Policy",
                options=["delete", "compact"],
                index=0,
                help="Topic cleanup policy: delete (time-based) or compact (key-based)"
            )
        
        # Store with platform-agnostic naming
        st.session_state.setup_data.update({
            'stream_platform': stream_platform,
            'kafka_connect_url': stream_connect_url,  # Keep for backward compatibility
            'kafka_bootstrap_servers': stream_bootstrap_servers,  # Keep for backward compatibility
            'stream_connect_url': stream_connect_url,
            'stream_bootstrap_servers': stream_bootstrap_servers,
            'topic_prefix': topic_prefix,
            'schema_history_topic': schema_history_topic,
            'topic_replication_factor': topic_replication_factor,
            'topic_partitions': topic_partitions,
            'retention_hours': retention_hours,
            'cleanup_policy': cleanup_policy
        })
        
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
        with col_btn1:
            if st.button("← Back", use_container_width=True):
                st.session_state.setup_step = 2
                st.rerun()
        with col_btn2:
            if st.button("Next: Tables & Events →", type="primary", use_container_width=True):
                if all([stream_connect_url, stream_bootstrap_servers, topic_prefix, schema_history_topic]):
                    st.session_state.setup_step = 4
                    st.rerun()
                else:
                    st.error("Please fill in all required fields")
    
    # ========== STEP 4: TABLES & EVENTS ==========
    elif st.session_state.setup_step == 4:
        st.markdown("### Step 4: Tables & Events")
        st.info("Select tables to monitor and configure event capture options")
        
        data = st.session_state.setup_data
        
        # Schema selection
        schema = None
        if data['db_type'] in ['Oracle', 'PostgreSQL', 'SQL Server']:
            schema = st.text_input(
                "Schema Name (Optional)",
                placeholder="PUB",
                help="Filter tables by schema. Leave empty to see all schemas."
            )
        
        # Load tables
        if st.button("🔍 Load Tables from Database", type="primary"):
            with st.spinner("Loading tables from database..."):
                tables = get_available_tables(
                    base_url,
                    data['db_type'],
                    data['hostname'],
                    data['port'],
                    data['database'],
                    data['username'],
                    data['password'],
                    schema
                )
                st.session_state.setup_data['available_tables'] = tables
                st.session_state.setup_data['selected_schema'] = schema
                st.rerun()
        
        # Table selection
        if 'available_tables' in st.session_state.setup_data:
            tables = st.session_state.setup_data['available_tables']
            
            st.markdown(f"**Found {len(tables)} table(s)**")
            
            # Select all checkbox
            select_all = st.checkbox("Select All Tables", key="select_all_tables")
            
            # Table selection with event types
            selected_tables_config = st.session_state.setup_data.get('selected_tables_config', {})
            
            for table in tables:
                table_key = f"{table['schema']}.{table['table']}" if 'schema' in table else table['table']
                
                with st.expander(f"📋 {table_key} ({table.get('type', 'TABLE')})", expanded=False):
                    # Table selection
                    is_selected = st.checkbox(
                        f"Monitor this table",
                        value=select_all or (table_key in selected_tables_config),
                        key=f"table_{table_key}"
                    )
                    
                    if is_selected:
                        # Event type selection
                        col_evt1, col_evt2, col_evt3 = st.columns(3)
                        with col_evt1:
                            capture_insert = st.checkbox("INSERT", value=True, key=f"ins_{table_key}")
                        with col_evt2:
                            capture_update = st.checkbox("UPDATE", value=True, key=f"upd_{table_key}")
                        with col_evt3:
                            capture_delete = st.checkbox("DELETE", value=True, key=f"del_{table_key}")
                        
                        # Column selection
                        st.markdown("**Column Selection**")
                        col_sel1, col_sel2 = st.columns(2)
                        
                        with col_sel1:
                            include_all = st.checkbox("Include All Columns", value=True, key=f"all_cols_{table_key}")
                        
                        if not include_all:
                            # Load columns
                            if st.button(f"Load Columns for {table_key}", key=f"load_cols_{table_key}"):
                                table_schema = table.get('schema', '')
                                columns = get_table_columns(
                                    base_url,
                                    data['db_type'],
                                    table_schema,
                                    table['table'],
                                    {
                                        'hostname': data['hostname'],
                                        'port': data['port'],
                                        'database': data['database'],
                                        'username': data['username'],
                                        'password': data['password']
                                    }
                                )
                                st.session_state.setup_data[f'columns_{table_key}'] = columns
                            
                            if f'columns_{table_key}' in st.session_state.setup_data:
                                columns = st.session_state.setup_data[f'columns_{table_key}']
                                selected_columns = st.multiselect(
                                    "Select Columns to Include",
                                    options=columns,
                                    default=columns,
                                    key=f"sel_cols_{table_key}"
                                )
                            else:
                                selected_columns = []
                        else:
                            selected_columns = []  # All columns
                        
                        # Save table configuration
                        selected_tables_config[table_key] = {
                            "schema": table.get('schema'),
                            "table": table['table'],
                            "events": {
                                "insert": capture_insert,
                                "update": capture_update,
                                "delete": capture_delete
                            },
                            "columns": selected_columns if selected_columns else "all",
                            "include_all_columns": include_all
                        }
                    else:
                        # Remove from config if unchecked
                        if table_key in selected_tables_config:
                            del selected_tables_config[table_key]
            
            st.session_state.setup_data['selected_tables_config'] = selected_tables_config
            
            # Summary
            if selected_tables_config:
                st.success(f"✅ {len(selected_tables_config)} table(s) configured for CDC monitoring")
                
                # Show summary
                with st.expander("📊 Configuration Summary"):
                    for table_key, config in selected_tables_config.items():
                        events = [evt.upper() for evt, enabled in config['events'].items() if enabled]
                        st.markdown(f"**{table_key}**: {', '.join(events) if events else 'No events'}")
            
            col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
            with col_btn1:
                if st.button("← Back", use_container_width=True):
                    st.session_state.setup_step = 3
                    st.rerun()
            with col_btn2:
                if st.button("Next: Signal Store →", type="primary", use_container_width=True, disabled=len(selected_tables_config) == 0):
                    st.session_state.setup_step = 5
                    st.rerun()
        else:
            st.info("👆 Click 'Load Tables from Database' to fetch available tables")
            col_btn1, col_btn2 = st.columns([1, 4])
            with col_btn1:
                if st.button("← Back", use_container_width=True):
                    st.session_state.setup_step = 3
                    st.rerun()
    
    # ========== STEP 5: SIGNAL STORE (PostgreSQL) ==========
    elif st.session_state.setup_step == 5:
        st.markdown("### Step 5: Signal Store Configuration")
        st.info("Configure PostgreSQL database as Signal Store for state management")
        
        st.markdown("""
        <div class="validation-box validation-warning" style="margin-bottom: 2rem;">
            <strong><i class='fas fa-lightbulb'></i> Signal Store Purpose:</strong><br>
            Signal Store is a PostgreSQL database used to store and manage CDC pipeline state, offsets, and metadata.
            This ensures reliable state management and allows for recovery and resuming of CDC operations.
        </div>
        """, unsafe_allow_html=True)
        
        # Signal Store Configuration
        col1, col2 = st.columns([1, 1], gap="large")
        
        with col1:
            signal_store_enabled = st.checkbox(
                "Enable Signal Store",
                value=True,
                help="Enable PostgreSQL Signal Store for state management"
            )
            
            if signal_store_enabled:
                signal_store_hostname = st.text_input(
                    "Signal Store Hostname *",
                    placeholder="localhost or postgres-server.example.com",
                    help="PostgreSQL server hostname for Signal Store"
                )
                signal_store_port = st.text_input(
                    "Signal Store Port *",
                    value="5432",
                    help="PostgreSQL server port"
                )
                signal_store_database = st.text_input(
                    "Signal Store Database Name *",
                    placeholder="signal_store",
                    help="Database name for Signal Store"
                )
        
        with col2:
            if signal_store_enabled:
                signal_store_username = st.text_input(
                    "Signal Store Username *",
                    placeholder="signal_user",
                    help="PostgreSQL user for Signal Store"
                )
                signal_store_password = st.text_input(
                    "Signal Store Password *",
                    type="password",
                    help="PostgreSQL password for Signal Store"
                )
                signal_store_schema = st.text_input(
                    "Signal Store Schema (Optional)",
                    placeholder="public",
                    value="public",
                    help="Schema name for Signal Store tables (default: public)"
                )
        
        # Advanced Signal Store Configuration
        if signal_store_enabled:
            with st.expander("🔧 Advanced Signal Store Settings"):
                col_adv1, col_adv2 = st.columns(2)
                with col_adv1:
                    signal_store_pool_size = st.number_input(
                        "Connection Pool Size",
                        min_value=1,
                        max_value=50,
                        value=10,
                        help="Maximum number of connections in the pool"
                    )
                    signal_store_connect_timeout = st.number_input(
                        "Connection Timeout (seconds)",
                        min_value=1,
                        max_value=300,
                        value=30,
                        help="Connection timeout in seconds"
                    )
                with col_adv2:
                    signal_store_ssl_mode = st.selectbox(
                        "SSL Mode",
                        options=["disable", "allow", "prefer", "require", "verify-ca", "verify-full"],
                        index=2,
                        help="PostgreSQL SSL connection mode"
                    )
                    auto_create_tables = st.checkbox(
                        "Auto-create Tables",
                        value=True,
                        help="Automatically create Signal Store tables if they don't exist"
                    )
        
        # Test Signal Store Connection
        if signal_store_enabled:
            if st.button("<i class='fas fa-plug'></i> Test Signal Store Connection", type="primary"):
                with st.spinner("Testing Signal Store connection..."):
                    result = test_database_connection(
                        base_url,
                        "PostgreSQL",
                        signal_store_hostname,
                        signal_store_port,
                        signal_store_database,
                        signal_store_username,
                        signal_store_password
                    )
                    st.session_state.setup_data['signal_store_test'] = result
                    
                    if result.get('success'):
                        st.success(f"✅ Signal Store connection successful! Server: {result.get('server_version', 'N/A')}")
                    else:
                        st.error(f"❌ Signal Store connection failed: {result.get('message', 'Unknown error')}")
        
        # Store Signal Store configuration
        st.session_state.setup_data['signal_store_enabled'] = signal_store_enabled
        if signal_store_enabled:
            st.session_state.setup_data.update({
                'signal_store_hostname': signal_store_hostname,
                'signal_store_port': signal_store_port,
                'signal_store_database': signal_store_database,
                'signal_store_username': signal_store_username,
                'signal_store_password': signal_store_password,
                'signal_store_schema': signal_store_schema,
                'signal_store_pool_size': signal_store_pool_size if signal_store_enabled else None,
                'signal_store_connect_timeout': signal_store_connect_timeout if signal_store_enabled else None,
                'signal_store_ssl_mode': signal_store_ssl_mode if signal_store_enabled else None,
                'signal_store_auto_create_tables': auto_create_tables if signal_store_enabled else True,
            })
        
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
        with col_btn1:
            if st.button("← Back", use_container_width=True):
                st.session_state.setup_step = 4
                st.rerun()
        with col_btn2:
            if st.button("Next: Validation →", type="primary", use_container_width=True):
                if not signal_store_enabled or all([signal_store_hostname, signal_store_port, signal_store_database, 
                                                     signal_store_username, signal_store_password]):
                    st.session_state.setup_step = 6
                    st.rerun()
                else:
                    st.error("Please fill in all required Signal Store fields or disable Signal Store")
    
    # ========== STEP 6: VALIDATION & DRY RUN ==========
    elif st.session_state.setup_step == 6:
        st.markdown("### Step 6: Validation & Dry Run")
        st.info("Validate your configuration and test with a sample change event")
        
        data = st.session_state.setup_data
        
        # Configuration summary
        st.markdown("#### 📋 Configuration Summary")
        
        col_sum1, col_sum2 = st.columns(2)
        
        with col_sum1:
            st.markdown("**Database Configuration**")
            st.json({
                "Type": data['db_type'],
                "Hostname": data['hostname'],
                "Port": data['port'],
                "Database": data['database'],
                "Username": data['username'],
            })
        
        with col_sum2:
            st.markdown("**Kafka Configuration**")
            st.json({
                "Bootstrap Servers": data['kafka_bootstrap_servers'],
                "Topic Prefix": data['topic_prefix'],
                "Replication Factor": data['topic_replication_factor'],
                "Partitions": data['topic_partitions'],
            })
        
        st.markdown("**Selected Tables**")
        if 'selected_tables_config' in data:
            for table_key, config in data['selected_tables_config'].items():
                events = [evt.upper() for evt, enabled in config['events'].items() if enabled]
                st.markdown(f"- `{table_key}`: {', '.join(events) if events else 'No events selected'}")
        
        # Dry run section
        st.markdown("---")
        st.markdown("#### 🧪 Dry Run Validation")
        
        col_dry1, col_dry2 = st.columns(2)
        
        with col_dry1:
            if st.button("▶️ Run Dry Run Test", type="primary", use_container_width=True):
                # Build connector config
                connector_config = _build_connector_config(data)
                connector_name = data.get('connector_name', f"{data.get('topic_prefix', 'cdc')}-connector")
                
                with st.spinner("Running dry run validation..."):
                    dry_run_result = run_dry_run(base_url, connector_name, connector_config)
                    st.session_state.setup_data['dry_run_result'] = dry_run_result
                    st.rerun()
        
        # Display dry run results
        if 'dry_run_result' in st.session_state.setup_data:
            result = st.session_state.setup_data['dry_run_result']
            
            if result.get('success'):
                st.success("✅ Dry run completed successfully!")
                
                # Sample change
                if 'sample_change' in result:
                    st.markdown("#### 📦 Sample Change Event")
                    st.json(result['sample_change'])
                
                # Latency measurement
                if 'latency_ms' in result:
                    latency = result['latency_ms']
                    st.metric("⏱️ Capture Latency", f"{latency} ms")
                
                # Payload preview
                if 'payload_preview' in result:
                    st.markdown("#### 👀 Payload Preview")
                    st.code(json.dumps(result['payload_preview'], indent=2), language='json')
            else:
                st.error(f"❌ Dry run failed: {result.get('message', 'Unknown error')}")
        
        # Connector name
        connector_name = st.text_input(
            "Connector Name *",
            value=f"{data.get('topic_prefix', 'cdc')}-connector",
            help="Unique name for this CDC connector"
        )
        st.session_state.setup_data['connector_name'] = connector_name
        
        # Final actions
        col_btn1, col_btn2, col_btn3 = st.columns([1, 1, 2])
        with col_btn1:
            if st.button("← Back", use_container_width=True):
                st.session_state.setup_step = 5
                st.rerun()
        with col_btn2:
            if st.button("🚀 Create Connector", type="primary", use_container_width=True, disabled=not connector_name):
                # Build final connector configuration
                config = _build_connector_config(data)
                
                connector_payload = {
                    "name": connector_name,
                    "config": config
                }
                
                with st.spinner("Creating CDC connector..."):
                    try:
                        response = requests.post(
                            f"{base_url}/cdc/connectors/",
                            json=connector_payload,
                            timeout=30
                        )
                        
                        if response.status_code in [200, 201]:
                            st.success("✅ CDC connector created successfully!")
                            st.balloons()
                            
                            # Mark setup as complete
                            st.session_state.setup_complete = True
                            st.session_state.setup_data['connector_created'] = True
                            
                            time.sleep(2)
                            st.rerun()
                        else:
                            error_detail = response.text
                            try:
                                error_json = response.json()
                                error_detail = error_json.get('detail', error_detail)
                            except:
                                pass
                            st.error(f"❌ Failed to create connector: {error_detail}")
                    except Exception as e:
                        st.error(f"❌ Error creating connector: {str(e)}")
    
    # Footer
    st.markdown("""
    <div class="footer">
        <div style="margin-bottom: 1rem;">
            <strong style="color: #495057; font-size: 1.1em;">RBM Lumino</strong>
            <p style="margin: 0.5rem 0; color: #8e9aaf;">Professional Change Data Capture Platform</p>
        </div>
        <div style="margin-top: 1.5rem; padding-top: 1.5rem; border-top: 1px solid #e9ecef;">
            <p style="margin: 0.5rem 0;">
                <a href="https://rbmsoft.com" target="_blank" style="margin: 0 1rem;">
                    <i class="fas fa-globe"></i> RBM Software
                </a>
                <span style="color: #d0d5db;">|</span>
                <a href="https://rbmsoft.com/company" target="_blank" style="margin: 0 1rem;">
                    <i class="fas fa-building"></i> Company
                </a>
                <span style="color: #d0d5db;">|</span>
                <a href="https://rbmsoft.com/contact" target="_blank" style="margin: 0 1rem;">
                    <i class="fas fa-envelope"></i> Contact
                </a>
            </p>
            <p style="margin-top: 1rem; color: #b0b8c4; font-size: 0.9em;">
                © 2024 RBM Software Inc. All rights reserved.
            </p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # End of wizard


def _build_connector_config(data: Dict[str, Any]) -> Dict[str, Any]:
    """Build connector configuration from setup data"""
    db_type = data['db_type']
    connector_class = CONNECTOR_CLASSES[db_type]
    
    config = {
        "connector.class": connector_class,
        "tasks.max": "1",
        "database.hostname": data['hostname'],
        "database.port": data['port'],
        "database.user": data['username'],
        "database.password": data['password'],
        "database.server.name": data['topic_prefix'].replace('-', '_'),
        "snapshot.mode": str(data.get('snapshot_mode', 'initial')).strip(),  # Ensure string and no whitespace
        "topic.prefix": data['topic_prefix'],
        "schema.history.internal.kafka.bootstrap.servers": data['kafka_bootstrap_servers'],
        "schema.history.internal.kafka.topic": data['schema_history_topic'],
        "schema.history.internal.store.only.captured.tables.ddl": "true",
        "schema.history.internal.store.only.captured.databases.ddl": "true",
    }
    
    # Database-specific fields
    if db_type == "Oracle":
        config["database.dbname"] = data['database']
        config["log.mining.strategy"] = data.get('log_mining_strategy', 'redo_log_catalog')
        if data.get('log_mining_username'):
            config["log.mining.username"] = data['log_mining_username']
    elif db_type == "PostgreSQL":
        config["database.dbname"] = data['database']
        config["plugin.name"] = data.get('plugin_name', 'pgoutput')
    elif db_type == "MySQL":
        config["database.server.id"] = "12345"  # Should be unique
    elif db_type == "SQL Server":
        config["database.dbname"] = data['database']
    
    # Table and event configuration
    if 'selected_tables_config' in data:
        tables_config = data['selected_tables_config']
        
        # Build table include list
        table_list = []
        schema_list = set()
        
        for table_key, table_config in tables_config.items():
            schema = table_config.get('schema')
            table_name = table_config['table']
            
            if schema:
                full_table = f"{schema}.{table_name}"
                schema_list.add(schema)
            else:
                full_table = table_name
            
            table_list.append(full_table)
        
        if schema_list:
            config["schema.include.list"] = ",".join(schema_list)
        config["table.include.list"] = ",".join(table_list)
        
        # Event type configuration (if Debezium supports it)
        # Note: Debezium captures all events by default, but we can document preferences
    
    # Kafka topic configuration
    if 'topic_replication_factor' in data:
        config["topic.replication.factor"] = str(data['topic_replication_factor'])
    if 'topic_partitions' in data:
        config["topic.partitions"] = str(data['topic_partitions'])
    if 'retention_hours' in data:
        config["topic.retention.hours"] = str(data['retention_hours'])
    if 'cleanup_policy' in data:
        config["topic.cleanup.policy"] = data['cleanup_policy']
    
    return config
