import streamlit as st

def render_env_switcher():
    env = st.selectbox("Active Environment", ["dev", "staging", "prod"])
    st.markdown(f"**Current Config:** `{env}`")
    st.markdown("- Kafka Topic: `rh-79.PUB.DCS_PRODUCT`")
    st.markdown("- GX Suite: `lumino_asset_suite`")
    st.markdown("- Sink: `Postgres`")
