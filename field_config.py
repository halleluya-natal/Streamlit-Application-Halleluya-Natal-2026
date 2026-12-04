
import json
from pathlib import Path


# LOAD KOBO SCHEMA

SCHEMA_PATH = (
    Path(__file__).parent / "kobo_form_schema.json"
)

with open(SCHEMA_PATH, encoding="utf-8") as file:
    SCHEMA = json.load(file)


# FIELD PATHS

GROUP = "group_gn0us58"
OUTSIDE_RN = f"{GROUP}/group_sb7fq85"

NAME = f"{GROUP}/Nome"
PHONE = f"{GROUP}/phone_input"
RAW_PHONE = f"{GROUP}/raw_phone"
NORMALIZED_PHONE = f"{GROUP}/telefone_normalizado"
AGE = f"{GROUP}/Idade"

QUERO_MAIS = (
    f"{GROUP}/Em_qual_LOCAL_iria_Halleluya_QUERO_MAIS"
)

LIVES_IN_NATAL = f"{GROUP}/Voc_mora_em_Natal_RN"

NEIGHBORHOOD = (
    f"{GROUP}/Em_qual_bairro_de_Natal_voc_m"
)

OTHER_NEIGHBORHOOD = (
    f"{GROUP}/Escreva_o_nome_do_seu_bairro_e"
)

LIVES_IN_RN = f"{GROUP}/Voc_mora_no_Rio_Grande_do_Nor"

RN_CITY = (
    f"{GROUP}/Escreva_o_nome_da_ci_rte_em_que_voc_mora"
)

STATE = f"{OUTSIDE_RN}/estado"
MISSION = f"{OUTSIDE_RN}/missao"

FIRST_TIME = (
    f"{GROUP}/_sua_primeira_vez_no_Halleluya"
)

EVENT_SPACE = (
    f"{GROUP}/Em_qual_espa_o_do_Ha_luya_voc_est_agora"
)


# FIELD LABELS

FIELD_LABELS = {
    NAME: "Nome",
    PHONE: "Telefone",
    RAW_PHONE: "Telefone sem formatação",
    NORMALIZED_PHONE: "Telefone normalizado",
    AGE: "Idade",
    QUERO_MAIS: "Local do Quero Mais",
    LIVES_IN_NATAL: "Mora em Natal?",
    NEIGHBORHOOD: "Bairro de Natal",
    OTHER_NEIGHBORHOOD: "Outro bairro",
    LIVES_IN_RN: "Mora no RN?",
    RN_CITY: "Cidade do RN",
    STATE: "Estado ou país",
    MISSION: "Localidade Shalom",
    FIRST_TIME: "Primeira vez no Halleluya?",
    EVENT_SPACE: "Espaço do Halleluya"
}


# EDITABLE FIELDS

EDITABLE_FIELDS = [
    NAME,
    PHONE,
    AGE,
    QUERO_MAIS,
    LIVES_IN_NATAL,
    NEIGHBORHOOD,
    OTHER_NEIGHBORHOOD,
    LIVES_IN_RN,
    RN_CITY,
    STATE,
    MISSION,
    FIRST_TIME,
    EVENT_SPACE
]


# AUTOMATICALLY CALCULATED FIELDS

CALCULATED_FIELDS = [
    RAW_PHONE,
    NORMALIZED_PHONE
]


# REQUIRED FIELDS

REQUIRED_FIELDS = [
    NAME,
    PHONE
]


# DEFAULT TABLE COLUMNS

TABLE_FIELDS = [
    NAME,
    NORMALIZED_PHONE,
    AGE,
    QUERO_MAIS,
    LIVES_IN_NATAL,
    NEIGHBORHOOD,
    RN_CITY,
    STATE,
    MISSION,
    FIRST_TIME,
    EVENT_SPACE
]


# SEARCHABLE FIELDS

SEARCH_FIELDS = [
    NAME,
    PHONE,
    NORMALIZED_PHONE
]


# CHOICE LISTS

CHOICE_LISTS = {
    QUERO_MAIS: "rp8pg73",
    LIVES_IN_NATAL: "nk9pq07",
    NEIGHBORHOOD: "va8fj61",
    LIVES_IN_RN: "yp1fb91",
    STATE: "js2sf41",
    MISSION: "qh4xr14",
    FIRST_TIME: "ah8aj08",
    EVENT_SPACE: "wu2th62"
}


# HELPER FUNCTIONS

def get_label(value):

    if isinstance(value, list):
        return next(
            (str(v) for v in value if v),
            ""
        )

    return str(value or "")


def get_choices(field, state=None):

    list_name = CHOICE_LISTS.get(field)

    if list_name is None:
        return {}

    choices = {}

    for choice in SCHEMA["choices"]:

        if choice.get("list_name") != list_name:
            continue

        if field == MISSION:
            if choice.get("estado") != state:
                continue

        code = choice.get("name")

        if code is None:
            code = choice.get("$autovalue")

        if code is None:
            continue

        label = get_label(choice.get("label"))

        choices[code] = label or code

    return choices


def display_value(field, value, state=None):

    if value is None or value == "":
        return ""

    choices = get_choices(field, state)

    return choices.get(value, str(value))


def get_effective_neighborhood(data):

    if data.get(LIVES_IN_NATAL) != "sim":
        return ""

    neighborhood = data.get(NEIGHBORHOOD)

    if neighborhood == "outro":

        custom_neighborhood = str(
            data.get(OTHER_NEIGHBORHOOD) or ""
        ).strip()

        if custom_neighborhood:
            return custom_neighborhood

    return display_value(
        NEIGHBORHOOD,
        neighborhood
    )


def display_record_value(field, data):

    if field == NEIGHBORHOOD:

        return get_effective_neighborhood(data)

    return display_value(
        field,
        data.get(field),
        state=data.get(STATE)
    )


# ==================================================
# RIO GRANDE DO NORTE MUNICIPALITIES
# ==================================================

RN_MUNICIPALITIES_PATH = (
    Path(__file__).parent / "rn_municipalities.json"
)

with open(
    RN_MUNICIPALITIES_PATH,
    encoding="utf-8"
) as file:

    RN_MUNICIPALITIES_DATA = json.load(file)


RN_MUNICIPALITIES = sorted(
    {
        municipality["nome"]
        for municipality in RN_MUNICIPALITIES_DATA
    },
    key=str.casefold
)
