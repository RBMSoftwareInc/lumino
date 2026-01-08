import streamlit as st

def render_header():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@500;700&display=swap');
        h1 { font-family: 'Inter', sans-serif; font-size: 2.5rem; }
        </style>
    """, unsafe_allow_html=True)
    st.markdown("<h1>✨ Lumino Validation Console</h1>", unsafe_allow_html=True)
    st.markdown("Elegant, real-time data integrity for merchandiser workflows.")
