import streamlit as st
from supabase import create_client

st.set_page_config(
    page_title="Kobo Data Management",
    page_icon="📊",
    layout="wide"
)

st.title("Kobo Data Management")

@st.cache_resource
def get_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )

st.subheader("Database connection")

if st.button("Test Supabase connection"):

    try:
        supabase = get_supabase()

        response = (
            supabase
            .table("raw_submissions")
            .select("id")
            .limit(1)
            .execute()
        )

        st.success("Supabase connection successful!")

        st.write("Database response:")
        st.write(response.data)

    except Exception as e:
        st.error(f"Connection error: {e}")
