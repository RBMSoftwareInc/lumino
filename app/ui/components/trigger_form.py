import streamlit as st

def render_trigger_form():
    project_id = st.text_input("Enter Project ID")
    asset_type = st.selectbox("Asset Type", ["image", "video", "pdf"])
    uploaded_file = st.file_uploader("Upload Excel (optional)", type=["xlsx", "csv"])

    if st.button("Run Validation"):
        st.success(f"Validation triggered for project {project_id}")
