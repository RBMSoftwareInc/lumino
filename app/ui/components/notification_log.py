import streamlit as st
import pandas as pd
import requests

def render_notification_log():
    res = requests.get("http://localhost:8000/notifications")
    data = pd.DataFrame(res.json())
    st.markdown("### 📬 Notification History")
    st.dataframe(data, width='stretch')
