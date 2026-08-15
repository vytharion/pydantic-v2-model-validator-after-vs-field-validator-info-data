import pytest
from pydantic import ValidationError

from pydantic_validators_demo import (
    NormalizingUserRegistration,
    RobustUserRegistration,
)


def test_before_validator_normalizes_legacy_aliases():
    # mode='before' remaps legacy key names to their canonical fields
    # BEFORE Pydantic tries to coerce anything. A payload that speaks the
    # older schema still lands on a fully-populated instance.
    user = NormalizingUserRegistration.model_validate(
        {
            "user_name": "ada",
            "email_addr": "ada@example.com",
            "pwd": "hunter2hunter2",
            "confirm_password": "hunter2hunter2",
        }
    )

    assert user.username == "ada"
    assert user.email == "ada@example.com"
    assert user.password == "hunter2hunter2"
    assert user.password_confirm == "hunter2hunter2"


def test_before_validator_strips_whitespace_from_string_fields():
    user = NormalizingUserRegistration.model_validate(
        {
            "username": "  ada  ",
            "email": "  ada@example.com  ",
            "password": "  hunter2hunter2  ",
            "password_confirm": "  hunter2hunter2  ",
        }
    )

    assert user.username == "ada"
    assert user.email == "ada@example.com"
    assert user.password == "hunter2hunter2"


def test_before_normalization_runs_prior_to_min_length_check():
    # A padded value trimmed down to two characters must fail min_length.
    # This is the proof that mode='before' produces the shorter string
    # BEFORE the per-field validator gets to check its length — otherwise
    # the raw '  ab  ' would pass min_length=3 on its untrimmed size.
    with pytest.raises(ValidationError) as exc_info:
        NormalizingUserRegistration.model_validate(
            {
                "username": "  ab  ",
                "email": "ada@example.com",
                "password": "hunter2hunter2",
                "password_confirm": "hunter2hunter2",
            }
        )

    errors = exc_info.value.errors()
    username_errors = [err for err in errors if err["loc"] == ("username",)]
    assert len(username_errors) == 1
    assert username_errors[0]["type"] == "string_too_short"


def test_after_validator_still_runs_on_normalized_instance():
    # mode='before' hands a normalized dict off to Pydantic, which coerces
    # each field and only then invokes mode='after'. The cross-field
    # password check therefore still fires, even for an aliased payload.
    with pytest.raises(ValidationError) as exc_info:
        NormalizingUserRegistration.model_validate(
            {
                "user_name": "ada",
                "email_addr": "ada@example.com",
                "pwd": "hunter2hunter2",
                "confirm_password": "different-value-8",
            }
        )

    errors = exc_info.value.errors()
    assert len(errors) == 1
    assert errors[0]["loc"] == ()
    assert "does not match password" in errors[0]["msg"]


def test_robust_registration_lacks_normalizer_and_rejects_aliased_payload():
    # Contrast against the mode='after'-only variant: RobustUserRegistration
    # has no mode='before' hook, so legacy keys never map to canonical
    # names. Pydantic reports 'missing' for every canonical field the
    # payload failed to supply directly.
    with pytest.raises(ValidationError) as exc_info:
        RobustUserRegistration.model_validate(
            {
                "user_name": "ada",
                "email_addr": "ada@example.com",
                "pwd": "hunter2hunter2",
                "confirm_password": "hunter2hunter2",
            }
        )

    errors = exc_info.value.errors()
    missing_locs = {err["loc"] for err in errors if err["type"] == "missing"}
    assert ("username",) in missing_locs
    assert ("email",) in missing_locs
    assert ("password",) in missing_locs
    assert ("password_confirm",) in missing_locs


def test_before_validator_passes_non_dict_input_through_unchanged():
    # mode='before' receives the raw input Pydantic was handed. When that
    # input is already a model instance (round-trip via model_validate),
    # the normalizer returns it untouched so downstream validation still
    # succeeds on an equal instance.
    original = NormalizingUserRegistration.model_validate(
        {
            "username": "ada",
            "email": "ada@example.com",
            "password": "hunter2hunter2",
            "password_confirm": "hunter2hunter2",
        }
    )

    round_trip = NormalizingUserRegistration.model_validate(original)
    assert round_trip == original
