# CDC Setup - Frequently Asked Questions

## VPN Connectivity & Streamlit Cloud

### ❌ Can Streamlit Cloud access databases behind VPN?

**No, Streamlit Cloud cannot access resources behind VPNs.**

Streamlit Cloud runs in a managed environment and **does not support VPN connections**. If your database is in AWS and only accessible via VPN, you have two options:

#### Option 1: Self-Hosted Deployment (Recommended)

Deploy Lumino on infrastructure that can access the VPN:

**Best Platforms:**
- **AWS EC2** - Deploy in same VPC or with VPN access
- **Azure VM** - Supports VPN connections
- **Google Cloud Compute Engine** - VPN support
- **On-Premises Server** - Full network control
- **Docker Container** - On infrastructure with VPN

**Steps:**
1. Launch EC2 instance (or similar)
2. Install VPN client on the instance
3. Connect to client VPN
4. Deploy Lumino on the instance
5. Access via public IP or load balancer

**Benefits:**
- ✅ Full VPN connectivity
- ✅ Direct database access
- ✅ Better security
- ✅ Lower latency

#### Option 2: Database Proxy / Public Endpoint

If possible, create a secure public endpoint:
- AWS RDS Proxy (if database can be made accessible)
- API Gateway with VPN backend
- Reverse proxy service

**Note:** This requires network architecture changes and may not be feasible for VPN-only databases.

## Kafka Connector Management

### Can Kafka Connect run inline with the Python webapp?

**Short Answer:** Technically possible but **not recommended for production**.

### Recommended Architecture

```
┌─────────────────────────┐
│  Lumino Web App         │
│  (Streamlit + FastAPI)  │
│                         │
│  - Manages connectors   │
│  - Via REST API calls   │
└───────────┬─────────────┘
            │
            │ HTTP REST API
            │ (port 8083)
            ▼
┌─────────────────────────┐
│  Kafka Connect Cluster │
│  (Separate Service)     │
│                         │
│  - Runs Debezium        │
│  - Manages connectors   │
│  - Connects to DB       │
└───────────┬─────────────┘
            │
            │ Change Events
            ▼
┌─────────────────────────┐
│  Kafka Brokers          │
└─────────────────────────┘
```

### Why Separate Kafka Connect?

1. **Resource Management**
   - Kafka Connect is Java-based, resource-intensive
   - Better to run on dedicated infrastructure
   - Can scale independently

2. **Network Access**
   - Kafka Connect needs VPN access (for your use case)
   - Can run on infrastructure with VPN
   - Web app can be anywhere (calls REST API)

3. **Reliability**
   - Separates concerns
   - Web app failures don't affect CDC
   - Connector failures don't crash web app

4. **Scalability**
   - Scale Kafka Connect separately
   - Run multiple connectors
   - Better resource utilization

### Deployment Options for Kafka Connect

#### Option 1: Docker Container (Recommended)

```bash
# Run Kafka Connect in Docker
docker run -d \
  --name kafka-connect \
  -p 8083:8083 \
  -e BOOTSTRAP_SERVERS=your-kafka:9092 \
  debezium/connect:latest
```

**Benefits:**
- Easy to deploy
- Can run on VPN-enabled infrastructure
- Isolated from web app

#### Option 2: Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kafka-connect
spec:
  replicas: 1
  template:
    spec:
      containers:
      - name: connect
        image: debezium/connect:latest
        ports:
        - containerPort: 8083
```

#### Option 3: Managed Service

- **Confluent Cloud** - Managed Kafka Connect
- **AWS MSK Connect** - Managed connectors
- **Azure Event Hubs** - With connectors

### How It Works

1. **Lumino Web App** (Streamlit/FastAPI)
   - User configures CDC via setup wizard
   - Web app calls Kafka Connect REST API
   - Creates/updates/deletes connectors

2. **Kafka Connect** (Separate Service)
   - Runs Debezium connectors
   - Connects to database (via VPN)
   - Captures change events
   - Publishes to Kafka topics

3. **Communication**
   - Web app → Kafka Connect: REST API (HTTP)
   - Kafka Connect → Database: Direct connection (via VPN)
   - Kafka Connect → Kafka: Producer connections

## Setup Wizard Flow

The new setup wizard (first-time setup) includes:

### Step 1: Database Configuration
- Select database type (Oracle, PostgreSQL, MySQL, SQL Server)
- Enter connection details
- Database-specific settings (log mining, plugins, etc.)

### Step 2: Connection Test
- **Real-time connection validation**
- Tests VPN connectivity (if applicable)
- Shows server version
- Error messages with troubleshooting

### Step 3: Kafka Configuration
- Kafka Connect REST API URL
- Bootstrap servers
- Topic naming conventions
- Schema history configuration

### Step 4: Table Selection
- Browse available tables from database
- Select tables for CDC monitoring
- Schema filtering
- Multi-select interface

### Step 5: Review & Create
- Configuration summary
- Connector creation
- Success confirmation

## Network Architecture for VPN Databases

### Recommended Setup

```
Client Network (AWS)
    │
    │ VPN Connection
    │
    ▼
┌─────────────────────────────┐
│  Deployment Infrastructure  │
│  (EC2/Azure VM/On-Prem)     │
│                             │
│  ┌──────────────┐           │
│  │ Lumino App   │           │
│  │ (Port 8501)  │           │
│  └──────┬───────┘           │
│         │                   │
│  ┌──────▼───────┐           │
│  │ FastAPI      │           │
│  │ (Port 8000)  │           │
│  └──────┬───────┘           │
│         │                   │
│  ┌──────▼───────┐           │
│  │ Kafka Connect│           │
│  │ REST API     │           │
│  │ (Port 8083)  │           │
│  └──────┬───────┘           │
└─────────┼───────────────────┘
          │
          │ HTTP API Calls
          │
┌─────────▼───────────────────┐
│  Kafka Connect Cluster      │
│  (Same or Separate Server)  │
│                             │
│  - Has VPN Access           │
│  - Connects to Database     │
│  - Runs Debezium           │
└─────────┬───────────────────┘
          │
          │ Direct DB Connection
          │ (via VPN)
          │
┌─────────▼───────────────────┐
│  AWS Database                │
│  (Behind VPN)                │
└──────────────────────────────┘
```

## Implementation Details

### Setup Wizard Integration

The setup wizard:
- ✅ Runs **automatically on first launch**
- ✅ **Not in sidebar** - it's a full-screen wizard
- ✅ Blocks access to main dashboard until complete
- ✅ Saves configuration to session state
- ✅ Can be reset if needed

### Connection Testing

The API endpoint `/cdc/test/connection`:
- Tests database connectivity
- Works through VPN (if API server has VPN access)
- Returns connection status and server version
- Provides helpful error messages

### Table Discovery

The API endpoint `/cdc/test/tables`:
- Queries database for available tables
- Filters by schema (if provided)
- Returns table metadata
- Used by setup wizard for table selection

## Production Recommendations

### For VPN-Protected Databases:

1. **Deploy on VPN-Enabled Infrastructure**
   - Use EC2, Azure VM, or on-premises
   - Install and configure VPN client
   - Test VPN connectivity before deployment

2. **Separate Kafka Connect**
   - Run Kafka Connect on same infrastructure (or separate with VPN)
   - Expose REST API (port 8083)
   - Secure with authentication

3. **Network Security**
   - Use private subnets when possible
   - Implement firewall rules
   - Use SSL/TLS for all connections

4. **Monitoring**
   - Monitor VPN connection status
   - Alert on connection failures
   - Track connector health

### For Public Databases:

1. **Use Streamlit Cloud** (if database is public)
2. **Secure database** with firewall rules
3. **Use SSL/TLS** for connections
4. **Deploy Kafka Connect** separately (cloud or on-prem)

## Quick Start for VPN Setup

```bash
# 1. Launch EC2 instance
# 2. Connect to instance
ssh -i key.pem ec2-user@your-instance

# 3. Install VPN client (example for OpenVPN)
sudo yum install openvpn -y

# 4. Configure VPN
sudo openvpn --config client.ovpn --daemon

# 5. Verify VPN connection
ping database-hostname

# 6. Deploy Lumino
git clone <repo>
cd Lumino
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 7. Start services
# Terminal 1: API
uvicorn app.api.main:app --host 0.0.0.0 --port 8000

# Terminal 2: Dashboard
streamlit run streamlit_app.py --server.port 8501

# Terminal 3: Kafka Connect (Docker)
docker run -d -p 8083:8083 \
  -e BOOTSTRAP_SERVERS=your-kafka:9092 \
  debezium/connect:latest
```

## Summary

✅ **Setup Wizard**: Now runs on first launch (not in sidebar)
✅ **Connection Testing**: Real-time database connection validation
✅ **Table Selection**: Browse and select tables for CDC
✅ **VPN Support**: Deploy on infrastructure with VPN access
✅ **Kafka Management**: Separate Kafka Connect (recommended) or inline (dev only)
✅ **Production Ready**: Comprehensive setup flow for enterprise use

The setup wizard provides a complete, production-grade interface for configuring CDC pipelines, with proper handling of VPN connectivity requirements.

