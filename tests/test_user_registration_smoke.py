from pydantic_validators_demo import UserRegistration


def test_construct_valid_user_registration():
    user = UserRegistration(
        username="ada",
        email="ada@example.com",
        password="hunter2hunter2",
        password_confirm="hunter2hunter2",
    )

    assert user.username == "ada"
    assert user.email == "ada@example.com"
    assert user.password == "hunter2hunter2"
    assert user.password_confirm == "hunter2hunter2"


def test_short_username_is_rejected():
    from pydantic import ValidationError
    import pytest

    with pytest.raises(ValidationError):
        UserRegistration(
            username="a",
            email="ada@example.com",
            password="hunter2hunter2",
            password_confirm="hunter2hunter2",
        )


def test_short_password_is_rejected():
    from pydantic import ValidationError
    import pytest

    with pytest.raises(ValidationError):
        UserRegistration(
            username="ada",
            email="ada@example.com",
            password="short",
            password_confirm="short",
        )
