
import math

from datetime import (
    datetime,
    time,
)

import pandas as pd
import streamlit as st

from query_config import (
    QUERY_FIELDS,
    OPERATOR_LABELS,
    DEFAULT_COLUMNS,
    field_label,
    field_type,
    get_operators,
    get_query_choices,
    format_query_value,
)

from query_engine import (
    LOCAL_TIMEZONE,
    build_date_interval,
    execute_query,
)


# ==================================================
# INITIALIZE SESSION STATE
# ==================================================

def initialize_query_state():

    defaults = {

        "qb_condition_ids": [],

        "qb_next_condition_id": 0,

        "qb_version": 0,

        "qb_active_query": None,

        "qb_result": None,

        "qb_page": 0,

    }


    for key, value in defaults.items():

        if key not in st.session_state:

            st.session_state[key] = value


# ==================================================
# CONDITION MANAGEMENT
# ==================================================

def add_condition():

    if len(
        st.session_state["qb_condition_ids"]
    ) >= 20:

        return


    condition_id = st.session_state[
        "qb_next_condition_id"
    ]

    st.session_state[
        "qb_next_condition_id"
    ] += 1


    st.session_state[
        "qb_condition_ids"
    ].append(condition_id)


def remove_condition(condition_id):

    st.session_state[
        "qb_condition_ids"
    ] = [

        item

        for item in st.session_state[
            "qb_condition_ids"
        ]

        if item != condition_id

    ]


def clear_query():

    st.session_state["qb_condition_ids"] = []

    st.session_state["qb_version"] += 1

    st.session_state["qb_active_query"] = None

    st.session_state["qb_result"] = None

    st.session_state["qb_page"] = 0


# ==================================================
# DATE INTERVAL INTERFACE
# ==================================================

def render_date_interval(prefix):

    st.subheader("Período do cadastro")


    enabled = st.checkbox(

        "Restringir período do cadastro",

        key=f"{prefix}_date_enabled",

    )


    if not enabled:

        return None, None


    mode = st.radio(

        "Tipo de intervalo",

        options=[
            "Dias completos",
            "Data e hora específicas",
        ],

        horizontal=True,

        key=f"{prefix}_date_mode",

    )


    today = datetime.now(
        LOCAL_TIMEZONE
    ).date()


    col1, col2 = st.columns(2)


    with col1:

        start_date = st.date_input(

            "Data inicial",

            value=today,

            key=f"{prefix}_start_date",

        )


    with col2:

        end_date = st.date_input(

            "Data final",

            value=today,

            key=f"{prefix}_end_date",

        )


    start_time = None
    end_time = None


    if mode == "Data e hora específicas":

        col1, col2 = st.columns(2)


        with col1:

            start_time = st.time_input(

                "Hora inicial",

                value=time(0, 0),

                step=60,

                key=f"{prefix}_start_time",

            )


        with col2:

            end_time = st.time_input(

                "Hora final (exclusiva)",

                value=time(23, 59),

                step=60,

                key=f"{prefix}_end_time",

            )


        st.caption(

            "O horário final não está incluído "
            "no intervalo."

        )

    else:

        st.caption(

            "As datas inicial e final são inclusivas."

        )


    return build_date_interval(

        start_date,

        end_date,

        start_time,

        end_time,

    )


# ==================================================
# CONDITION VALUE WIDGETS
# ==================================================

def render_condition_value(
    field,
    operator,
    key,
):

    if operator in (
        "is_null",
        "not_null"
    ):

        return None


    data_type = field_type(field)


    # Boolean values

    if data_type == "boolean":

        return st.selectbox(

            "Valor",

            options=[True, False],

            format_func=lambda value:
                "Sim" if value else "Não",

            key=key,

        )


    # Integer values

    if data_type == "integer":

        value = st.text_input(

            "Valor inteiro",

            key=key,

        ).strip()


        if not value:

            return None


        try:

            return int(value)

        except ValueError:

            st.warning(
                "Informe um número inteiro."
            )

            return None


    # Date values

    if data_type == "date":

        value = st.date_input(

            "Data",

            value=datetime.now(
                LOCAL_TIMEZONE
            ).date(),

            key=key,

        )

        return value.isoformat()


    # Time values

    if data_type == "time":

        value = st.time_input(

            "Horário",

            value=time(0, 0),

            step=60,

            key=key,

        )

        return value.isoformat()


    # Timestamp values

    if data_type == "datetime":

        col1, col2 = st.columns(2)


        with col1:

            selected_date = st.date_input(

                "Data",

                value=datetime.now(
                    LOCAL_TIMEZONE
                ).date(),

                key=f"{key}_date",

            )


        with col2:

            selected_time = st.time_input(

                "Hora",

                value=time(0, 0),

                step=60,

                key=f"{key}_time",

            )


        return datetime.combine(

            selected_date,

            selected_time,

            tzinfo=LOCAL_TIMEZONE,

        ).isoformat()


    # Predefined choices

    if data_type == "choice":

        choices = get_query_choices(field)


        if choices:

            return st.selectbox(

                "Valor",

                options=[None] + list(choices.keys()),

                format_func=lambda value:

                    "Selecione..."
                    if value is None
                    else choices[value],

                key=key,

            )


    # Municipality selection

    if (
        data_type == "municipality"
        and operator in ("eq", "ne")
    ):

        use_dropdown = st.checkbox(

            "Usar lista oficial de municípios",

            value=True,

            key=f"{key}_dropdown",

        )


        if use_dropdown:

            choices = get_query_choices(field)


            return st.selectbox(

                "Município",

                options=[None] + list(choices.keys()),

                format_func=lambda value:

                    "Selecione..."
                    if value is None
                    else choices[value],

                key=f"{key}_city",

            )


    # Free-text values

    return st.text_input(

        "Valor",

        key=f"{key}_text",

    ).strip()


# ==================================================
# RENDER DYNAMIC CONDITIONS
# ==================================================

def render_conditions(prefix):

    st.subheader("Condições da consulta")


    logic = st.radio(

        "Combinação das condições",

        options=["AND", "OR"],

        format_func=lambda value:

            "Todas as condições (AND)"
            if value == "AND"
            else "Pelo menos uma condição (OR)",

        key=f"{prefix}_logic",

    )


    conditions = []


    for index, condition_id in enumerate(

        st.session_state["qb_condition_ids"]

    ):

        condition_prefix = (
            f"{prefix}_condition_{condition_id}"
        )


        with st.container(border=True):

            header, action = st.columns([5, 1])


            with header:

                st.markdown(
                    f"**Condição {index + 1}**"
                )


            with action:

                st.button(

                    "Remover",

                    key=f"{condition_prefix}_remove",

                    on_click=remove_condition,

                    args=(condition_id,),

                )


            col1, col2 = st.columns(2)


            with col1:

                field = st.selectbox(

                    "Campo",

                    options=list(QUERY_FIELDS.keys()),

                    format_func=field_label,

                    index=list(
                        QUERY_FIELDS.keys()
                    ).index("nome"),

                    key=f"{condition_prefix}_field",

                )


            with col2:

                operator = st.selectbox(

                    "Operador",

                    options=get_operators(field),

                    format_func=lambda value:
                        OPERATOR_LABELS[value],

                    key=(
                        f"{condition_prefix}"
                        f"_{field}_operator"
                    ),

                )


            value = render_condition_value(

                field,

                operator,

                key=(
                    f"{condition_prefix}"
                    f"_{field}_{operator}_value"
                ),

            )


            conditions.append({

                "field": field,

                "operator": operator,

                "value": value,

            })


    st.button(

        "Adicionar condição",

        on_click=add_condition,

        key=f"{prefix}_add",

        disabled=len(
            st.session_state["qb_condition_ids"]
        ) >= 20,

    )


    if not conditions:

        st.caption(

            "Nenhuma condição adicional definida."

        )


    return conditions, logic


# ==================================================
# EXECUTE AND STORE RESULTS
# ==================================================

def run_query_page(
    supabase,
    query,
    page,
):

    with st.spinner(
        "Executando consulta..."
    ):

        result = execute_query(

            supabase=supabase,

            **query,

            page=page,

        )


    st.session_state["qb_active_query"] = (
        query.copy()
    )

    st.session_state["qb_result"] = result

    st.session_state["qb_page"] = page


# ==================================================
# DISPLAY RESULTS
# ==================================================

def render_query_results(
    supabase,
    columns,
    draft_query,
):

    result = st.session_state["qb_result"]

    active_query = st.session_state[
        "qb_active_query"
    ]


    if result is None or active_query is None:

        st.info(

            "Configure os filtros e clique "
            "em Executar consulta."

        )

        return


    st.divider()

    st.subheader("Resultados")


    if draft_query != active_query:

        st.warning(

            "Os filtros foram alterados. "
            "Execute a consulta novamente "
            "para atualizar os resultados."

        )


    total = int(result["total"])

    records = result["records"]

    page = st.session_state["qb_page"]

    page_size = active_query["page_size"]


    st.metric(

        "Cadastros encontrados",

        f"{total:,}".replace(",", "."),

    )


    if total == 0:

        st.info(

            "Nenhum cadastro corresponde "
            "às condições selecionadas."

        )

        return


    total_pages = max(

        1,

        math.ceil(total / page_size),

    )


    col1, col2, col3 = st.columns([1, 2, 1])


    target_page = None


    with col1:

        if st.button(

            "Anterior",

            key="qb_previous",

            disabled=page <= 0,

            use_container_width=True,

        ):

            target_page = page - 1


    with col2:

        st.markdown(

            f"Página **{page + 1}** "
            f"de **{total_pages}**"

        )


    with col3:

        if st.button(

            "Próxima",

            key="qb_next",

            disabled=page >= total_pages - 1,

            use_container_width=True,

        ):

            target_page = page + 1


    if target_page is not None:

        try:

            run_query_page(

                supabase,

                active_query,

                target_page,

            )

            st.rerun()


        except Exception:

            st.error(

                "Não foi possível carregar "
                "a página solicitada."

            )


    if not columns:

        st.warning(

            "Selecione pelo menos uma "
            "coluna para exibição."

        )

        return


    rows = []


    for record in records:

        row = {}


        for field in columns:

            row[field_label(field)] = (

                format_query_value(

                    field,

                    record.get(field),

                    record=record,

                )

            )


        rows.append(row)


    dataframe = pd.DataFrame(

        rows,

        columns=[
            field_label(field)
            for field in columns
        ],

    )


    first_record = page * page_size + 1

    last_record = page * page_size + len(records)


    if records:

        st.caption(

            f"Exibindo registros "
            f"{first_record}–{last_record} "
            f"de {total}."

        )

    else:

        st.caption(
            "Nenhum registro nesta página. "
            "Execute a consulta novamente."
        )


    st.dataframe(

        dataframe,

        hide_index=True,

        use_container_width=True,

    )


# ==================================================
# MAIN QUERY BUILDER PAGE
# ==================================================

def render_query_builder(supabase):

    initialize_query_state()


    prefix = (
        f"qb_{st.session_state['qb_version']}"
    )


    st.title("Consultas personalizadas")


    st.caption(

        "Consulte os dados tratados sem "
        "alterar os cadastros."

    )


    st.button(

        "Limpar consulta",

        on_click=clear_query,

        key=f"{prefix}_clear",

    )


    interval_error = None


    try:

        start, end = render_date_interval(prefix)


    except ValueError as error:

        interval_error = str(error)

        start, end = None, None

        st.warning(interval_error)


    st.divider()


    conditions, logic = render_conditions(prefix)


    st.divider()

    st.subheader("Configuração dos resultados")


    columns = st.multiselect(

        "Colunas para exibição",

        options=list(QUERY_FIELDS.keys()),

        default=DEFAULT_COLUMNS,

        format_func=field_label,

        key=f"{prefix}_columns",

    )


    col1, col2, col3 = st.columns(3)


    with col1:

        sort_field = st.selectbox(

            "Ordenar por",

            options=list(QUERY_FIELDS.keys()),

            index=list(
                QUERY_FIELDS.keys()
            ).index("submitted_at"),

            format_func=field_label,

            key=f"{prefix}_sort_field",

        )


    with col2:

        sort_direction = st.selectbox(

            "Direção",

            options=["DESC", "ASC"],

            format_func=lambda value:

                "Decrescente"
                if value == "DESC"
                else "Crescente",

            key=f"{prefix}_sort_direction",

        )


    with col3:

        page_size = st.selectbox(

            "Registros por página",

            options=[25, 50, 100, 200],

            index=1,

            key=f"{prefix}_page_size",

        )


    query = {

        "conditions": conditions,

        "logic": logic,

        "start": start,

        "end": end,

        "sort_field": sort_field,

        "sort_direction": sort_direction,

        "page_size": page_size,

    }


    st.divider()


    if st.button(

        "Executar consulta",

        type="primary",

        use_container_width=True,

        disabled=interval_error is not None,

        key=f"{prefix}_execute",

    ):

        try:

            run_query_page(

                supabase,

                query,

                page=0,

            )


        except ValueError as error:

            st.error(str(error))


        except Exception:

            st.error(

                "Não foi possível executar "
                "a consulta. Verifique os "
                "valores informados e a "
                "conexão com o banco."

            )


    render_query_results(

        supabase,

        columns,

        query,

    )
