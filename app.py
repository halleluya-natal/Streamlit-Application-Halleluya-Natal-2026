import streamlit as st

st.set_page_config(
    page_title="Kobo Data Management",
    page_icon="📊",
    layout="wide"
)

st.title("Kobo Data Management")

st.write(
    "Welcome to your KoboToolbox and Supabase "
    "data management platform."
)

st.success("Streamlit application is running!")

st.subheader("Synchronization")

if st.button("Synchronize Kobo data"):
    st.info("Synchronization will be implemented in the next stage.")
