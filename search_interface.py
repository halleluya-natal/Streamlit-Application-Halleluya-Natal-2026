
import math

import streamlit as st

from crud import search_records

from field_config import (
    NAME,
    PHONE,
    NORMALIZED_PHONE,
    QUERO_MAIS,
    LIVES_IN_NATAL,
    NEIGHBORHOOD,
    RN_MUNICIPALITIES,
    STATE,
    MISSION,
    FIRST_TIME,
    EVENT_SPACE,
    get_choices
)


# ==================================================
# FILTER COMPONENT
# ==================================================

def choice_filter(
    label,
    field,
    key,
    state=None
):

    choices = get_choices(
        field,
        state=state
    )

    options = [None] + list(
        choices.keys()
    )

    return st.selectbox(
        label,
        options=options,
        format_func=lambda value: (
            "Todos"
            if value is None
            else choices.get(value, value)
        ),
        key=key
    )


# ==================================================
# PAGINATION RESET
# ==================================================

def reset_page():

    st.session_state[
        "search_page"
    ] = 1


def clear_search():

    st.session_state[
        "search_filter_version"
    ] += 1

    reset_page()


# ==================================================
# SEARCH INTERFACE
# ==================================================

def render_search_interface(
    supabase,
    display_records
):

    st.subheader("Buscar cadastros")

    if "search_filter_version" not in st.session_state:

        st.session_state[
            "search_filter_version"
        ] = 0

    if "search_page" not in st.session_state:

        st.session_state[
            "search_page"
        ] = 1

    version = st.session_state[
        "search_filter_version"
    ]

    prefix = f"search_{version}"

    # MAIN SEARCH FIELD

    search = st.text_input(
        "Buscar por nome, telefone ou ID",
        placeholder=(
            "Ex.: Maria Silva, 84999991234 ou 125"
        ),
        key=f"{prefix}_text"
    )

    # BASIC FILTERS

    col1, col2 = st.columns(2)

    with col1:

        source = st.selectbox(
            "Origem",
            options=[
                None,
                "kobo",
                "manual"
            ],
            format_func=lambda value: {
                None: "Todas",
                "kobo": "Kobo",
                "manual": "Manual"
            }[value],
            key=f"{prefix}_source"
        )

    with col2:

        quero_mais = choice_filter(
            "Local do Quero Mais",
            QUERO_MAIS,
            key=f"{prefix}_quero_mais"
        )

    # ADVANCED FILTERS

    with st.expander("Filtros avançados"):

        col1, col2 = st.columns(2)

        with col1:

            lives_in_natal = choice_filter(
                "Mora em Natal?",
                LIVES_IN_NATAL,
                key=f"{prefix}_natal"
            )

            neighborhood = choice_filter(
                "Bairro de Natal",
                NEIGHBORHOOD,
                key=f"{prefix}_neighborhood"
            )

            rn_city = st.selectbox(
                "Cidade do RN",
                options=(
                    [None]
                    + RN_MUNICIPALITIES
                ),
                format_func=lambda value: (
                    "Todas"
                    if value is None
                    else value
                ),
                key=f"{prefix}_rn_city"
            )

        with col2:

            state = choice_filter(
                "Estado ou país",
                STATE,
                key=f"{prefix}_state"
            )

            mission = None

            if state is not None:

                mission = choice_filter(
                    "Localidade Shalom",
                    MISSION,
                    key=(
                        f"{prefix}_mission_{state}"
                    ),
                    state=state
                )

            first_time = choice_filter(
                "Primeira vez no Halleluya?",
                FIRST_TIME,
                key=f"{prefix}_first_time"
            )

            event_space = choice_filter(
                "Espaço do Halleluya",
                EVENT_SPACE,
                key=f"{prefix}_event_space"
            )

    st.button(
        "Limpar filtros",
        on_click=clear_search
    )

    # PAGE SIZE

    page_size = st.selectbox(
        "Cadastros por página",
        options=[25, 50, 100, 200],
        index=1,
        key=f"{prefix}_page_size"
    )

    # SEARCH PARAMETERS

    params = {
        "search": search,
        "source": source,
        "quero_mais": quero_mais,
        "lives_in_natal": lives_in_natal,
        "neighborhood": neighborhood,
        "rn_city": rn_city,
        "state": state,
        "mission": mission,
        "first_time": first_time,
        "event_space": event_space,
        "page_size": page_size
    }

    # RESET PAGE WHEN FILTERS CHANGE

    if (
        st.session_state.get(
            "previous_search_params"
        ) != params
    ):

        reset_page()

        st.session_state[
            "previous_search_params"
        ] = params.copy()

    # DATABASE SEARCH

    try:

        with st.spinner(
            "Buscando cadastros..."
        ):

            result = search_records(
                supabase,
                **params,
                page=(
                    st.session_state[
                        "search_page"
                    ] - 1
                )
            )

        total = result["total"]

        records = result["records"]

    except Exception:

        st.error(
            "Não foi possível buscar os cadastros."
        )

        return None

    # RESULTS

    st.divider()

    st.subheader("Resultados")

    st.caption(
        f"{total:,} cadastro(s) encontrado(s)."
        .replace(",", ".")
    )

    if total == 0:

        st.info(
            "Nenhum cadastro corresponde aos filtros."
        )

        return None

    # PAGINATION

    total_pages = max(
        1,
        math.ceil(total / page_size)
    )

    if (
        st.session_state["search_page"]
        > total_pages
    ):

        st.session_state[
            "search_page"
        ] = total_pages

        st.rerun()

    col_prev, col_page, col_next = st.columns(
        [1, 2, 1]
    )

    with col_prev:

        if st.button(
            "Anterior",
            disabled=(
                st.session_state[
                    "search_page"
                ] <= 1
            ),
            use_container_width=True
        ):

            st.session_state[
                "search_page"
            ] -= 1

            st.rerun()

    with col_page:

        st.markdown(
            f"Página "
            f"**{st.session_state['search_page']}** "
            f"de **{total_pages}**"
        )

    with col_next:

        if st.button(
            "Próxima",
            disabled=(
                st.session_state[
                    "search_page"
                ] >= total_pages
            ),
            use_container_width=True
        ):

            st.session_state[
                "search_page"
            ] += 1

            st.rerun()

    start = (
        st.session_state["search_page"] - 1
    ) * page_size + 1

    end = min(
        start + page_size - 1,
        total
    )

    st.caption(
        f"Exibindo cadastros {start}–{end} "
        f"de {total}."
    )

    # DISPLAY TABLE

    display_records(records)

    # DIRECT RECORD SELECTION

    st.divider()

    st.subheader(
        "Selecionar cadastro para edição"
    )

    record_labels = {}

    for record in records:

        data = record.get(
            "treated_data",
            {}
        )

        name = (
            data.get(NAME)
            or "Sem nome"
        )

        phone = (
            data.get(NORMALIZED_PHONE)
            or data.get(PHONE)
            or "Sem telefone"
        )

        origin = (
            "Kobo"
            if record["source"] == "kobo"
            else "Manual"
        )

        record_labels[record["id"]] = (
            f"#{record['id']} — "
            f"{name} — "
            f"{phone} — "
            f"{origin}"
        )

    record_ids = list(
        record_labels.keys()
    )

    # Reset selection if search results change.

    selection_context = (
        params,
        st.session_state["search_page"],
        tuple(record_ids)
    )

    if (
        st.session_state.get(
            "record_selection_context"
        ) != selection_context
    ):

        st.session_state[
            "record_selection_context"
        ] = selection_context

        st.session_state[
            "selected_search_record"
        ] = None

    selected_id = st.selectbox(
        "Cadastro",
        options=[None] + record_ids,
        format_func=lambda value: (
            "Selecione um cadastro..."
            if value is None
            else record_labels[value]
        ),
        key="selected_search_record"
    )

    return selected_id
