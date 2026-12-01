
from field_config import (
    QUERO_MAIS,
    NEIGHBORHOOD,
    STATE,
    MISSION,
    EVENT_SPACE,
    get_choices,
    display_value,
    RN_MUNICIPALITIES,
)


# ==================================================
# AVAILABLE QUERY FIELDS
# ==================================================

QUERY_FIELDS = {

    "id": ("ID", "integer"),

    "kobo_id": ("ID Kobo", "integer"),

    "source": ("Origem", "choice"),

    "submission_uuid": ("UUID Kobo", "text"),

    "submitted_at": ("Data e hora do cadastro", "datetime"),

    "data_cadastro": ("Data do cadastro", "date"),

    "hora_cadastro": ("Hora do cadastro", "time"),

    "created_at": ("Criação no Supabase", "datetime"),

    "synced_at": ("Última sincronização", "datetime"),

    "corrected_at": ("Última correção", "datetime"),

    "possui_correcoes": ("Possui correções?", "boolean"),

    "nome": ("Nome", "text"),

    "telefone": ("Telefone original", "text"),

    "telefone_sem_formatacao": (
        "Telefone sem formatação", "text"
    ),

    "telefone_normalizado": (
        "Telefone normalizado", "text"
    ),

    "idade": ("Idade", "integer"),

    "local_quero_mais": (
        "Local do Quero Mais", "choice"
    ),

    "mora_em_natal": ("Mora em Natal?", "boolean"),

    "bairro_natal": ("Bairro de Natal", "choice"),

    "outro_bairro": ("Outro bairro", "text"),

    "mora_no_rn": ("Mora no RN?", "boolean"),

    "cidade_rn": ("Cidade do RN", "municipality"),

    "estado": ("Estado ou país", "choice"),

    "localidade_shalom": (
        "Localidade Shalom", "text"
    ),

    "primeira_vez": (
        "Primeira vez no Halleluya?", "boolean"
    ),

    "espaco_halleluya": (
        "Espaço do Halleluya", "choice"
    ),

    "faixa_etaria": ("Faixa etária", "choice"),

    "maior_de_idade": ("Maior de idade?", "boolean"),

    "bairro_natal_completo": (
        "Bairro de Natal (completo)", "text"
    ),

    "cidade_residencia": (
        "Cidade de residência", "municipality"
    ),

    "categoria_residencia": (
        "Categoria de residência", "choice"
    ),

}


# ==================================================
# OPERATOR LABELS
# ==================================================

OPERATOR_LABELS = {

    "eq": "Igual a",

    "ne": "Diferente de",

    "gt": "Maior que",

    "gte": "Maior ou igual a",

    "lt": "Menor que",

    "lte": "Menor ou igual a",

    "contains": "Contém",

    "not_contains": "Não contém",

    "starts_with": "Começa com",

    "ends_with": "Termina com",

    "is_null": "Está vazio",

    "not_null": "Não está vazio",

}


# ==================================================
# OPERATORS BY FIELD TYPE
# ==================================================

TEXT_OPERATORS = [
    "eq",
    "ne",
    "contains",
    "not_contains",
    "starts_with",
    "ends_with",
    "is_null",
    "not_null",
]

COMPARISON_OPERATORS = [
    "eq",
    "ne",
    "gt",
    "gte",
    "lt",
    "lte",
    "is_null",
    "not_null",
]

CHOICE_OPERATORS = [
    "eq",
    "ne",
    "is_null",
    "not_null",
]

OPERATORS_BY_TYPE = {

    "text": TEXT_OPERATORS,

    "integer": COMPARISON_OPERATORS,

    "date": COMPARISON_OPERATORS,

    "time": COMPARISON_OPERATORS,

    "datetime": COMPARISON_OPERATORS,

    "boolean": CHOICE_OPERATORS,

    "choice": CHOICE_OPERATORS,

    "municipality": TEXT_OPERATORS,

}


# ==================================================
# KOBO FIELD MAPPING
# ==================================================

KOBO_FIELD_MAPPING = {

    "local_quero_mais": QUERO_MAIS,

    "bairro_natal": NEIGHBORHOOD,

    "estado": STATE,

    "localidade_shalom": MISSION,

    "espaco_halleluya": EVENT_SPACE,

}


# ==================================================
# FIXED CHOICES
# ==================================================

FIXED_CHOICES = {

    "source": {
        "kobo": "Kobo",
        "manual": "Manual",
    },

    "faixa_etaria": {

        "01 - Até 17": "Até 17",

        "02 - 18 a 24": "18 a 24",

        "03 - 25 a 34": "25 a 34",

        "04 - 35 a 44": "35 a 44",

        "05 - 45 a 59": "45 a 59",

        "06 - 60 ou mais": "60 ou mais",

    },

    "categoria_residencia": {

        "Natal": "Natal",

        "Interior e demais municípios do RN":
            "Demais municípios do RN",

        "Fora do RN": "Fora do RN",

    },

}


# ==================================================
# DEFAULT RESULT COLUMNS
# ==================================================

DEFAULT_COLUMNS = [

    "id",

    "nome",

    "telefone_normalizado",

    "idade",

    "data_cadastro",

    "hora_cadastro",

    "local_quero_mais",

    "cidade_residencia",

    "primeira_vez",

]

# ==================================================
# SELECTION MODES
# ==================================================

SELECTION_MODES = {

    "all":
        "Todos os registros",

    "distinct":
        "Um registro por valor distinto",

    "unique":
        "Apenas valores não repetidos",

    "frequency":
        "Valores distintos e frequências",

}


KEEP_OPTIONS = {

    "latest":
        "Cadastro mais recente",

    "oldest":
        "Cadastro mais antigo",

}

# ==================================================
# HELPER FUNCTIONS
# ==================================================

def field_label(field):

    return QUERY_FIELDS.get(
        field,
        (field, "text")
    )[0]


def field_type(field):

    return QUERY_FIELDS[field][1]


def get_operators(field):

    return OPERATORS_BY_TYPE[
        field_type(field)
    ]


def get_query_choices(field):

    if field in FIXED_CHOICES:

        return FIXED_CHOICES[field]


    if field in (
        "cidade_rn",
        "cidade_residencia"
    ):

        return {
            city: city
            for city in RN_MUNICIPALITIES
        }


    kobo_field = KOBO_FIELD_MAPPING.get(field)

    if kobo_field is not None:

        return get_choices(kobo_field)


    return {}


def format_query_value(field, value, record=None):

    if value is None:

        return None


    if field_type(field) == "boolean":

        return "Sim" if value else "Não"


    if field in FIXED_CHOICES:

        return FIXED_CHOICES[field].get(
            value,
            value
        )


    if field == "bairro_natal_completo":

        record = record or {}

        if record.get("bairro_natal") == "outro":

            return value

        return display_value(
            NEIGHBORHOOD,
            value
        )


    if field in KOBO_FIELD_MAPPING:

        record = record or {}

        return display_value(
            KOBO_FIELD_MAPPING[field],
            value,
            state=record.get("estado")
        )


    return value
