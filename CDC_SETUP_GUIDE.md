# CDC Connector Setup Guide

This guide explains the new CDC (Change Data Capture) connector setup feature in Lumino.

## Overview

The CDC Setup page provides a world-class, production-grade interface for managing Debezium connectors. You can create, monitor, and manage CDC connectors for multiple database types through an intuitive Streamlit interface.

## Features

✅ **Multi-Database Support**
- Oracle (with redo log mining)
- PostgreSQL (with logical decoding)
- MySQL (with binlog)
- SQL Server (with CDC)

✅ **Complete Connector Management**
- Create new connectors with guided forms
- View all existing connectors
- Check connector status and health
- Delete connectors (with confirmation)
- View detailed connector information

✅ **Production-Grade UI**
- Professional form layouts
- Status badges with color coding
- Tabbed interface (Manage / Create)
- Real-time status updates
- Error handling and validation

## Accessing the CDC Setup Page

1. Start the Streamlit dashboard:
   ```bash
   streamlit run streamlit_app.py
   ```

2. Navigate to "CDC Setup" in the sidebar menu

## Configuration

### Kafka Connect URL

Configure the Kafka Connect REST API URL in `app/config/dev.yml`:

```yaml
kafka_connect:
  url: "http://localhost:8083"
```

Or set via environment variable:
```bash
export KAFKA_CONNECT_URL=http://localhost:8083
```

### API Endpoints

The API provides the following endpoints (accessible via `/cdc/connectors/`):

- `GET /cdc/connectors/` - List all connectors
- `GET /cdc/connectors/{name}` - Get connector configuration
- `GET /cdc/connectors/{name}/status` - Get connector status
- `POST /cdc/connectors/` - Create a new connector
- `DELETE /cdc/connectors/{name}` - Delete a connector
- `PUT /cdc/connectors/{name}/pause` - Pause a connector
- `PUT /cdc/connectors/{name}/resume` - Resume a connector

## Creating a Connector

### Oracle Example

1. Navigate to "CDC Setup" → "➕ Create New Connector"
2. Select "Oracle" as the database type
3. Fill in the form:

**Required Fields:**
- **Connector Name**: Unique identifier (e.g., `rh-79-pub-cdc`)
- **Database Hostname**: Oracle server IP/hostname (e.g., `10.0.0.79`)
- **Database Port**: Oracle port (default: `1521`)
- **Database Name**: Service name or SID (e.g., `RHWDEV`)
- **Database User**: User with CDC privileges (e.g., `cdc_user`)
- **Database Password**: User password
- **Server Name**: Logical server name (e.g., `rhwdev`)
- **Log Mining Strategy**: Select strategy (e.g., `redo_log_catalog`)
- **Topic Prefix**: Kafka topic prefix (e.g., `rh-79`)
- **Kafka Bootstrap Servers**: Kafka cluster (e.g., `localhost:9092`)
- **Schema History Topic**: Topic for schema history (e.g., `rh-79-cdc-history-pub-only`)

**Optional Fields:**
- **Log Mining Username**: If different from database user
- **Schema Include List**: Comma-separated schemas (e.g., `PUB`)
- **Table Include List**: Comma-separated tables (e.g., `PUB.DCS_PRODUCT,PUB.DCS_SKU`)

4. Click "🚀 Create Connector"
5. Wait for confirmation message

### PostgreSQL Example

Similar process, but with PostgreSQL-specific options:
- **Plugin Name**: `pgoutput` (default), `decoderbufs`, or `wal2json`
- **Replication Slot Name**: Logical replication slot name
- **Database Port**: Default `5432`

### MySQL Example

MySQL-specific options:
- **Server ID**: Unique numeric ID for the MySQL server
- **Database Port**: Default `3306`

### SQL Server Example

SQL Server-specific options:
- **Database Names**: Comma-separated list of databases
- **Database Port**: Default `1433`

## Managing Connectors

### View All Connectors

1. Go to "CDC Setup" → "📋 Manage Connectors" tab
2. View all configured connectors with:
   - Connector name
   - Current status (RUNNING, PAUSED, FAILED, etc.)
   - Worker information
   - Expandable details

### Check Connector Status

Status is automatically displayed for each connector:
- 🟢 **RUNNING**: Connector is active and processing
- 🟡 **PAUSED**: Connector is paused
- 🔴 **FAILED**: Connector has errors
- ⚫ **UNASSIGNED**: Connector not assigned to a worker

Click on a connector's expandable section to view detailed status information including:
- Connector state
- Task states
- Worker information
- Error messages (if any)

### Delete a Connector

1. Find the connector in the "Manage Connectors" tab
2. Click the 🗑️ delete button
3. Confirm deletion by clicking again
4. Connector will be deleted and removed from the list

**⚠️ Warning**: Deletion is permanent. Make sure you want to remove the connector.

## API Integration

The UI communicates with the FastAPI backend, which proxies requests to Kafka Connect REST API. This provides:

- **Security**: Centralized authentication/authorization (can be added)
- **Error Handling**: User-friendly error messages
- **Logging**: All operations are logged
- **Validation**: Input validation before sending to Kafka Connect

## Example: Oracle Connector Configuration

Based on your example, here's the equivalent configuration via the UI:

**Connector Name**: `rh-79-pub-cdc`

**Configuration**:
```json
{
  "connector.class": "io.debezium.connector.oracle.OracleConnector",
  "tasks.max": "1",
  "database.hostname": "10.0.0.79",
  "database.port": "1521",
  "database.user": "cdc_user",
  "database.password": "Oracle1",
  "database.dbname": "RHWDEV",
  "database.server.name": "rhwdev",
  "log.mining.strategy": "redo_log_catalog",
  "log.mining.username": "CDC_USER",
  "snapshot.mode": "no_data",
  "schema.include.list": "PUB",
  "table.include.list": "PUB.EPUB_PROJECT,PUB.AVM_DEVLINE,PUB.EPUB_PR_HISTORY,PUB.DPI_USER,PUB.DCS_CATEGORY,PUB.DCS_PRODUCT,PUB.RH_PRODUCT,PUB.DCS_SKU,PUB.DCS_LOCATION,PUB.SITE_CONFIGURATION,PUB.RH_PROMOTION_DISPLAY,PUB.RHDC_CONTENT_ITEM",
  "topic.prefix": "rh-79",
  "schema.history.internal.kafka.bootstrap.servers": "localhost:9092",
  "schema.history.internal.kafka.topic": "rh-79-cdc-history-pub-only",
  "schema.history.internal.store.only.captured.tables.ddl": "true",
  "schema.history.internal.store.only.captured.databases.ddl": "true"
}
```

All of these fields are available in the Oracle connector form!

## Troubleshooting

### Connector Creation Fails

1. **Check Kafka Connect**: Ensure Kafka Connect is running on the configured port
2. **Verify Database Connection**: Test database connectivity separately
3. **Check Logs**: Review API logs for detailed error messages
4. **Validate Configuration**: Ensure all required fields are filled

### Status Not Available

- Kafka Connect API might be unreachable
- Check network connectivity
- Verify Kafka Connect URL in configuration

### Connector Shows as FAILED

1. Click on connector details to see error messages
2. Check Kafka Connect logs
3. Verify database credentials
4. Ensure database user has necessary privileges
5. Check that required database features are enabled (e.g., Oracle redo logs, PostgreSQL logical replication)

## Database-Specific Prerequisites

### Oracle
- Redo log mining enabled
- Database user with `LOGMINING` privileges
- Archive log mode enabled

### PostgreSQL
- `wal_level = logical` in postgresql.conf
- Logical replication plugin installed (pgoutput, decoderbufs, or wal2json)
- Replication slot permissions

### MySQL
- Binary logging enabled (`log_bin = ON`)
- `binlog_format = ROW`
- User with `REPLICATION SLAVE` privilege

### SQL Server
- CDC enabled on database
- SQL Agent running
- Appropriate permissions

## Next Steps

- **Add Authentication**: Secure the API endpoints
- **Add Monitoring**: Integrate with monitoring systems
- **Add Alerts**: Set up alerts for connector failures
- **Add Templates**: Save and reuse connector configurations
- **Add Validation**: Validate database connectivity before creating connector

## Support

For issues or questions:
1. Check the API logs
2. Review Kafka Connect logs
3. Verify configuration files
4. Test database connectivity separately

