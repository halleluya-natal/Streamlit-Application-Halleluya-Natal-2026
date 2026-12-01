
import re

from field_config import (
    NAME,
    PHONE,
    RAW_PHONE,
    NORMALIZED_PHONE,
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
    EVENT_SPACE,
    EDITABLE_FIELDS,
    CALCULATED_FIELDS,
    CHOICE_LISTS,
    get_choices
)


# TELEPHONE PROCESSING

def clean_phone(phone):

    return re.sub(
        r"[ ()+\-]",
        "",
        str(phone or "")
    )


def validate_phone(phone):

    raw = clean_phone(phone)

    if not re.fullmatch(r"[0-9]{7,15}", raw):
        return False

    if re.search(r"(.)\1{7,}", raw):
        return False

    return True


def normalize_phone(phone):

    phone = str(phone or "").strip()

    if not validate_phone(phone):
        raise ValueError(
            "Insira um número de telefone válido."
        )

    raw = clean_phone(phone)

    # International telephone

    if phone.startswith("+") or phone.startswith("00"):

        if raw.startswith("00"):
            raw = raw[2:]

        return "+" + raw

    # Local number with eight digits

    if len(raw) == 8:

        if raw.startswith(("8", "9")):
            raw = "9" + raw

        return "+5584" + raw

    # Local number with nine digits

    if len(raw) == 9:

        return "+5584" + raw

    # Brazilian number with area code

    valid_ddd = re.match(
        r"^(1[1-9]|[2-9][1-9])",
        raw
    )

    if len(raw) == 10 and valid_ddd:

        ddd = raw[:2]
        number = raw[2:]

        if number.startswith(("8", "9")):
            number = "9" + number

        return "+55" + ddd + number

    if (
        len(raw) == 11
        and valid_ddd
        and raw[2] == "9"
    ):

        return "+55" + raw

    # Remaining formats

    return "+" + raw


# FIELD VISIBILITY

def visible_fields(data):

    fields = [
        NAME,
        PHONE,
        AGE,
        QUERO_MAIS,
        LIVES_IN_NATAL
    ]

    if data.get(LIVES_IN_NATAL) == "sim":

        fields.append(NEIGHBORHOOD)

        if data.get(NEIGHBORHOOD) == "outro":
            fields.append(OTHER_NEIGHBORHOOD)

    elif data.get(LIVES_IN_NATAL) == "n_o":

        fields.append(LIVES_IN_RN)

        if data.get(LIVES_IN_RN) == "sim":

            fields.append(RN_CITY)

        elif data.get(LIVES_IN_RN) == "n_o":

            fields.append(STATE)

            if data.get(STATE):
                fields.append(MISSION)

    fields.extend([
        FIRST_TIME,
        EVENT_SPACE
    ])

    return fields


# GEOGRAPHICAL CONSISTENCY

def clean_geography(data):

    result = dict(data)

    geographical_fields = [
        NEIGHBORHOOD,
        OTHER_NEIGHBORHOOD,
        LIVES_IN_RN,
        RN_CITY,
        STATE,
        MISSION
    ]

    visible = visible_fields(result)

    for field in geographical_fields:

        if field not in visible:
            result[field] = None

    state = result.get(STATE)
    mission = result.get(MISSION)

    if mission:

        valid_missions = get_choices(
            MISSION,
            state=state
        )

        if mission not in valid_missions:
            result[MISSION] = None

    return result


# RECORD VALIDATION

def validate_record(data):

    errors = []

    if not str(data.get(NAME) or "").strip():

        errors.append(
            "O nome é obrigatório."
        )

    if not validate_phone(data.get(PHONE)):

        errors.append(
            "Insira um número de telefone válido."
        )

    age = data.get(AGE)

    if age not in (None, ""):

        try:

            age_text = str(age).strip()

            if not re.fullmatch(
                r"[0-9]+",
                age_text
            ):
                raise ValueError()

            age_number = int(age_text)

            if not 1 <= age_number <= 150:
                raise ValueError()

        except (ValueError, TypeError):

            errors.append(
                "A idade deve ser um número "
                "inteiro entre 1 e 150."
            )

    for field in visible_fields(data):

        if field not in CHOICE_LISTS:
            continue

        value = data.get(field)

        if value in (None, ""):
            continue

        choices = get_choices(
            field,
            state=data.get(STATE)
        )

        if value not in choices:

            errors.append(
                f"Opção inválida: {field}"
            )

    return errors


# PREPARE A NEW MANUAL RECORD

def prepare_manual_record(data):

    result = {
        key: value
        for key, value in data.items()
        if key in EDITABLE_FIELDS
    }

    result = clean_geography(result)

    errors = validate_record(result)

    if errors:
        raise ValueError("\n".join(errors))

    result[NAME] = str(result[NAME]).strip()

    if result.get(AGE) not in (None, ""):
        result[AGE] = int(result[AGE])

    result[RAW_PHONE] = clean_phone(
        result[PHONE]
    )

    result[NORMALIZED_PHONE] = normalize_phone(
        result[PHONE]
    )

    return result


# PREPARE CORRECTIONS

def prepare_corrections(
    raw_data,
    existing_corrections,
    edited_values
):

    previous = dict(existing_corrections or {})

    for key in edited_values:

        if key not in EDITABLE_FIELDS:
            raise ValueError(
                f"Field is not editable: {key}"
            )

    effective = {
        **raw_data,
        **previous,
        **edited_values
    }

    effective = clean_geography(effective)

    errors = validate_record(effective)

    if errors:
        raise ValueError("\n".join(errors))

    if PHONE in edited_values:

        effective[RAW_PHONE] = clean_phone(
            effective[PHONE]
        )

        effective[NORMALIZED_PHONE] = normalize_phone(
            effective[PHONE]
        )

    allowed = set(
        EDITABLE_FIELDS + CALCULATED_FIELDS
    )

    # Preserve unrelated existing corrections.

    corrections = {
        key: value
        for key, value in previous.items()
        if key not in allowed
    }

    # Store only differences from the original.

    for key in allowed:

        if key not in effective:
            continue

        value = effective[key]

        if value != raw_data.get(key):

            corrections[key] = value

    return corrections
