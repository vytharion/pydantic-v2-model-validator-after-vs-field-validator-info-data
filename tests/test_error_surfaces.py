import pytest
from pydantic import ValidationError

from pydantic_validators_demo import (
    RobustUserRegistration,
    TypedErrorRegistration,
    UserRegistration,
)


def test_typed_error_registration_accepts_valid_payload():
    user = TypedErrorRegistration(
        username="ada",
        email="ada@example.com",
        password_confirm="hunter2hunter2",
        password="hunter2hunter2",
    )

    assert user.username == "ada"
    assert user.password == user.password_confirm


def test_field_level_error_carries_field_loc_and_custom_type():
    # A PydanticCustomError raised from a @field_validator surfaces with
    # loc=(field_name,) and the custom `type` code we passed in. This is
    # what a UI / API layer can key on to render a stable error message.
    with pytest.raises(ValidationError) as exc_info:
        TypedErrorRegistration(
            username="admin",
            email="ada@example.com",
            password_confirm="hunter2hunter2",
            password="hunter2hunter2",
        )

    errors = exc_info.value.errors()
    banned = [err for err in errors if err["type"] == "banned_username"]
    assert len(banned) == 1
    assert banned[0]["loc"] == ("username",)
    assert banned[0]["ctx"] == {"username": "admin"}


def test_model_level_error_uses_empty_loc_and_custom_type():
    # A PydanticCustomError raised from @model_validator(mode='after') has
    # loc=() — an empty tuple that points at the whole model, not any one
    # field. Consumers that want to render the error next to a field must
    # decide themselves which field to highlight.
    with pytest.raises(ValidationError) as exc_info:
        TypedErrorRegistration(
            username="ada",
            email="ada@example.com",
            password_confirm="different-value-8",
            password="hunter2hunter2",
        )

    errors = exc_info.value.errors()
    mismatch = [err for err in errors if err["type"] == "password_mismatch"]
    assert len(mismatch) == 1
    assert mismatch[0]["loc"] == ()
    assert mismatch[0]["ctx"] == {
        "password_len": len("hunter2hunter2"),
        "confirm_len": len("different-value-8"),
    }


def test_robust_registration_uses_default_value_error_type_at_model_level():
    # Contrast: raising a plain ValueError inside @model_validator produces
    # type='value_error' with loc=(). Fine for prototypes; brittle for any
    # consumer that wants to dispatch on the specific failure mode.
    with pytest.raises(ValidationError) as exc_info:
        RobustUserRegistration(
            username="ada",
            email="ada@example.com",
            password_confirm="one-value-8",
            password="a-different-8",
        )

    errors = exc_info.value.errors()
    assert len(errors) == 1
    assert errors[0]["type"] == "value_error"
    assert errors[0]["loc"] == ()


def test_field_validator_plain_value_error_uses_value_error_type_at_field_loc():
    # Contrast the field-level surface: UserRegistration raises a plain
    # ValueError inside @field_validator("password_confirm"), which lands as
    # type='value_error' with loc=('password_confirm',). Same `type` string
    # as the model-level variant above — only the `loc` disambiguates them.
    with pytest.raises(ValidationError) as exc_info:
        UserRegistration(
            username="ada",
            email="ada@example.com",
            password="hunter2hunter2",
            password_confirm="different-value-8",
        )

    errors = exc_info.value.errors()
    mismatch = [
        err
        for err in errors
        if "does not match password" in err["msg"]
    ]
    assert len(mismatch) == 1
    assert mismatch[0]["type"] == "value_error"
    assert mismatch[0]["loc"] == ("password_confirm",)


def test_per_field_failure_blocks_model_validator_from_running():
    # Same invariant as step 4: if any field fails its own validation,
    # mode='after' never runs, so `password_mismatch` cannot appear in the
    # error list even though the two values differ.
    with pytest.raises(ValidationError) as exc_info:
        TypedErrorRegistration(
            username="ada",
            email="ada@example.com",
            password_confirm="short",
            password="tiny",
        )

    errors = exc_info.value.errors()
    error_types = {err["type"] for err in errors}
    error_locs = {err["loc"] for err in errors}
    assert "password_mismatch" not in error_types
    assert ("password",) in error_locs
    assert ("password_confirm",) in error_locs


def test_field_validator_failure_also_blocks_model_validator():
    # A field_validator failure — even a "coerced fine, semantically invalid"
    # one like banned_username — still blocks mode='after' from running. The
    # rule is uniform: ANY field failure → no model_validator. This is why
    # cross-field checks belong at the model layer, not duplicated on both
    # fields with defensive info.data lookups.
    with pytest.raises(ValidationError) as exc_info:
        TypedErrorRegistration(
            username="root",
            email="ada@example.com",
            password_confirm="one-value-8",
            password="a-different-8",
        )

    error_types = {err["type"] for err in exc_info.value.errors()}
    assert "banned_username" in error_types
    assert "password_mismatch" not in error_types
