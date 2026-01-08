import streamlit as st
import requests

def render_expectation_editor():
    st.markdown("### ⚙️ Add Expectation Rule")
    column = st.text_input("Column Name")
    rule_type = st.selectbox("Expectation Type", [
        "Not Null", "Unique", "In Set", "Regex Match", "Between", "Of Type"
    ])
    params = st.text_area("Parameters (JSON)", value='{}')

    if st.button("Add Rule"):
        payload = {
            "column": column,
            "type": rule_type,
            "params": params
        }
        res = requests.post("http://localhost:8000/expectation", json=payload)
        st.success(f"Rule added: {res.json()['rule']}")
