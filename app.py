from kobo_schema import fetch_kobo_schema
import json
import pandas as pd
import streamlit as st

from supabase import create_client

from sync_kobo import (
    test_kobo_connection,
    synchronize_kobo
)

from crud import (
    create_record,
    get_records,
    get_record,
    update_record,
    delete_record,
    restore_record,
    count_records
)

from field_config import (
    NAME,
    PHONE,
    AGE,
    STATE,
    NORMALIZED_PHONE,
    FIELD_LABELS,
    TABLE_FIELDS,
    display_value
)

from data_processing import (
    prepare_manual_record,
    prepare_corrections
)

from form_builder import (
    render_registration_form,
    get_edited_values
)


# APPLICATION CONFIGURATION

st.set_page_config(
    page_title="Halleluya Data Management",
    page_icon="📊",
    layout="wide"
)


@st.cache_resource
def get_supabase():

    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )


supabase = get_supabase()


# SIDEBAR

st.sidebar.title("Data Management")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Synchronization",
        "Records",
        "Create record",
        "Deleted records",
        "Form schema"
    ]
)


# DISPLAY SUCCESS MESSAGES AFTER RERUN

if "success_message" in st.session_state:

    st.success(
        st.session_state.pop("success_message")
    )


def notify_success(message):

    st.session_state["success_message"] = message

    st.rerun()


# RECORD TABLE HELPER


def display_records(records):

    rows = []

    for record in records:

        data = record.get(
            "treated_data",
            record.get("raw_data", {})
        )

        row = {
            "ID": record["id"],
            "Kobo ID": record.get("kobo_id"),
            "Origem": (
                "Kobo"
                if record["source"] == "kobo"
                else "Manual"
            )
        }

        for field in TABLE_FIELDS:

            value = data.get(field)

            label = FIELD_LABELS.get(
                field,
                field
            )

            row[label] = display_value(
                field,
                value,
                state=data.get(STATE)
            )

        row["Data do cadastro"] = record.get(
            "submitted_at"
        )

        if record.get("deleted_at"):

            row["Data da exclusão"] = record[
                "deleted_at"
            ]

        rows.append(row)

    st.dataframe(
        pd.DataFrame(rows),
        hide_index=True,
        use_container_width=True
    )


# PAGE 1 — OVERVIEW

if page == "Overview":

    st.title("Database overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Active records",
        count_records(supabase)
    )

    col2.metric(
        "Kobo records",
        count_records(
            supabase,
            source="kobo"
        )
    )

    col3.metric(
        "Manual records",
        count_records(
            supabase,
            source="manual"
        )
    )

    col4.metric(
        "Deleted records",
        count_records(
            supabase,
            deleted=True
        )
    )

    st.subheader("Database architecture")

    st.info(
        "Original records are preserved. "
        "Manual corrections are stored separately. "
        "Deleted records are excluded from "
        "treated data."
    )


# PAGE 2 — SYNCHRONIZATION

elif page == "Synchronization":

    st.title("Kobo synchronization")

    if st.button("Test Supabase connection"):

        try:

            supabase.table(
                "raw_submissions"
            ).select("id").limit(1).execute()

            st.success(
                "Supabase connection successful!"
            )

        except Exception:

            st.error("Supabase connection failed.")


    if st.button("Test Kobo connection"):

        try:

            data = test_kobo_connection(
                server=st.secrets["KOBO_SERVER"],
                token=st.secrets["KOBO_TOKEN"],
                asset_uid=st.secrets["KOBO_ASSET_UID"]
            )

            st.success(
                "Kobo connection successful!"
            )

            st.metric(
                "Kobo submissions",
                data.get("count", 0)
            )

        except Exception:

            st.error("Kobo connection failed.")


    st.divider()

    if st.button(
        "Synchronize Kobo data",
        type="primary"
    ):

        try:

            with st.spinner("Synchronizing..."):

                result = synchronize_kobo(
                    supabase=supabase,
                    server=st.secrets["KOBO_SERVER"],
                    token=st.secrets["KOBO_TOKEN"],
                    asset_uid=st.secrets[
                        "KOBO_ASSET_UID"
                    ]
                )

            st.success(
                "Synchronization completed!"
            )

            st.metric(
                "Processed records",
                result["processed_records"]
            )

        except Exception:

            st.error(
                "Synchronization failed. "
                "Check the application logs."
            )


# PAGE 3 — READ, UPDATE AND DELETE

elif page == "Records":

    st.title("Active records")

    source_filter = st.selectbox(
        "Record source",
        ["All", "kobo", "manual"]
    )

    source = (
        None
        if source_filter == "All"
        else source_filter
    )

    page_number = st.number_input(
        "Page",
        min_value=1,
        value=1,
        step=1
    )

    response = get_records(
        supabase,
        source=source,
        page=int(page_number) - 1,
        page_size=50
    )

    records = response.data

    st.caption(
        f"Total matching records: {response.count}"
    )

    if records:

        display_records(records)

    else:

        st.info("No records on this page.")


    st.divider()

    st.subheader("Find and manage a record")

    record_id = st.number_input(
        "Internal record ID",
        min_value=1,
        step=1
    )

    record = get_record(
        supabase,
        int(record_id)
    )

    if record is None:

        st.info("Active record not found.")

    else:

        st.write(
            f"Source: {record['source']}"
        )

        with st.expander("Original record"):

            st.json(record["raw_data"])

        with st.expander("Current treated record"):

            st.json(record["treated_data"])


        # EDIT CORRECTIONS

        st.divider()

        st.subheader("Editar cadastro")

        raw_data = record["raw_data"]

        treated_data = record["treated_data"]

        existing_corrections = (
            record.get("corrections") or {}
        )

        # Check that the record uses the expected
        # Kobo field structure.

        compatible = (
            NAME in treated_data
            and PHONE in treated_data
        )

        if not compatible:

            st.warning(
                "Este cadastro utiliza uma estrutura "
                "diferente da versão atual do formulário."
            )

        else:

            version_key = (
                f"edit_version_{record_id}"
            )

            if version_key not in st.session_state:

                st.session_state[version_key] = 0

            version = st.session_state[
                version_key
            ]

            edited_data = render_registration_form(
                initial_data=treated_data,
                original_data=raw_data,
                key_prefix=(
                    f"edit_{record_id}_{version}"
                )
            )

            changes = get_edited_values(
                initial_data=treated_data,
                submitted_data=edited_data
            )

            st.divider()

            if changes:

                st.caption(
                    f"{len(changes)} campo(s) alterado(s)."
                )

            else:

                st.caption(
                    "Nenhuma alteração pendente."
                )

            col_save, col_cancel = st.columns(2)

            with col_save:

                save_clicked = st.button(
                    "Salvar alterações",
                    type="primary",
                    disabled=not changes,
                    key=f"save_{record_id}",
                    use_container_width=True
                )

            with col_cancel:

                cancel_clicked = st.button(
                    "Descartar alterações",
                    key=f"cancel_{record_id}",
                    use_container_width=True
                )

            if cancel_clicked:

                st.session_state[
                    version_key
                ] += 1

                st.rerun()

            if save_clicked:

                try:

                    corrections = prepare_corrections(
                        raw_data=raw_data,
                        existing_corrections=existing_corrections,
                        edited_values=changes
                    )

                    update_record(
                        supabase,
                        int(record_id),
                        corrections
                    )

                    st.session_state[
                        version_key
                    ] += 1

                    notify_success(
                        "Alterações salvas com sucesso!"
                    )

                except ValueError as e:

                    st.error(str(e))

                except Exception:

                    st.error(
                        "Não foi possível salvar "
                        "as alterações."
                    )

            # RESTORE ORIGINAL ANSWERS

            with st.expander(
                "Restaurar valores originais"
            ):

                st.warning(
                    "Esta operação remove todas as "
                    "correções salvas neste cadastro."
                )

                confirm_reset = st.checkbox(
                    "Confirmar remoção das correções",
                    key=(
                        f"confirm_reset_"
                        f"{record_id}_{version}"
                    )
                )

                if st.button(
                    "Restaurar valores originais",
                    disabled=(
                        not confirm_reset
                        or not existing_corrections
                    ),
                    key=f"reset_{record_id}"
                ):

                    try:

                        update_record(
                            supabase,
                            int(record_id),
                            {}
                        )

                        st.session_state[
                            version_key
                        ] += 1

                        notify_success(
                            "Valores originais restaurados."
                        )

                    except Exception:

                        st.error(
                            "Não foi possível restaurar "
                            "os valores originais."
                        )

        
        # SOFT DELETE

        st.divider()

        st.subheader("Delete record")

        st.warning(
            "The record will be hidden from "
            "active and treated data. "
            "It can be restored later."
        )

        confirm = st.checkbox(
            f"Confirm deletion of record {record_id}",
            key=f"delete_confirm_{record_id}"
        )

        if st.button(
            "Delete record",
            disabled=not confirm
        ):

            result = delete_record(
                supabase,
                int(record_id)
            )

            if result.data:

                notify_success(
                    "Record deleted successfully."
                )

            else:

                st.warning(
                    "Record was not changed."
                )

# PAGE 4 — CREATE

elif page == "Create record":

    st.title("Novo cadastro")

    st.info(
        "Este cadastro será armazenado diretamente "
        "no banco de dados, independentemente do Kobo."
    )

    if "create_form_version" not in st.session_state:

        st.session_state["create_form_version"] = 0

    version = st.session_state[
        "create_form_version"
    ]

    values = render_registration_form(
        initial_data={},
        key_prefix=f"create_{version}"
    )

    st.divider()

    col_save, col_clear = st.columns(2)

    with col_save:

        save_clicked = st.button(
            "Criar cadastro",
            type="primary",
            use_container_width=True
        )

    with col_clear:

        clear_clicked = st.button(
            "Limpar formulário",
            use_container_width=True
        )

    if clear_clicked:

        st.session_state[
            "create_form_version"
        ] += 1

        st.rerun()

    if save_clicked:

        try:

            data = prepare_manual_record(
                values
            )

            result = create_record(
                supabase,
                data
            )

            new_id = result.data[0]["id"]

            st.session_state[
                "create_form_version"
            ] += 1

            notify_success(
                f"Cadastro {new_id} criado com sucesso!"
            )

        except ValueError as e:

            st.error(str(e))

        except Exception:

            st.error(
                "Não foi possível criar o cadastro."
            )


# PAGE 5 — DELETED RECORDS

elif page == "Deleted records":

    st.title("Deleted records")

    page_number = st.number_input(
        "Page",
        min_value=1,
        value=1,
        step=1
    )

    response = get_records(
        supabase,
        deleted=True,
        page=int(page_number) - 1,
        page_size=50
    )

    records = response.data

    st.caption(
        f"Total deleted records: {response.count}"
    )

    if records:

        display_records(records)

        selected_id = st.selectbox(
            "Record to restore",
            [record["id"] for record in records]
        )

        if st.button(
            "Restore record",
            type="primary"
        ):

            result = restore_record(
                supabase,
                selected_id
            )

            if result.data:

                notify_success(
                    "Record restored successfully!"
                )

            else:

                st.warning(
                    "Record was not changed."
                )

    else:

        st.info("No deleted records on this page.")


# PAGE 6 — KOBO FORM SCHEMA

elif page == "Form schema":

    st.title("Kobo form schema")

    st.write(
        "Inspect the questions and choices "
        "defined in the KoboToolbox form."
    )

    if st.button(
        "Retrieve form schema",
        type="primary"
    ):

        try:

            with st.spinner(
                "Retrieving form schema..."
            ):

                schema = fetch_kobo_schema(
                    server=st.secrets["KOBO_SERVER"],
                    token=st.secrets["KOBO_TOKEN"],
                    asset_uid=st.secrets[
                        "KOBO_ASSET_UID"
                    ]
                )

            st.session_state[
                "kobo_form_schema"
            ] = schema

            st.success(
                "Form schema retrieved!"
            )

        except Exception as e:

            st.error(
                f"Schema retrieval failed: {e}"
            )


    if "kobo_form_schema" in st.session_state:

        schema = st.session_state[
            "kobo_form_schema"
        ]

        survey = schema["survey"]
        choices = schema["choices"]

        st.subheader(
            schema.get("name") or "Kobo form"
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Survey definition rows",
            len(survey)
        )

        col2.metric(
            "Choice definition rows",
            len(choices)
        )


        # SURVEY QUESTIONS

        st.subheader("Survey definitions")

        question_rows = []

        for question in survey:

            question_rows.append({
                "name": question.get("name"),
                "type": question.get("type"),
                "label": question.get("label"),
                "required": question.get(
                    "required"
                ),
                "relevant": question.get(
                    "relevant"
                ),
                "select_from_list_name":
                    question.get(
                        "select_from_list_name"
                    )
            })

        st.dataframe(
            pd.DataFrame(question_rows),
            hide_index=True,
            use_container_width=True
        )


        # CHOICES

        st.subheader("Available choices")

        if choices:

            st.dataframe(
                pd.DataFrame(choices),
                hide_index=True,
                use_container_width=True
            )

        else:

            st.info("No choices found.")


        # COMPLETE SCHEMA

        with st.expander("Complete form schema"):

            st.json(schema)


        # DOWNLOAD SCHEMA

        st.download_button(
            label="Download form schema (JSON)",
            data=json.dumps(
                schema,
                indent=4,
                ensure_ascii=False
            ),
            file_name="kobo_form_schema.json",
            mime="application/json"
        )

    st.divider()

    st.subheader("Processing tests")

    if st.button("Run processing tests"):

        try:

            import runpy
            import io

            from contextlib import redirect_stdout

            output = io.StringIO()

            with redirect_stdout(output):

                runpy.run_path(
                    "test_processing.py"
                )

            st.success("All tests passed!")
            st.code(output.getvalue())

        except Exception as e:

            st.error(f"Test failed: {e}")
