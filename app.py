import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="PMI BC Chapter — Membership Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load custom CSS
with open("assets/style.css") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.sidebar.title("PMI BC Chapter")
st.sidebar.caption("Membership Analytics")
st.sidebar.markdown("---")
st.sidebar.markdown("**Volunteer Data Analyst Dashboard**")

st.title("PMI Canadian West Coast Chapter")
st.subheader("Membership Analytics Dashboard")

st.info(
    "Dashboard is loading — navigate to a page from the sidebar to explore. "
    "Data generation and visualizations are coming in later phases."
)
