
import streamlit as st

from field_config import (
    NAME,
    PHONE,
    AGE,
    RAW_PHONE,
    NORMALIZED_PHONE,
    QUERO_MAIS,
    LIVES_IN_NATAL,
    NEIGHBORHOOD,
    OTHER_NEIGHBORHOOD,
    LIVES_IN_RN,
    RN_CITY,
    RN_MUNICIPALITIES,
    STATE,
    MISSION,
    FIRST_TIME,
    EVENT_SPACE,
    FIELD_LABELS,
    EDITABLE_FIELDS,
    REQUIRED_FIELDS,
    CHOICE_LISTS,
    get_choices,
    display_value
)

from data_processing import (
    validate_phone,
    normalize_phone,
    clean_geography
)


# ==================================================
# FIELD COMPONENTS
# ==================================================

def render_field(
    field,
    value=None,
    key_prefix="record",
    state=None
):

    label = FIELD_LABELS.get(field, field)

    if field in REQUIRED_FIELDS:
        label += " *"

    widget_key = f"{key_prefix}_{field}"


    # RIO GRANDE DO NORTE MUNICIPALITY DROPDOWN

    if field == RN_CITY:

        options = [None] + RN_MUNICIPALITIES.copy()

        # Preserve historical values imported from Kobo.

        if value not in (None, ""):

            if value not in options:
                options.append(value)

        if value == "":
            value = None

        index = (
            options.index(value)
            if value in options
            else 0
        )

        def format_city(city):

            if city is None:
                return "Selecione o município..."

            if city not in RN_MUNICIPALITIES:
                return f"{city} (valor original)"

            return city

        return st.selectbox(
            label,
            options=options,
            index=index,
            format_func=format_city,
            key=widget_key
        )

    
    # DROPDOWN FIELDS

    if field in CHOICE_LISTS:

        choices = get_choices(
            field,
            state=state
        )

        options = [None] + list(choices.keys())

        # Preserve historical choice codes.

        if value not in (None, ""):
            if value not in options:
                options.append(value)

        if value == "":
            value = None

        index = (
            options.index(value)
            if value in options
            else 0
        )

        # Reset mission widget when state changes.

        if field == MISSION:
            widget_key += f"_{state}"

        def format_option(option):

            if option is None:
                return "Selecione..."

            return choices.get(
                option,
                f"{option} (opção antiga)"
            )

        return st.selectbox(
            label,
            options=options,
            index=index,
            format_func=format_option,
            key=widget_key
        )

    # AGE

    if field == AGE:

        age_text = st.text_input(
            label,
            value=(
                str(value)
                if value is not None
                else ""
            ),
            placeholder="Idade em anos",
            key=widget_key
        )

        age_text = age_text.strip()

        if not age_text:
            return None

        if age_text.isascii() and age_text.isdigit():
            return int(age_text)

        return age_text

    # TEXT FIELDS

    return st.text_input(
        label,
        value=(
            str(value)
            if value is not None
            else ""
        ),
        key=widget_key
    )


# ==================================================
# COMPLETE REGISTRATION FORM
# ==================================================

def render_registration_form(
    initial_data=None,
    original_data=None,
    key_prefix="registration"
):

    initial_data = dict(initial_data or {})

    editing = original_data is not None

    original_data = dict(original_data or {})

    values = dict(initial_data)

    def render(field):

        current_value = values.get(field)

        if editing:

            col_original, col_edit = st.columns(
                [1, 1]
            )

            with col_original:

                st.caption(
                    FIELD_LABELS.get(field, field)
                )

                original_value = display_value(
                    field,
                    original_data.get(field),
                    state=original_data.get(STATE)
                )

                st.text(
                    original_value or "—"
                )

            with col_edit:

                if field in EDITABLE_FIELDS:

                    new_value = render_field(
                        field,
                        value=current_value,
                        key_prefix=key_prefix,
                        state=values.get(STATE)
                    )

                else:

                    new_value = current_value

                    st.caption("Somente leitura")

                    st.text(
                        display_value(
                            field,
                            current_value,
                            state=values.get(STATE)
                        ) or "—"
                    )

        else:

            if field in EDITABLE_FIELDS:

                new_value = render_field(
                    field,
                    value=current_value,
                    key_prefix=key_prefix,
                    state=values.get(STATE)
                )

            else:

                new_value = current_value

        values[field] = new_value

        return new_value

    # COLUMN HEADINGS

    if editing:

        left, right = st.columns(2)

        left.markdown(
            "**Original — somente leitura**"
        )

        right.markdown(
            "**Dados tratados — editável**"
        )

    # PERSONAL INFORMATION

    st.subheader("Dados pessoais")

    render(NAME)

    phone = render(PHONE)

    if phone:

        if validate_phone(phone):

            normalized = normalize_phone(phone)

            st.caption(
                f"Telefone normalizado: {normalized}"
            )

        else:

            st.warning(
                "Insira um número de telefone válido."
            )

    render(AGE)

    # HALLELUYA QUERO MAIS

    st.divider()

    st.subheader("Halleluya Quero Mais")

    render(QUERO_MAIS)

    # GEOGRAPHICAL INFORMATION

    st.divider()

    st.subheader("Localização")

    lives_in_natal = render(LIVES_IN_NATAL)

    if lives_in_natal == "sim":

        neighborhood = render(NEIGHBORHOOD)

        if neighborhood == "outro":

            render(OTHER_NEIGHBORHOOD)

    elif lives_in_natal == "n_o":

        lives_in_rn = render(LIVES_IN_RN)

        if lives_in_rn == "sim":

            render(RN_CITY)

        elif lives_in_rn == "n_o":

            state = render(STATE)

            if state:

                # Remove incompatible mission when
                # the selected state has changed.

                if state != initial_data.get(STATE):

                    valid_missions = get_choices(
                        MISSION,
                        state=state
                    )

                    if values.get(MISSION) not in valid_missions:
                        values[MISSION] = None

                render(MISSION)

    # FESTIVAL EXPERIENCE

    st.divider()

    st.subheader("Experiência no Halleluya")

    render(FIRST_TIME)

    render(EVENT_SPACE)

    # CLEAR INCOMPATIBLE GEOGRAPHICAL ANSWERS

    return clean_geography(values)


# ==================================================
# IDENTIFY CHANGED VALUES
# ==================================================

def get_edited_values(
    initial_data,
    submitted_data
):

    changes = {}

    for field in EDITABLE_FIELDS:

        if field not in submitted_data:
            continue

        previous = initial_data.get(field)
        current = submitted_data.get(field)

        # Treat empty text and null as equivalent.

        if previous in (None, ""):
            previous = None

        if current in (None, ""):
            current = None

        # Avoid unnecessary age corrections when
        # Kobo stores integers as strings.

        if field == AGE:

            if previous is not None:
                previous = str(previous)

            if current is not None:
                current = str(current)

        if previous != current:

            changes[field] = submitted_data[field]

            if submitted_data[field] == "":
                changes[field] = None

    return changes
