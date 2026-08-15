import pytest
from pydantic import ValidationError

from pydantic_validators_demo import UserRegistration


def test_matching_passwords_are_accepted():
    user = UserRegistration(
        username="ada",
        email="ada@example.com",
        password="hunter2hunter2",
        password_confirm="hunter2hunter2",
    )

    assert user.password == user.password_confirm


def test_mismatched_passwords_are_rejected():
    with pytest.raises(ValidationError) as exc_info:
        UserRegistration(
            username="ada",
            email="ada@example.com",
            password="hunter2hunter2",
            password_confirm="different-value-8",
        )

    errors = exc_info.value.errors()
    assert any(
        err["loc"] == ("password_confirm",)
        and "does not match password" in err["msg"]
        for err in errors
    )


def test_short_password_skips_confirm_match_check():
    # `password` fails its own min_length before the field_validator on
    # password_confirm ever sees it, so info.data has no "password" key.
    # The confirm-match check must not crash in that case.
    with pytest.raises(ValidationError) as exc_info:
        UserRegistration(
            username="ada",
            email="ada@example.com",
            password="short",
            password_confirm="short",
        )

    errors = exc_info.value.errors()
    error_locs = {err["loc"] for err in errors}
    assert ("password",) in error_locs
    assert not any(
        "does not match password" in err["msg"] for err in errors
    )
