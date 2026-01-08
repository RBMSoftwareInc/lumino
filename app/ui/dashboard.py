import streamlit as st
from streamlit_option_menu import option_menu
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# ---------------- PAGE SETUP ----------------
# Check if setup is complete to determine page title
setup_complete = st.session_state.get('setup_complete', False)
page_title = "RBM Lumino" if not setup_complete else "RBM Lumino - Validation Console"

st.set_page_config(
    page_title=page_title,
    page_icon="🔌" if not setup_complete else "🔍",
    layout="wide",
    initial_sidebar_state="collapsed" if not setup_complete else "expanded"
)

# ---------------- CUSTOM STYLE ----------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
@import url('https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.0/font/bootstrap-icons.css');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #ffffff;
    color: #333333;
}

h1, h2, h3 {
    color: #111111;
    font-weight: 600;
}

.section-divider {
    border-bottom: 1px solid #eee;
    margin: 2em 0;
}

.badge {
    border-radius: 6px;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 500;
    display: inline-block;
}

.badge-success {
    background: #E6F4EA;
    color: #1B7D2B;
}

.badge-fail {
    background: #FEECEC;
    color: #C91C1C;
}

.badge-warn {
    background: #FFF5E0;
    color: #A35B00;
}

.metric-card {
    background: #f8f9fa;
    padding: 1.5rem;
    border-radius: 8px;
    border-left: 4px solid #4A4AE8;
}

.section-header {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 1rem;
}

tr:hover {
    background-color: #f5f5f5 !important;
}
</style>
""", unsafe_allow_html=True)

# ---------------- SESSION STATE INITIALIZATION ----------------
if 'environment' not in st.session_state:
    st.session_state.environment = "Dev"
if 'last_refresh' not in st.session_state:
    st.session_state.last_refresh = datetime.now()
if 'setup_complete' not in st.session_state:
    # Check if setup has been completed (could check a config file or database)
    st.session_state.setup_complete = False  # Set to True after first setup

# ---------------- CHECK SETUP STATUS FIRST ----------------
# Check if setup is complete - if not, show setup wizard BEFORE sidebar
if not st.session_state.get('setup_complete', False):
    # Hide sidebar for full-page wizard
    st.markdown("""
    <style>
        section[data-testid="stSidebar"] {
            display: none !important;
        }
        .main .block-container {
            padding-left: 3rem !important;
            padding-right: 3rem !important;
            padding-top: 2rem !important;
            max-width: 100% !important;
        }
        header[data-testid="stHeader"] {
            display: none !important;
        }
    </style>
    """, unsafe_allow_html=True)
    
    # Get BASE_URL for wizard
    BASE_URL = None
    try:
        api_secrets = st.secrets.get('api', {})
        if api_secrets and isinstance(api_secrets, dict) and 'BASE_URL' in api_secrets:
            BASE_URL = api_secrets['BASE_URL']
    except Exception:
        pass
    
    if not BASE_URL:
        env_urls = {
            "Dev": "http://localhost:8000",
            "Staging": "https://staging.api.lumino.io",
            "Prod": "https://api.lumino.io"
        }
        BASE_URL = env_urls.get(st.session_state.environment, "http://localhost:8000")
    
    try:
        from app.ui.components import setup_wizard
        if BASE_URL:
            setup_wizard.render_setup_wizard(BASE_URL)
        else:
            st.error("⚠️ Base URL not configured. Please set up your API base URL.")
            st.info("Configure BASE_URL in secrets or environment variables.")
    except ImportError as e:
        st.error(f"❌ Failed to import setup wizard: {str(e)}")
        st.exception(e)
    except Exception as e:
        st.error(f"❌ Error loading setup wizard: {str(e)}")
        st.exception(e)
        st.info("If this persists, please check the setup_wizard.py file exists in app/ui/components/")
    
    st.stop()  # Stop execution here, don't show main dashboard or sidebar

# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.markdown("### 🔍 Lumino Validation Console")
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Environment Switcher
    st.session_state.environment = st.selectbox(
        "Environment",
        ["Dev", "Staging", "Prod"],
        index=["Dev", "Staging", "Prod"].index(st.session_state.environment)
    )
    
    # Try to get from secrets first (for Streamlit Cloud), then use environment-based URLs
    # Note: st.secrets raises StreamlitSecretNotFoundError if no secrets file exists, so wrap in try-except
    BASE_URL = None
    try:
        # Access secrets - this will raise StreamlitSecretNotFoundError if no secrets file exists
        api_secrets = st.secrets.get('api', {})
        if api_secrets and isinstance(api_secrets, dict) and 'BASE_URL' in api_secrets:
            BASE_URL = api_secrets['BASE_URL']
    except Exception:
        # Secrets not configured or not available, will use default below
        pass
    
    if not BASE_URL:
        env_urls = {
            "Dev": "http://localhost:8000",
            "Staging": "https://staging.api.lumino.io",
            "Prod": "https://api.lumino.io"
        }
        BASE_URL = env_urls[st.session_state.environment]
    st.markdown(f"**Base URL:** `{BASE_URL}`")
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Navigation Menu (only shown after setup is complete)
    selected = option_menu(
        menu_title="Navigation",
        options=["Dashboard", "CDC Management", "CDC Monitoring", "Stats & Trends", "Configuration", "Notifications"],
        icons=["house-fill", "database-fill", "arrow-repeat", "bar-chart-fill", "gear-fill", "envelope-fill"],
        menu_icon="cast",
        default_index=0,
    )
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Auto-refresh toggle
    auto_refresh = st.checkbox("Auto-refresh (30s)", value=False)
    if st.button("🔄 Refresh Now"):
        st.session_state.last_refresh = datetime.now()
        st.rerun()
    
    st.caption(f"Last refresh: {st.session_state.last_refresh.strftime('%H:%M:%S')}")

# ---------------- UTILITY FUNCTIONS ----------------
def fetch_json(endpoint, method="GET", payload=None, silent_404=False):
    """Fetch data from API endpoints with error handling
    
    Args:
        endpoint: API endpoint path
        method: HTTP method (GET or POST)
        payload: Request payload for POST requests
        silent_404: If True, don't log 404 errors (useful for optional resources)
    """
    try:
        if method == "GET":
            response = requests.get(f"{BASE_URL}{endpoint}", timeout=5)
        else:
            response = requests.post(f"{BASE_URL}{endpoint}", json=payload, timeout=5)
        
        if response.status_code == 200:
            return response.json()
        elif response.status_code == 404 and silent_404:
            # Silently return None for 404s when requested
            return None
        # For other status codes, return None without logging (they're handled by the caller)
        return None
    except Exception as e:
        # Only log non-404 errors, or if silent_404 is False
        if not silent_404:
            # Don't show error for expected 404s (will be logged by server anyway)
            pass
        return None

def time_ago(timestamp_str):
    """Convert timestamp to human-readable 'time ago' format"""
    try:
        timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        delta = datetime.now() - timestamp.replace(tzinfo=None)
        
        if delta.seconds < 60:
            return f"{delta.seconds}s ago"
        elif delta.seconds < 3600:
            return f"{delta.seconds // 60}m ago"
        elif delta.seconds < 86400:
            return f"{delta.seconds // 3600}h ago"
        else:
            return f"{delta.days}d ago"
    except:
        return "N/A"

def render_badge(status):
    """Render colored status badges"""
    if status in ["Pass", "Active", "Sent", "✅"]:
        return f'<span class="badge badge-success">{status}</span>'
    elif status in ["Fail", "Inactive", "Failed", "❌"]:
        return f'<span class="badge badge-fail">{status}</span>'
    else:
        return f'<span class="badge badge-warn">{status}</span>'

# ================ PAGE: DASHBOARD ================
if selected == "Dashboard":
    st.markdown("<h1 style='text-align:center;'>📊 Validation Dashboard</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center;font-weight:400;color:#666;'>Real-Time Data Integrity Metrics</h3>", unsafe_allow_html=True)
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Validation Summary Metrics
    summary = fetch_json("/stats") or {"total": 12408, "pass_rate": 97.4, "failures": 318}
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("✅ Total Validations", f"{summary['total']:,}")
    with col2:
        st.metric("📈 Pass Rate", f"{summary['pass_rate']}%", delta=f"{summary['pass_rate'] - 95:.1f}%")
    with col3:
        st.metric("❌ Failure Count", summary['failures'], delta=-12, delta_color="inverse")
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Recent Validations Table
    st.markdown("<div class='section-header'><i class='bi bi-table'></i><h3>Recent Validations</h3></div>", unsafe_allow_html=True)
    
    validations = fetch_json("/validations") or [
        {"project_id": "PRJ-1001", "status": "Pass", "timestamp": str(datetime.now()), "failed_rules": "-"},
        {"project_id": "PRJ-1002", "status": "Fail", "timestamp": str(datetime.now()), "failed_rules": "SKU Code Missing"},
        {"project_id": "PRJ-1003", "status": "Pass", "timestamp": str(datetime.now()), "failed_rules": "-"},
        {"project_id": "PRJ-1004", "status": "Fail", "timestamp": str(datetime.now()), "failed_rules": "Inventory Mismatch"},
    ]
    
    for val in validations:
        val['status_badge'] = val['status']
    
    df = pd.DataFrame(validations)
    st.dataframe(df[['project_id', 'status', 'timestamp', 'failed_rules']], width='stretch', hide_index=True)
    
    # Expandable Details
    st.markdown("<div class='section-header'><i class='bi bi-eye'></i><h3>Validation Details</h3></div>", unsafe_allow_html=True)
    for val in validations[:3]:
        with st.expander(f"{val['project_id']} - {val['status']}"):
            # Only fetch details if we got validations from API (not mock data)
            # Use silent_404=True to avoid logging 404s for mock data
            details = fetch_json(f"/validation/{val['project_id']}", silent_404=True)
            if details is None:
                # Use fallback data for mock entries or when API returns 404
                details = [
                    {"rule": "SKU Non-null Check", "expectation": "expect_column_values_to_not_be_null", "result": "PASS"},
                    {"rule": "Price Range Validation", "expectation": "expect_column_values_to_be_between", "result": "FAIL"}
                ]
            st.table(pd.DataFrame(details))

# ================ PAGE: CDC MANAGEMENT ================
elif selected == "CDC Management":
    from app.ui.components import cdc_setup
    cdc_setup.render_cdc_setup_page(BASE_URL)

# ================ PAGE: CDC MONITORING ================
elif selected == "CDC Monitoring":
    st.markdown("<h1 style='text-align:center;'>🔄 CDC Monitoring & Diagnostics</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center;font-weight:400;color:#666;'>Kafka & Change Data Capture Insights</h3>", unsafe_allow_html=True)
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # 1. Kafka Topic Listing
    st.markdown("<div class='section-header'><i class='bi bi-list-ul'></i><h3>Kafka Topics</h3></div>", unsafe_allow_html=True)
    topics = fetch_json("/cdc/topics") or [
        {"topic": "product_changes", "consumer_group": "cdc-consumer-1", "sink_routing": "Active", "status": "Active"},
        {"topic": "inventory_updates", "consumer_group": "cdc-consumer-2", "sink_routing": "Active", "status": "Active"},
        {"topic": "pricing_events", "consumer_group": "cdc-consumer-3", "sink_routing": "Inactive", "status": "Warning"},
    ]
    st.dataframe(pd.DataFrame(topics), width='stretch', hide_index=True)
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # 2. Last Scan Timestamp
    st.markdown("<div class='section-header'><i class='bi bi-clock-history'></i><h3>Last Scan Timestamps</h3></div>", unsafe_allow_html=True)
    last_scans = fetch_json("/cdc/last-scan") or [
        {"topic": "product_changes", "last_message": str(datetime.now() - timedelta(minutes=2))},
        {"topic": "inventory_updates", "last_message": str(datetime.now() - timedelta(minutes=5))},
        {"topic": "pricing_events", "last_message": str(datetime.now() - timedelta(hours=1))},
    ]
    
    for scan in last_scans:
        scan['time_ago'] = time_ago(scan['last_message'])
    
    st.dataframe(pd.DataFrame(last_scans)[['topic', 'last_message', 'time_ago']], width='stretch', hide_index=True)
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # 3. Message Volume Metrics
    st.markdown("<div class='section-header'><i class='bi bi-speedometer2'></i><h3>Message Volume</h3></div>", unsafe_allow_html=True)
    
    volume_data = fetch_json("/cdc/message-volume") or {
        "product_changes": {"5min": 1245, "1hour": 14230, "24hour": 287400},
        "inventory_updates": {"5min": 890, "1hour": 10200, "24hour": 198600},
        "pricing_events": {"5min": 23, "1hour": 145, "24hour": 2340}
    }
    
    col1, col2, col3 = st.columns(3)
    for idx, (topic, volumes) in enumerate(volume_data.items()):
        with [col1, col2, col3][idx]:
            st.markdown(f"**{topic}**")
            st.metric("Last 5 min", f"{volumes['5min']:,}", delta=f"+{volumes['5min'] // 10}")
            st.metric("Last 1 hour", f"{volumes['1hour']:,}")
            st.metric("Last 24 hours", f"{volumes['24hour']:,}")
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # 4. CDC Operation Breakdown
    st.markdown("<div class='section-header'><i class='bi bi-pie-chart'></i><h3>CDC Operation Breakdown</h3></div>", unsafe_allow_html=True)
    
    operations = fetch_json("/cdc/operations") or [
        {"timestamp": "2025-10-24 00:00", "CREATE": 120, "UPDATE": 450, "DELETE": 30},
        {"timestamp": "2025-10-24 01:00", "CREATE": 135, "UPDATE": 480, "DELETE": 25},
        {"timestamp": "2025-10-24 02:00", "CREATE": 98, "UPDATE": 510, "DELETE": 18},
        {"timestamp": "2025-10-24 03:00", "CREATE": 142, "UPDATE": 495, "DELETE": 22},
    ]
    
    ops_df = pd.DataFrame(operations)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=ops_df['timestamp'], y=ops_df['CREATE'], name='CREATE', marker_color='#1B7D2B'))
    fig.add_trace(go.Bar(x=ops_df['timestamp'], y=ops_df['UPDATE'], name='UPDATE', marker_color='#4A4AE8'))
    fig.add_trace(go.Bar(x=ops_df['timestamp'], y=ops_df['DELETE'], name='DELETE', marker_color='#C91C1C'))
    fig.update_layout(barmode='stack', title="CDC Operations Over Time", xaxis_title="Time", yaxis_title="Count")
    st.plotly_chart(fig, width='stretch')
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # 5. Error Log Summary
    st.markdown("<div class='section-header'><i class='bi bi-exclamation-triangle'></i><h3>Error Log</h3></div>", unsafe_allow_html=True)
    
    errors = fetch_json("/cdc/errors") or [
        {"timestamp": str(datetime.now()), "topic": "pricing_events", "error_type": "Connection Timeout", "message": "Failed to connect to Kafka broker"},
        {"timestamp": str(datetime.now()), "topic": "inventory_updates", "error_type": "Deserialization Error", "message": "Invalid JSON format in message payload"},
    ]
    
    st.dataframe(pd.DataFrame(errors), width='stretch', hide_index=True)
    
    for error in errors:
        with st.expander(f"🔴 {error['error_type']} - {error['topic']}"):
            st.code(error['message'], language=None)
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # 6. Consumer Lag
    st.markdown("<div class='section-header'><i class='bi bi-arrow-down-circle'></i><h3>Consumer Lag (Optional)</h3></div>", unsafe_allow_html=True)
    
    lag_data = fetch_json("/cdc/consumer-lag") or [
        {"topic": "product_changes", "partition": 0, "lag": 12, "status": "Healthy"},
        {"topic": "product_changes", "partition": 1, "lag": 245, "status": "Warning"},
        {"topic": "inventory_updates", "partition": 0, "lag": 5, "status": "Healthy"},
    ]
    
    st.dataframe(pd.DataFrame(lag_data), width='stretch', hide_index=True)

# ================ PAGE: STATS & TRENDS ================
elif selected == "Stats & Trends":
    st.markdown("<h1 style='text-align:center;'>📊 Stats & Trends</h1>", unsafe_allow_html=True)
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    stats_data = fetch_json("/stats") or {
        "pass_fail_trend": [
            {"date": "2025-10-20", "pass_rate": 96.2},
            {"date": "2025-10-21", "pass_rate": 97.1},
            {"date": "2025-10-22", "pass_rate": 96.8},
            {"date": "2025-10-23", "pass_rate": 97.4},
        ],
        "distribution": [
            {"type": "Product", "count": 4200},
            {"type": "Inventory", "count": 3600},
            {"type": "Pricing", "count": 2100}
        ],
        "file_sizes": [{"size_mb": i * 2.5} for i in range(1, 21)]
    }
    
    # Pass/Fail Trend
    st.markdown("### 📈 Pass Rate Trend")
    trend_df = pd.DataFrame(stats_data["pass_fail_trend"])
    fig1 = px.line(trend_df, x="date", y="pass_rate", markers=True, title="Validation Pass Rate Over Time")
    fig1.update_traces(line_color='#4A4AE8')
    st.plotly_chart(fig1, width='stretch')
    
    # Asset Distribution
    st.markdown("### 🧩 Asset Type Distribution")
    dist_df = pd.DataFrame(stats_data["distribution"])
    fig2 = px.pie(dist_df, values="count", names="type", title="Distribution by Asset Type")
    st.plotly_chart(fig2, width='stretch')
    
    # File Size Histogram
    st.markdown("### 📦 File Size Distribution")
    files_df = pd.DataFrame(stats_data["file_sizes"])
    fig3 = px.histogram(files_df, x="size_mb", nbins=15, title="File Size Distribution (MB)")
    st.plotly_chart(fig3, width='stretch')

# ================ PAGE: CONFIGURATION ================
elif selected == "Configuration":
    st.markdown("<h1 style='text-align:center;'>⚙️ Configuration</h1>", unsafe_allow_html=True)
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Manual Validation Trigger
    st.markdown("### 🚀 Manual Validation Trigger")
    with st.form("trigger_form"):
        col1, col2 = st.columns(2)
        with col1:
            project_id = st.text_input("Project ID", placeholder="PRJ-1234")
            asset_type = st.selectbox("Asset Type", ["Product", "Inventory", "Pricing", "Customer"])
        with col2:
            file_upload = st.file_uploader("Optional File Upload", type=["csv", "json", "xlsx"])
        
        submit = st.form_submit_button("▶️ Run Validation")
        
        if submit:
            with st.spinner("Submitting validation request..."):
                payload = {"project_id": project_id, "asset_type": asset_type}
                files = {"file": file_upload.getvalue()} if file_upload else None
                
                try:
                    resp = requests.post(f"{BASE_URL}/validate", data=payload, files=files, timeout=10)
                    if resp.status_code == 200:
                        st.success("✅ Validation started successfully!")
                    else:
                        st.error(f"❌ Validation failed (Status {resp.status_code})")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Expectation Editor
    st.markdown("### 📝 Expectation Editor")
    with st.form("expectation_form"):
        col1, col2 = st.columns(2)
        with col1:
            column = st.text_input("Column Name", placeholder="product_sku")
            rule_type = st.selectbox("Expectation Type", [
                "expect_column_values_to_not_be_null",
                "expect_column_values_to_be_unique",
                "expect_column_values_to_be_between",
                "expect_column_values_to_match_regex"
            ])
        with col2:
            params = st.text_area("Parameters (JSON)", placeholder='{"min_value": 0, "max_value": 1000}')
        
        submit_rule = st.form_submit_button("➕ Add Expectation")
        
        if submit_rule:
            try:
                payload = {"column": column, "type": rule_type, "parameters": params}
                resp = requests.post(f"{BASE_URL}/expectation", json=payload, timeout=10)
                if resp.status_code == 200:
                    st.success("✅ Expectation added successfully!")
                else:
                    st.error(f"❌ Failed to add expectation (Status {resp.status_code})")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")

# ================ PAGE: NOTIFICATIONS ================
elif selected == "Notifications":
    st.markdown("<h1 style='text-align:center;'>📧 Notification Log</h1>", unsafe_allow_html=True)
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    notifications = fetch_json("/notifications") or [
        {"type": "Slack", "recipient": "@qa_team", "status": "Sent", "timestamp": str(datetime.now()), "message": "Validation batch completed successfully"},
        {"type": "Email", "recipient": "dev@lumino.io", "status": "Failed", "timestamp": str(datetime.now()), "message": "Connection timeout during notification delivery"},
        {"type": "Slack", "recipient": "@data_team", "status": "Sent", "timestamp": str(datetime.now()), "message": "High failure rate detected in pricing validations"},
        {"type": "Email", "recipient": "ops@lumino.io", "status": "Sent", "timestamp": str(datetime.now()), "message": "CDC consumer lag warning for inventory_updates topic"},
    ]
    
    st.dataframe(pd.DataFrame(notifications), width='stretch', hide_index=True)
    
    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)
    
    # Notification Details
    st.markdown("### 📬 Recent Notifications")
    for notif in notifications[:5]:
        status_color = "#E6F4EA" if notif['status'] == "Sent" else "#FEECEC"
        st.markdown(f"""
        <div style='background:{status_color};padding:1rem;border-radius:6px;margin-bottom:0.5rem;'>
            <strong>{notif['type']}</strong> → {notif['recipient']}<br>
            <small>{notif['timestamp']}</small><br>
            {notif['message']}
        </div>
        """, unsafe_allow_html=True)

# ---------------- AUTO-REFRESH ----------------
if auto_refresh:
    time.sleep(30)
    st.session_state.last_refresh = datetime.now()
    st.rerun()
