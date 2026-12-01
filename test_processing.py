
from field_config import *
from data_processing import *


# TEST 1 — TELEPHONE NORMALIZATION

assert normalize_phone(
    "99999-1234"
) == "+5584999991234"

assert normalize_phone(
    "(84) 99999-1234"
) == "+5584999991234"

assert normalize_phone(
    "9888-1234"
) == "+5584998881234"

assert normalize_phone(
    "+351 912345678"
) == "+351912345678"

assert normalize_phone(
    "11999991234"
) == "+5511999991234"

assert not validate_phone("111111111")

print("Telephone tests passed.")


# TEST 2 — MANUAL RECORD

record = prepare_manual_record({
    NAME: "TEST RECORD",
    PHONE: "99999-1234",
    AGE: 25,
    LIVES_IN_NATAL: "sim",
    NEIGHBORHOOD: "potengi"
})

assert record[NORMALIZED_PHONE] == (
    "+5584999991234"
)

assert record[NEIGHBORHOOD] == "potengi"

print("Manual record tests passed.")


# TEST 3 — GEOGRAPHICAL CORRECTION

corrections = prepare_corrections(
    raw_data=record,
    existing_corrections={},
    edited_values={
        LIVES_IN_NATAL: "n_o",
        LIVES_IN_RN: "sim",
        RN_CITY: "Parnamirim"
    }
)

assert corrections[LIVES_IN_NATAL] == "n_o"
assert corrections[NEIGHBORHOOD] is None
assert corrections[RN_CITY] == "Parnamirim"

assert record[NEIGHBORHOOD] == "potengi"

print("Geographical tests passed.")


# TEST 4 — TELEPHONE CORRECTION

corrections = prepare_corrections(
    raw_data=record,
    existing_corrections={},
    edited_values={
        PHONE: "98888-4321"
    }
)

assert corrections[NORMALIZED_PHONE] == (
    "+5584988884321"
)

print("Telephone correction tests passed.")

print("ALL TESTS PASSED")
