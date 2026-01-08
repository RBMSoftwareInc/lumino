import streamlit as st
import pandas as pd
import requests

def render_validation_table():
    try:
        res = requests.get("http://localhost:8000/validations")
        res.raise_for_status()
        data = pd.DataFrame(res.json())
        st.dataframe(data, width='stretch')
    except Exception as e:
        st.error(f"Failed to load validations: {e}")
