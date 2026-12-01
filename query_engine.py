
from datetime import (
    datetime,
    timedelta,
    time,
)

from zoneinfo import ZoneInfo

from query_config import (
    QUERY_FIELDS,
    get_operators,
)


# ==================================================
# LOCAL TIME ZONE
# ==================================================

LOCAL_TIMEZONE = ZoneInfo(
    "America/Fortaleza"
)


# ==================================================
# DATE INTERVAL CONVERSION
# ==================================================

def build_date_interval(
    start_date,
    end_date,
    start_time=None,
    end_time=None,
):

    start = None
    end = None


    if start_date is not None:

        start = datetime.combine(

            start_date,

            start_time
            if start_time is not None
            else time.min,

            tzinfo=LOCAL_TIMEZONE,

        )


    if end_date is not None:

        if end_time is None:

            # Include the entire selected final day.

            end = datetime.combine(

                end_date + timedelta(days=1),

                time.min,

                tzinfo=LOCAL_TIMEZONE,

            )

        else:

            # Precise time interval:
            # the ending timestamp is exclusive.

            end = datetime.combine(

                end_date,

                end_time,

                tzinfo=LOCAL_TIMEZONE,

            )


    if (
        start is not None
        and end is not None
        and start >= end
    ):

        raise ValueError(
            "O início do período deve ser "
            "anterior ao fim."
        )


    return (

        start.isoformat()
        if start is not None
        else None,

        end.isoformat()
        if end is not None
        else None,

    )


# ==================================================
# VALIDATE CONDITIONS
# ==================================================

def validate_conditions(conditions):

    if len(conditions) > 20:

        raise ValueError(
            "O limite é de 20 condições."
        )


    for condition in conditions:

        field = condition.get("field")

        operator = condition.get("operator")

        value = condition.get("value")


        if field not in QUERY_FIELDS:

            raise ValueError(
                "Campo de consulta inválido."
            )


        if operator not in get_operators(field):

            raise ValueError(
                "Operador inválido."
            )


        if operator not in (
            "is_null",
            "not_null"
        ):

            if value is None:

                raise ValueError(
                    "Informe o valor da condição."
                )


            if (
                isinstance(value, str)
                and not value.strip()
            ):

                raise ValueError(
                    "Informe o valor da condição."
                )


# ==================================================
# EXECUTE QUERY
# ==================================================


def execute_query(

    supabase,

    conditions=None,

    logic="AND",

    start=None,

    end=None,

    sort_field="submitted_at",

    sort_direction="DESC",

    page=0,

    page_size=50,

    selection_mode="all",

    unique_field="telefone_normalizado",

    keep="latest",

    exclude_null=True,

):

    conditions = conditions or []

    validate_conditions(conditions)


    if logic not in ("AND", "OR"):

        raise ValueError(
            "Lógica de consulta inválida."
        )


    if sort_field not in QUERY_FIELDS:

        raise ValueError(
            "Campo de ordenação inválido."
        )


    if sort_direction not in ("ASC", "DESC"):

        raise ValueError(
            "Ordenação inválida."
        )


    if selection_mode not in (
        "all",
        "distinct",
        "unique",
        "frequency",
    ):

        raise ValueError(
            "Modo de seleção inválido."
        )


    if unique_field not in QUERY_FIELDS:

        raise ValueError(
            "Campo de unicidade inválido."
        )


    if keep not in ("latest", "oldest"):

        raise ValueError(
            "Critério de seleção inválido."
        )


    if not isinstance(exclude_null, bool):

        raise ValueError(
            "Configuração de valores vazios inválida."
        )


    params = {

        "p_conditions": conditions,

        "p_logic": logic,

        "p_start": start,

        "p_end": end,

        "p_sort_field": sort_field,

        "p_sort_direction": sort_direction,

        "p_page": page,

        "p_page_size": page_size,

        "p_selection_mode": selection_mode,

        "p_unique_field": unique_field,

        "p_keep": keep,

        "p_exclude_null": exclude_null,

    }


    response = supabase.rpc(

        "query_submissions_v2",

        params,

    ).execute()


    result = response.data


    if not isinstance(result, dict):

        raise ValueError(
            "Resposta inesperada do banco de dados."
        )


    return result
