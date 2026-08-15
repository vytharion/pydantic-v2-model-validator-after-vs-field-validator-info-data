import pytest
from fastapi.testclient import TestClient

from pydantic_validators_demo import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_robust_endpoint_accepts_valid_payload(client: TestClient) -> None:
    response = client.post(
        "/register/robust",
        json={
            "username": "ada",
            "email": "ada@example.com",
            "password_confirm": "hunter2hunter2",
            "password": "hunter2hunter2",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "ada"
    assert body["email"] == "ada@example.com"


def test_robust_endpoint_rejects_password_mismatch_at_model_loc(
    client: TestClient,
) -> None:
    # model_validator(mode='after') on RobustUserRegistration raises a plain
    # ValueError; FastAPI surfaces it as type='value_error' with loc anchored
    # at ['body'] because the failure came from validating the whole body
    # model, not any one field.
    response = client.post(
        "/register/robust",
        json={
            "username": "ada",
            "email": "ada@example.com",
            "password_confirm": "one-value-8",
            "password": "a-different-8",
        },
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    mismatch = [
        err for err in errors if "does not match password" in err["msg"]
    ]
    assert len(mismatch) == 1
    assert mismatch[0]["loc"] == ["body"]
    assert mismatch[0]["type"] == "value_error"


def test_robust_endpoint_rejects_aliased_payload_because_no_before_hook(
    client: TestClient,
) -> None:
    # RobustUserRegistration has no mode='before' hook, so legacy keys never
    # rename. The HTTP surface returns 422 with one 'missing' error per
    # canonical field the aliased payload failed to supply.
    response = client.post(
        "/register/robust",
        json={
            "user_name": "ada",
            "email_addr": "ada@example.com",
            "pwd": "hunter2hunter2",
            "confirm_password": "hunter2hunter2",
        },
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    missing_locs = {tuple(err["loc"]) for err in errors if err["type"] == "missing"}
    assert ("body", "username") in missing_locs
    assert ("body", "email") in missing_locs
    assert ("body", "password") in missing_locs
    assert ("body", "password_confirm") in missing_locs


def test_normalizing_endpoint_accepts_legacy_aliases(client: TestClient) -> None:
    # mode='before' remaps user_name→username, pwd→password, etc. on the raw
    # JSON body BEFORE per-field coercion, so the endpoint returns 201 and
    # echoes the canonical field names in the response body.
    response = client.post(
        "/register/normalizing",
        json={
            "user_name": "ada",
            "email_addr": "ada@example.com",
            "pwd": "hunter2hunter2",
            "confirm_password": "hunter2hunter2",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body == {
        "username": "ada",
        "email": "ada@example.com",
        "password_confirm": "hunter2hunter2",
        "password": "hunter2hunter2",
    }


def test_normalizing_endpoint_strips_whitespace_from_json_body(
    client: TestClient,
) -> None:
    response = client.post(
        "/register/normalizing",
        json={
            "username": "  ada  ",
            "email": "  ada@example.com  ",
            "password": "  hunter2hunter2  ",
            "password_confirm": "  hunter2hunter2  ",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "ada"
    assert body["email"] == "ada@example.com"
    assert body["password"] == "hunter2hunter2"


def test_normalizing_endpoint_runs_before_hook_prior_to_min_length(
    client: TestClient,
) -> None:
    # '  ab  ' is six chars and would trivially pass min_length=3 if the raw
    # string reached the field validator. The 422 with type='string_too_short'
    # can only fire if the before hook trimmed the value to 'ab' first —
    # locks the before→coerce→after ordering into the HTTP surface.
    response = client.post(
        "/register/normalizing",
        json={
            "username": "  ab  ",
            "email": "ada@example.com",
            "password": "hunter2hunter2",
            "password_confirm": "hunter2hunter2",
        },
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    username_errors = [
        err for err in errors if tuple(err["loc"]) == ("body", "username")
    ]
    assert len(username_errors) == 1
    assert username_errors[0]["type"] == "string_too_short"


def test_normalizing_endpoint_after_hook_still_fires_on_aliased_payload(
    client: TestClient,
) -> None:
    # Aliased payload survives the before rename, gets coerced field-by-field,
    # then trips the after cross-field password check. loc anchors at ['body']
    # because a mode='after' failure targets the whole model, not any field.
    response = client.post(
        "/register/normalizing",
        json={
            "user_name": "ada",
            "email_addr": "ada@example.com",
            "pwd": "hunter2hunter2",
            "confirm_password": "different-value-8",
        },
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert len(errors) == 1
    assert errors[0]["loc"] == ["body"]
    assert "does not match password" in errors[0]["msg"]


def test_normalizing_endpoint_per_field_failure_blocks_after_hook(
    client: TestClient,
) -> None:
    # If any per-field validator fails, mode='after' never runs. The response
    # must contain the min_length errors for both password fields and NEVER
    # the cross-field 'does not match password' message.
    response = client.post(
        "/register/normalizing",
        json={
            "username": "ada",
            "email": "ada@example.com",
            "password": "short",
            "password_confirm": "tiny",
        },
    )

    assert response.status_code == 422
    errors = response.json()["detail"]
    error_locs = {tuple(err["loc"]) for err in errors}
    assert ("body", "password") in error_locs
    assert ("body", "password_confirm") in error_locs
    assert not any(
        "does not match password" in err["msg"] for err in errors
    )
