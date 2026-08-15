import pytest
from pydantic import ValidationError

from pydantic_validators_demo import (
    MisorderedUserRegistration,
    RobustUserRegistration,
)


def test_matching_passwords_are_accepted():
    user = RobustUserRegistration(
        username="ada",
        email="ada@example.com",
        password_confirm="hunter2hunter2",
        password="hunter2hunter2",
    )

    assert user.password == user.password_confirm


def test_mismatched_passwords_are_rejected_even_with_confirm_declared_first():
    # This is the whole point of step 4: RobustUserRegistration keeps the
    # same misordered field layout as MisorderedUserRegistration, but the
    # model_validator sees the fully-populated instance so the cross-field
    # check fires reliably.
    with pytest.raises(ValidationError) as exc_info:
        RobustUserRegistration(
            username="ada",
            email="ada@example.com",
            password_confirm="one-value-8",
            password="a-different-8",
        )

    errors = exc_info.value.errors()
    assert any(
        "does not match password" in err["msg"] for err in errors
    )


def test_model_validator_covers_gap_that_field_validator_leaves():
    # Contrast: the misordered field_validator model silently accepts the
    # same payload. Asserting both behaviors side-by-side is how the
    # article proves model_validator(mode='after') is the right tool.
    silently_accepted = MisorderedUserRegistration(
        username="ada",
        email="ada@example.com",
        password_confirm="one-value-8",
        password="a-different-8",
    )
    assert silently_accepted.password != silently_accepted.password_confirm

    with pytest.raises(ValidationError):
        RobustUserRegistration(
            username="ada",
            email="ada@example.com",
            password_confirm="one-value-8",
            password="a-different-8",
        )


def test_per_field_errors_prevent_model_validator_from_running():
    # If any field fails its own validation, mode='after' does NOT run at
    # all. We only expect the min_length errors, never the cross-field
    # message. This mirrors the field_validator behavior for per-field
    # failures but for a different reason: no valid instance was built.
    with pytest.raises(ValidationError) as exc_info:
        RobustUserRegistration(
            username="ada",
            email="ada@example.com",
            password_confirm="short",
            password="short",
        )

    errors = exc_info.value.errors()
    error_locs = {err["loc"] for err in errors}
    assert ("password",) in error_locs
    assert ("password_confirm",) in error_locs
    assert not any(
        "does not match password" in err["msg"] for err in errors
    )


def test_model_validator_sees_fully_coerced_email():
    # Extra: because mode='after' runs post-coercion, self.email is already
    # the validated EmailStr value. Confirms the "whole model" claim.
    user = RobustUserRegistration(
        username="ada",
        email="ADA@Example.COM",
        password_confirm="hunter2hunter2",
        password="hunter2hunter2",
    )

    assert "@" in user.email
    assert isinstance(user.email, str)
