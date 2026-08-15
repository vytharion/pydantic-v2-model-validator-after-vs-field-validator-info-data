import pytest
from pydantic import ValidationError

from pydantic_validators_demo import MisorderedUserRegistration, UserRegistration


def test_misordered_model_accepts_matching_passwords():
    user = MisorderedUserRegistration(
        username="ada",
        email="ada@example.com",
        password_confirm="hunter2hunter2",
        password="hunter2hunter2",
    )

    assert user.password == user.password_confirm


def test_misordered_model_silently_accepts_mismatched_passwords():
    # The pitfall: because password_confirm is declared before password,
    # info.data has no "password" key when the field_validator runs, so the
    # confirm-match check short-circuits and returns the value untouched.
    user = MisorderedUserRegistration(
        username="ada",
        email="ada@example.com",
        password_confirm="one-value-8",
        password="a-different-8",
    )

    assert user.password_confirm == "one-value-8"
    assert user.password == "a-different-8"
    assert user.password != user.password_confirm


def test_correctly_ordered_model_rejects_the_same_mismatch():
    # Same payload, correctly ordered model: the check fires because
    # password has already been validated when password_confirm runs.
    with pytest.raises(ValidationError) as exc_info:
        UserRegistration(
            username="ada",
            email="ada@example.com",
            password="a-different-8",
            password_confirm="one-value-8",
        )

    errors = exc_info.value.errors()
    assert any(
        err["loc"] == ("password_confirm",)
        and "does not match password" in err["msg"]
        for err in errors
    )


def test_misordered_model_still_enforces_min_length_on_each_field():
    # The pitfall is scoped to the cross-field check. Per-field constraints
    # (min_length on password / password_confirm) still fire independently
    # because they don't depend on info.data at all.
    with pytest.raises(ValidationError) as exc_info:
        MisorderedUserRegistration(
            username="ada",
            email="ada@example.com",
            password_confirm="short",
            password="short",
        )

    error_locs = {err["loc"] for err in exc_info.value.errors()}
    assert ("password_confirm",) in error_locs
    assert ("password",) in error_locs
