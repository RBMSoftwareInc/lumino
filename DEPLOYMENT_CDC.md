# CDC Deployment Guide - VPN & Infrastructure Considerations

This guide addresses deployment considerations for CDC (Change Data Capture) setup, particularly when databases are hosted in AWS and accessible via VPN.

## Overview

Lumino's CDC setup wizard provides a comprehensive interface for configuring Debezium connectors. This document covers:

1. **VPN Connectivity** - Accessing AWS-hosted databases via VPN
2. **Streamlit Cloud Deployment** - Limitations and alternatives
3. **Kafka Connector Management** - Running connectors inline vs. separate infrastructure
4. **Network Architecture** - Best practices for production deployments

## VPN Connectivity & Streamlit Cloud

### ⚠️ Important Limitation

**Streamlit Cloud cannot access resources behind VPNs**. Streamlit Cloud runs in a managed environment and cannot establish VPN connections to your client's AWS infrastructure.

### Solutions for VPN-Protected Databases

#### Option 1: Self-Hosted Deployment (Recommended)

Deploy Lumino on infrastructure that can access the VPN:

**Platforms that support VPN:**
- **AWS EC2** - Deploy Lumino on EC2 instance in same VPC or with VPN access
- **Azure VM** - Similar to EC2, supports VPN connections
- **Google Cloud Compute Engine** - Supports VPN connectivity
- **On-Premises Server** - Full control over network configuration
- **Docker Container** - Deploy on infrastructure with VPN access

**Benefits:**
- ✅ Full VPN connectivity
- ✅ Direct database access
- ✅ Better security (no public exposure)
- ✅ Lower latency

**Example: AWS EC2 Deployment**

```bash
# 1. Launch EC2 instance in VPC with VPN access
# 2. Install dependencies
sudo yum install python3-pip docker -y

# 3. Clone and setup Lumino
git clone <your-repo>
cd Lumino
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. Configure VPN (if needed)
# Setup VPN client on EC2 instance

# 5. Run application
uvicorn app.api.main:app --host 0.0.0.0 --port 8000
streamlit run streamlit_app.py --server.port 8501
```

#### Option 2: Reverse Proxy / API Gateway

Create a proxy service that:
1. Runs on infrastructure with VPN access
2. Exposes API endpoints for database operations
3. Streamlit Cloud calls these APIs instead of direct DB access

**Architecture:**
```
Streamlit Cloud → API Gateway (with VPN) → AWS Database
```

#### Option 3: Database Proxy / Connection Pooler

Use AWS RDS Proxy or similar:
- Provides connection pooling
- Can be accessed from Streamlit Cloud (if configured with public endpoint)
- Adds security layer

**Note:** This still requires network connectivity, which may not work with VPN-only databases.

## Kafka Connector Management

### Can Kafka Run Inline with the Web App?

**Short Answer:** Not recommended for production, but possible for development.

### Option 1: Separate Kafka Connect Cluster (Recommended)

**Architecture:**
```
Lumino Web App (Streamlit/FastAPI)
    ↓ (REST API calls)
Kafka Connect Cluster (Separate infrastructure)
    ↓ (Debezium connectors)
Source Database
    ↓ (Change events)
Kafka Brokers
```

**Benefits:**
- ✅ Separation of concerns
- ✅ Scalability
- ✅ Better resource management
- ✅ Can run on infrastructure with VPN access

**Deployment:**
```bash
# Kafka Connect runs separately
# Configured via REST API (port 8083)
# Lumino calls this API to manage connectors
```

### Option 2: Embedded Kafka Connect (Development Only)

For development/testing, you can run Kafka Connect in the same process:

**Limitations:**
- ❌ Not recommended for production
- ❌ Resource intensive
- ❌ Harder to scale
- ❌ Process management complexity

**If you must embed:**

```python
# app/core/kafka_connect_embedded.py
import subprocess
import threading

def start_embedded_kafka_connect():
    """Start Kafka Connect in embedded mode (development only)"""
    # This would require Kafka Connect JAR files
    # Not recommended for production
    pass
```

### Option 3: Docker Compose (Local Development)

For local development with VPN:

```yaml
# docker-compose.yml
version: '3.8'
services:
  lumino-api:
    build: .
    ports:
      - "8000:8000"
    network_mode: host  # Allows VPN access
    volumes:
      - ./app:/app
  
  lumino-ui:
    build: .
    command: streamlit run streamlit_app.py
    ports:
      - "8501:8501"
    network_mode: host
  
  kafka-connect:
    image: debezium/connect:latest
    ports:
      - "8083:8083"
    network_mode: host
    environment:
      - BOOTSTRAP_SERVERS=localhost:9092
```

## Network Architecture Recommendations

### Production Architecture

```
┌─────────────────┐
│  Client VPN     │
│  (AWS Database) │
└────────┬────────┘
         │
         │ VPN Connection
         │
┌────────▼─────────────────────────┐
│  Lumino Infrastructure            │
│  (EC2/Azure VM/On-Prem)          │
│                                   │
│  ┌────────────┐  ┌─────────────┐ │
│  │ Streamlit  │  │ FastAPI     │ │
│  │ Dashboard  │  │ Backend     │ │
│  └─────┬──────┘  └──────┬──────┘ │
│        │                 │        │
│        └────────┬────────┘        │
│                 │                  │
│        ┌────────▼────────┐        │
│        │ Kafka Connect   │        │
│        │ REST API        │        │
│        └────────┬────────┘        │
└─────────────────┼─────────────────┘
                  │
         ┌────────▼────────┐
         │ Kafka Connect   │
         │ Cluster         │
         │ (Separate)      │
         └────────┬────────┘
                  │
         ┌────────▼────────┐
         │ Kafka Brokers   │
         └─────────────────┘
```

### Development Architecture (Local with VPN)

```
Developer Machine
    │
    ├─ VPN Client (Connected)
    │
    ├─ Lumino App (localhost:8501)
    │
    ├─ FastAPI (localhost:8000)
    │
    └─ Kafka Connect (localhost:8083)
         │
         └─→ AWS Database (via VPN)
```

## Setup Wizard Flow

The setup wizard (first-time setup) includes:

1. **Database Configuration**
   - Database type selection
   - Connection details
   - Database-specific settings (Oracle log mining, PostgreSQL plugins, etc.)

2. **Connection Testing**
   - Real-time connection validation
   - Error messages and troubleshooting tips
   - Server version detection

3. **Kafka Configuration**
   - Kafka Connect REST API URL
   - Bootstrap servers
   - Topic naming

4. **Table Selection**
   - Browse available tables
   - Select tables for CDC monitoring
   - Schema filtering

5. **Review & Create**
   - Configuration summary
   - Connector creation
   - Success confirmation

## Deployment Checklist

### For VPN-Protected Databases:

- [ ] Deploy Lumino on infrastructure with VPN access (EC2, Azure VM, etc.)
- [ ] Configure VPN client on deployment infrastructure
- [ ] Test VPN connectivity before deployment
- [ ] Configure firewall rules for database access
- [ ] Set up Kafka Connect cluster (separate from web app)
- [ ] Configure Kafka Connect REST API endpoint
- [ ] Test connector creation via API
- [ ] Set up monitoring and logging

### For Public Databases:

- [ ] Use Streamlit Cloud or similar platform
- [ ] Configure database security groups/firewalls
- [ ] Use SSL/TLS for database connections
- [ ] Set up Kafka Connect (cloud-hosted or separate)
- [ ] Configure API endpoints

## Security Considerations

1. **Credentials Management**
   - Use environment variables or secrets management
   - Never hardcode credentials
   - Rotate credentials regularly

2. **Network Security**
   - Use VPN for database access
   - Implement firewall rules
   - Use private subnets when possible

3. **API Security**
   - Add authentication to FastAPI endpoints
   - Use HTTPS for all connections
   - Implement rate limiting

4. **Kafka Security**
   - Use SASL/SSL for Kafka connections
   - Secure Kafka Connect REST API
   - Implement access controls

## Troubleshooting

### Connection Issues

**Problem:** Cannot connect to database from Streamlit Cloud
**Solution:** Deploy on infrastructure with VPN access (EC2, etc.)

**Problem:** Connection timeout
**Solution:** 
- Verify VPN is active
- Check firewall rules
- Verify database is accessible from deployment IP

**Problem:** Authentication failed
**Solution:**
- Verify credentials
- Check database user permissions
- Ensure user has CDC privileges

### Kafka Connect Issues

**Problem:** Cannot reach Kafka Connect API
**Solution:**
- Verify Kafka Connect is running
- Check network connectivity
- Verify REST API port (8083) is accessible

**Problem:** Connector creation fails
**Solution:**
- Check connector configuration
- Verify database connectivity from Kafka Connect
- Check Kafka Connect logs

## Next Steps

1. **Choose deployment platform** based on VPN requirements
2. **Set up infrastructure** with VPN access
3. **Deploy Lumino** application
4. **Configure Kafka Connect** cluster
5. **Run setup wizard** to configure first connector
6. **Test end-to-end** CDC pipeline
7. **Set up monitoring** and alerts

## Support

For deployment assistance:
- Review LOCAL_SETUP.md for local development
- Check CDC_SETUP_GUIDE.md for connector configuration
- Review API documentation at `/docs` endpoint

