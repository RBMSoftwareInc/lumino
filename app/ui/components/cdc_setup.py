"""
CDC Connector Setup Component
World-class production-grade interface for managing Debezium connectors
"""
import streamlit as st
import requests
import json
from typing import Dict, Any, List, Optional

# Database connector classes
CONNECTOR_CLASSES = {
    "Oracle": "io.debezium.connector.oracle.OracleConnector",
    "PostgreSQL": "io.debezium.connector.postgresql.PostgresConnector",
    "MySQL": "io.debezium.connector.mysql.MySqlConnector",
    "SQL Server": "io.debezium.connector.sqlserver.SqlServerConnector",
    "MongoDB": "io.debezium.connector.mongodb.MongoDbConnector",
}

# Default ports
DEFAULT_PORTS = {
    "Oracle": "1521",
    "PostgreSQL": "5432",
    "MySQL": "3306",
    "SQL Server": "1433",
    "MongoDB": "27017",
}

# Snapshot modes - per Debezium documentation
# Oracle: https://debezium.io/documentation/reference/stable/connectors/oracle.html#oracle-property-snapshot-mode
# Note: Oracle connector validates against: initial, always, initial_only, never, schema_only, schema_only_recovery, when_needed, configuration_based
# PostgreSQL: https://debezium.io/documentation/reference/stable/connectors/postgresql.html#postgresql-property-snapshot-mode
# MySQL: https://debezium.io/documentation/reference/stable/connectors/mysql.html#mysql-property-snapshot-mode
# SQL Server: https://debezium.io/documentation/reference/stable/connectors/sqlserver.html#sqlserver-property-snapshot-mode
SNAPSHOT_MODES = {
    "Oracle": [
        # Valid values per Kafka Connect API validation (as returned in error messages)
        "initial",              # Take snapshot then start streaming (recommended)
        "always",               # Always take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "when_needed",          # Take snapshot when needed
        "configuration_based",  # Based on connector configuration
        "custom",               # Custom snapshot mode
        "no_data",              # Schema only, no data
        "recovery",             # Recovery snapshot mode
    ],
    "PostgreSQL": [
        "initial",              # Take snapshot then start streaming (recommended)
        "always",               # Always take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "never",                # Never take snapshot
        "exported",             # Use exported snapshot
        "custom",               # Custom snapshot mode
    ],
    "MySQL": [
        "initial",              # Take snapshot then start streaming (recommended)
        "when_needed",          # Take snapshot when needed
        "never",                # Never take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "schema_only",          # Schema only, no data
        "schema_only_recovery", # Schema only recovery snapshot
    ],
    "SQL Server": [
        "initial",              # Take snapshot then start streaming (recommended)
        "always",               # Always take snapshot
        "initial_only",         # Take snapshot only, don't stream
        "schema_only",          # Schema only, no data
        "never",                # Never take snapshot
        "when_needed",          # Take snapshot when needed
        "configuration_based",  # Based on connector configuration
    ],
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


def render_connector_status_badge(status: str) -> str:
    """Render status badge with appropriate color"""
    status_colors = {
        "RUNNING": "#1B7D2B",
        "PAUSED": "#A35B00",
        "FAILED": "#C91C1C",
        "UNASSIGNED": "#666666",
        "DESTROYED": "#C91C1C",
    }
    color = status_colors.get(status.upper(), "#666666")
    return f'<span style="background: {color}20; color: {color}; padding: 4px 12px; border-radius: 12px; font-size: 0.85em; font-weight: 500;">{status}</span>'


def fetch_connectors(base_url: str) -> List[str]:
    """Fetch list of connectors"""
    try:
        response = requests.get(f"{base_url}/cdc/connectors/", timeout=5)
        if response.status_code == 200:
            return response.json()
        return []
    except Exception as e:
        st.error(f"Error fetching connectors: {str(e)}")
        return []


def fetch_connector_status(base_url: str, connector_name: str) -> Optional[Dict[str, Any]]:
    """Fetch connector status"""
    try:
        response = requests.get(f"{base_url}/cdc/connectors/{connector_name}/status", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except Exception as e:
        st.error(f"Error fetching connector status: {str(e)}")
        return None


def delete_connector(base_url: str, connector_name: str) -> bool:
    """Delete a connector"""
    try:
        response = requests.delete(f"{base_url}/cdc/connectors/{connector_name}", timeout=10)
        return response.status_code == 204 or response.status_code == 200
    except Exception as e:
        st.error(f"Error deleting connector: {str(e)}")
        return False


def create_connector(base_url: str, connector_config: Dict[str, Any]) -> bool:
    """Create a new connector"""
    try:
        response = requests.post(
            f"{base_url}/cdc/connectors/",
            json=connector_config,
            timeout=30
        )
        return response.status_code in [200, 201]
    except Exception as e:
        st.error(f"Error creating connector: {str(e)}")
        return False


def render_connector_list(base_url: str):
    """Render list of existing connectors with status"""
    st.markdown("### 📋 Existing Connectors")
    
    connectors = fetch_connectors(base_url)
    
    if not connectors:
        st.info("No connectors configured. Create one using the form below.")
        return
    
    # Create columns for table-like display
    for connector_name in connectors:
        with st.container():
            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
            
            with col1:
                st.markdown(f"**{connector_name}**")
            
            # Fetch status
            status_data = fetch_connector_status(base_url, connector_name)
            if status_data:
                connector_state = status_data.get("connector", {}).get("state", "UNKNOWN")
                with col2:
                    st.markdown(render_connector_status_badge(connector_state), unsafe_allow_html=True)
                
                # Show worker info
                worker_id = status_data.get("connector", {}).get("worker_id", "N/A")
                with col3:
                    st.caption(f"Worker: {worker_id}")
            else:
                with col2:
                    st.markdown('<span style="color: #999;">Status unavailable</span>', unsafe_allow_html=True)
            
            # Delete button
            with col4:
                if st.button("🗑️", key=f"delete_{connector_name}", help="Delete connector"):
                    if st.session_state.get(f"confirm_delete_{connector_name}", False):
                        if delete_connector(base_url, connector_name):
                            st.success(f"Connector '{connector_name}' deleted successfully!")
                            st.rerun()
                        else:
                            st.error("Failed to delete connector")
                    else:
                        st.session_state[f"confirm_delete_{connector_name}"] = True
                        st.warning("Click again to confirm deletion")
                        st.rerun()
            
            # Expandable details
            with st.expander(f"View details: {connector_name}"):
                if status_data:
                    st.json(status_data)
                else:
                    st.info("Status information not available")
            
            st.markdown("---")


def render_oracle_connector_form(base_url: str):
    """Render Oracle-specific connector configuration form"""
    with st.form("oracle_connector_form", clear_on_submit=False):
        st.markdown("#### Oracle Database Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            connector_name = st.text_input(
                "Connector Name *",
                placeholder="rh-79-pub-cdc",
                help="Unique name for this connector"
            )
            database_hostname = st.text_input(
                "Database Hostname *",
                placeholder="10.0.0.79",
                help="Oracle database hostname or IP address"
            )
            database_port = st.text_input(
                "Database Port *",
                value="1521",
                help="Oracle database port (default: 1521)"
            )
            database_dbname = st.text_input(
                "Database Name (Service Name/SID) *",
                placeholder="RHWDEV",
                help="Oracle database service name or SID"
            )
            database_user = st.text_input(
                "Database User *",
                placeholder="cdc_user",
                help="Database user with CDC privileges"
            )
            database_password = st.text_input(
                "Database Password *",
                type="password",
                help="Database user password"
            )
        
        with col2:
            database_server_name = st.text_input(
                "Server Name *",
                placeholder="rhwdev",
                help="Logical name for the database server"
            )
            log_mining_strategy = st.selectbox(
                "Log Mining Strategy *",
                options=LOG_MINING_STRATEGIES,
                index=0,
                help="Strategy for reading Oracle redo logs"
            )
            log_mining_username = st.text_input(
                "Log Mining Username",
                placeholder="CDC_USER",
                help="Username for log mining (if different from database user)"
            )
            snapshot_mode = st.selectbox(
                "Snapshot Mode *",
                options=SNAPSHOT_MODES["Oracle"],
                index=0,
                help="When to take snapshots of the database"
            )
        
        st.markdown("#### Schema and Table Configuration")
        
        col3, col4 = st.columns(2)
        with col3:
            schema_include_list = st.text_input(
                "Schema Include List",
                placeholder="PUB",
                help="Comma-separated list of schemas to include (leave empty for all)"
            )
        with col4:
            table_include_list = st.text_area(
                "Table Include List",
                placeholder="PUB.EPUB_PROJECT,PUB.DCS_PRODUCT",
                help="Comma-separated list of tables to include (leave empty for all)",
                height=100
            )
        
        st.markdown("#### Kafka Configuration")
        
        col5, col6 = st.columns(2)
        with col5:
            topic_prefix = st.text_input(
                "Topic Prefix *",
                placeholder="rh-79",
                help="Prefix for Kafka topics created by this connector"
            )
            kafka_bootstrap_servers = st.text_input(
                "Kafka Bootstrap Servers *",
                value="localhost:9092",
                help="Kafka bootstrap servers for schema history"
            )
        with col6:
            schema_history_topic = st.text_input(
                "Schema History Topic *",
                placeholder="rh-79-cdc-history-pub-only",
                help="Kafka topic for storing schema history"
            )
        
        submit = st.form_submit_button("🚀 Create Connector", width='stretch')
        
        if submit:
            if not all([connector_name, database_hostname, database_port, database_dbname,
                       database_user, database_password, database_server_name, topic_prefix,
                       kafka_bootstrap_servers, schema_history_topic]):
                st.error("Please fill in all required fields (marked with *)")
            else:
                config = {
                    "connector.class": CONNECTOR_CLASSES["Oracle"],
                    "tasks.max": "1",
                    "database.hostname": database_hostname,
                    "database.port": database_port,
                    "database.user": database_user,
                    "database.password": database_password,
                    "database.dbname": database_dbname,
                    "database.server.name": database_server_name,
                    "log.mining.strategy": log_mining_strategy,
                    "snapshot.mode": snapshot_mode,
                    "topic.prefix": topic_prefix,
                    "schema.history.internal.kafka.bootstrap.servers": kafka_bootstrap_servers,
                    "schema.history.internal.kafka.topic": schema_history_topic,
                    "schema.history.internal.store.only.captured.tables.ddl": "true",
                    "schema.history.internal.store.only.captured.databases.ddl": "true",
                }
                
                if log_mining_username:
                    config["log.mining.username"] = log_mining_username
                
                if schema_include_list:
                    config["schema.include.list"] = schema_include_list
                
                if table_include_list:
                    config["table.include.list"] = table_include_list
                
                connector_config = {
                    "name": connector_name,
                    "config": config
                }
                
                with st.spinner(f"Creating connector '{connector_name}'..."):
                    if create_connector(base_url, connector_config):
                        st.success(f"✅ Connector '{connector_name}' created successfully!")
                        st.balloons()
                        st.rerun()
                    else:
                        st.error("❌ Failed to create connector. Check the logs for details.")


def render_postgres_connector_form(base_url: str):
    """Render PostgreSQL-specific connector configuration form"""
    with st.form("postgres_connector_form", clear_on_submit=False):
        st.markdown("#### PostgreSQL Database Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            connector_name = st.text_input("Connector Name *", placeholder="postgres-cdc")
            database_hostname = st.text_input("Database Hostname *", placeholder="localhost")
            database_port = st.text_input("Database Port *", value="5432")
            database_dbname = st.text_input("Database Name *", placeholder="mydb")
            database_user = st.text_input("Database User *", placeholder="postgres")
            database_password = st.text_input("Database Password *", type="password")
        
        with col2:
            database_server_name = st.text_input("Server Name *", placeholder="postgres-server")
            plugin_name = st.selectbox("Plugin Name *", options=POSTGRES_PLUGINS, index=0)
            slot_name = st.text_input("Replication Slot Name", placeholder="debezium_slot")
            snapshot_mode = st.selectbox("Snapshot Mode *", options=SNAPSHOT_MODES["PostgreSQL"], index=0)
        
        st.markdown("#### Kafka Configuration")
        col3, col4 = st.columns(2)
        with col3:
            topic_prefix = st.text_input("Topic Prefix *", placeholder="postgres")
            kafka_bootstrap_servers = st.text_input("Kafka Bootstrap Servers *", value="localhost:9092")
        with col4:
            schema_history_topic = st.text_input("Schema History Topic *", placeholder="postgres-schema-history")
        
        submit = st.form_submit_button("🚀 Create Connector", width='stretch')
        
        if submit:
            config = {
                "connector.class": CONNECTOR_CLASSES["PostgreSQL"],
                "tasks.max": "1",
                "database.hostname": database_hostname,
                "database.port": database_port,
                "database.user": database_user,
                "database.password": database_password,
                "database.dbname": database_dbname,
                "database.server.name": database_server_name,
                "plugin.name": plugin_name,
                "snapshot.mode": snapshot_mode,
                "topic.prefix": topic_prefix,
                "schema.history.internal.kafka.bootstrap.servers": kafka_bootstrap_servers,
                "schema.history.internal.kafka.topic": schema_history_topic,
            }
            
            if slot_name:
                config["slot.name"] = slot_name
            
            connector_config = {"name": connector_name, "config": config}
            
            with st.spinner(f"Creating connector '{connector_name}'..."):
                if create_connector(base_url, connector_config):
                    st.success(f"✅ Connector '{connector_name}' created successfully!")
                    st.balloons()
                    st.rerun()


def render_mysql_connector_form(base_url: str):
    """Render MySQL-specific connector configuration form"""
    with st.form("mysql_connector_form", clear_on_submit=False):
        st.markdown("#### MySQL Database Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            connector_name = st.text_input("Connector Name *", placeholder="mysql-cdc")
            database_hostname = st.text_input("Database Hostname *", placeholder="localhost")
            database_port = st.text_input("Database Port *", value="3306")
            database_user = st.text_input("Database User *", placeholder="root")
            database_password = st.text_input("Database Password *", type="password")
        
        with col2:
            database_server_name = st.text_input("Server Name *", placeholder="mysql-server")
            server_id = st.text_input("Server ID", placeholder="12345", help="Unique server ID")
            snapshot_mode = st.selectbox("Snapshot Mode *", options=SNAPSHOT_MODES["MySQL"], index=0)
        
        st.markdown("#### Kafka Configuration")
        col3, col4 = st.columns(2)
        with col3:
            topic_prefix = st.text_input("Topic Prefix *", placeholder="mysql")
            kafka_bootstrap_servers = st.text_input("Kafka Bootstrap Servers *", value="localhost:9092")
        with col4:
            schema_history_topic = st.text_input("Schema History Topic *", placeholder="mysql-schema-history")
        
        submit = st.form_submit_button("🚀 Create Connector", width='stretch')
        
        if submit:
            config = {
                "connector.class": CONNECTOR_CLASSES["MySQL"],
                "tasks.max": "1",
                "database.hostname": database_hostname,
                "database.port": database_port,
                "database.user": database_user,
                "database.password": database_password,
                "database.server.name": database_server_name,
                "snapshot.mode": snapshot_mode,
                "topic.prefix": topic_prefix,
                "schema.history.internal.kafka.bootstrap.servers": kafka_bootstrap_servers,
                "schema.history.internal.kafka.topic": schema_history_topic,
            }
            
            if server_id:
                config["database.server.id"] = server_id
            
            connector_config = {"name": connector_name, "config": config}
            
            with st.spinner(f"Creating connector '{connector_name}'..."):
                if create_connector(base_url, connector_config):
                    st.success(f"✅ Connector '{connector_name}' created successfully!")
                    st.balloons()
                    st.rerun()


def render_sqlserver_connector_form(base_url: str):
    """Render SQL Server-specific connector configuration form"""
    with st.form("sqlserver_connector_form", clear_on_submit=False):
        st.markdown("#### SQL Server Database Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            connector_name = st.text_input("Connector Name *", placeholder="sqlserver-cdc")
            database_hostname = st.text_input("Database Hostname *", placeholder="localhost")
            database_port = st.text_input("Database Port *", value="1433")
            database_dbname = st.text_input("Database Name *", placeholder="master")
            database_user = st.text_input("Database User *", placeholder="sa")
            database_password = st.text_input("Database Password *", type="password")
        
        with col2:
            database_server_name = st.text_input("Server Name *", placeholder="sqlserver")
            database_names = st.text_input("Database Names", placeholder="db1,db2", help="Comma-separated list")
            snapshot_mode = st.selectbox("Snapshot Mode *", options=SNAPSHOT_MODES["SQL Server"], index=0)
        
        st.markdown("#### Kafka Configuration")
        col3, col4 = st.columns(2)
        with col3:
            topic_prefix = st.text_input("Topic Prefix *", placeholder="sqlserver")
            kafka_bootstrap_servers = st.text_input("Kafka Bootstrap Servers *", value="localhost:9092")
        with col4:
            schema_history_topic = st.text_input("Schema History Topic *", placeholder="sqlserver-schema-history")
        
        submit = st.form_submit_button("🚀 Create Connector", width='stretch')
        
        if submit:
            config = {
                "connector.class": CONNECTOR_CLASSES["SQL Server"],
                "tasks.max": "1",
                "database.hostname": database_hostname,
                "database.port": database_port,
                "database.user": database_user,
                "database.password": database_password,
                "database.dbname": database_dbname,
                "database.server.name": database_server_name,
                "snapshot.mode": snapshot_mode,
                "topic.prefix": topic_prefix,
                "schema.history.internal.kafka.bootstrap.servers": kafka_bootstrap_servers,
                "schema.history.internal.kafka.topic": schema_history_topic,
            }
            
            if database_names:
                config["database.names"] = database_names
            
            connector_config = {"name": connector_name, "config": config}
            
            with st.spinner(f"Creating connector '{connector_name}'..."):
                if create_connector(base_url, connector_config):
                    st.success(f"✅ Connector '{connector_name}' created successfully!")
                    st.balloons()
                    st.rerun()


def render_cdc_setup_page(base_url: str):
    """Main CDC setup page renderer"""
    st.markdown("<h1 style='text-align:center;'>🔌 CDC Connector Setup</h1>", unsafe_allow_html=True)
    st.markdown(
        "<h3 style='text-align:center;font-weight:400;color:#666;'>Configure Debezium Connectors for Change Data Capture</h3>",
        unsafe_allow_html=True
    )
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Tabs for different views
    tab1, tab2 = st.tabs(["📋 Manage Connectors", "➕ Create New Connector"])
    
    with tab1:
        render_connector_list(base_url)
    
    with tab2:
        st.markdown("### 🆕 Create New CDC Connector")
        st.info("Select a database type below to configure a new Debezium connector.")
        
        database_type = st.selectbox(
            "Database Type *",
            options=list(CONNECTOR_CLASSES.keys()),
            index=0,
            help="Select the database type you want to configure"
        )
        
        st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
        
        if database_type == "Oracle":
            render_oracle_connector_form(base_url)
        elif database_type == "PostgreSQL":
            render_postgres_connector_form(base_url)
        elif database_type == "MySQL":
            render_mysql_connector_form(base_url)
        elif database_type == "SQL Server":
            render_sqlserver_connector_form(base_url)
        else:
            st.warning(f"Configuration form for {database_type} is not yet implemented.")

