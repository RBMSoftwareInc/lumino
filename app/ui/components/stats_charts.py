import streamlit as st
import pandas as pd
import altair as alt
import requests

def render_stats():
    res = requests.get("http://localhost:8000/stats").json()
    if not res:
        st.info("No stats available yet.")
        return
    st.metric("Total Validations", res["total"])
    st.metric("Pass Rate", f"{res['pass_rate']}%")
    st.metric("Failures", res["failed"])
