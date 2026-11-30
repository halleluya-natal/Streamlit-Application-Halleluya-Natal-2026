import streamlit as st
from supabase import create_client
from sync_kobo import (
    test_kobo_connection,
    synchronize_kobo
)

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


# SUPABASE CONNECTION

st.subheader("1. Supabase connection")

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
        st.write(response.data)

    except Exception as e:
        st.error(f"Connection error: {e}")


# KOBO CONNECTION

st.subheader("2. KoboToolbox connection")

if st.button("Test Kobo connection"):

    try:
        data = test_kobo_connection(
            server=st.secrets["KOBO_SERVER"],
            token=st.secrets["KOBO_TOKEN"],
            asset_uid=st.secrets["KOBO_ASSET_UID"]
        )

        st.success("Kobo connection successful!")

        st.metric(
            "Total Kobo submissions",
            data.get("count", 0)
        )

        records = data.get("results", [])

        if records:
            st.subheader("Available fields")

            st.write(list(records[0].keys()))

        else:
            st.info("No submissions found.")

    except Exception as e:
        st.error(f"Kobo connection error: {e}")


# MANUAL SYNCHRONIZATION

st.divider()

st.subheader("3. Synchronize Kobo data")

st.write(
    "Import Kobo submissions while preserving "
    "manually created records and deletion status."
)

if st.button(
    "Synchronize Kobo data",
    type="primary"
):

    try:

        with st.spinner("Synchronizing Kobo data..."):

            supabase = get_supabase()

            result = synchronize_kobo(
                supabase=supabase,
                server=st.secrets["KOBO_SERVER"],
                token=st.secrets["KOBO_TOKEN"],
                asset_uid=st.secrets["KOBO_ASSET_UID"]
            )

        st.success("Synchronization completed!")

        col1, col2 = st.columns(2)

        col1.metric(
            "Kobo submissions",
            result["kobo_submissions"]
        )

        col2.metric(
            "Processed records",
            result["processed_records"]
        )

    except Exception as e:

        st.error(f"Synchronization error: {e}")

