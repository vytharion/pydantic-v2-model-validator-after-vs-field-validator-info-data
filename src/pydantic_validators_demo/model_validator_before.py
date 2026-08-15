from typing import Any, Self

from pydantic import BaseModel, EmailStr, Field, model_validator

LEGACY_KEY_ALIASES: dict[str, str] = {
    "confirm_password": "password_confirm",
    "user_name": "username",
    "email_addr": "email",
    "pwd": "password",
}


class NormalizingUserRegistration(BaseModel):
    # Field shape mirrors RobustUserRegistration; the addition is a
    # mode='before' hook that reshapes the raw payload (rename legacy keys,
    # trim whitespace on string values) BEFORE per-field validators see it.
    # mode='after' still runs on the resulting instance for the cross-field
    # password-match check, so this model layers both validator modes.
    username: str = Field(min_length=3, max_length=32)
    email: EmailStr
    password_confirm: str = Field(min_length=8)
    password: str = Field(min_length=8)

    @model_validator(mode="before")
    @classmethod
    def _normalize_raw_payload(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        renamed = {LEGACY_KEY_ALIASES.get(key, key): value for key, value in data.items()}
        return {
            key: value.strip() if isinstance(value, str) else value
            for key, value in renamed.items()
        }

    @model_validator(mode="after")
    def _password_and_confirm_match(self) -> Self:
        if self.password != self.password_confirm:
            raise ValueError("password_confirm does not match password")
        return self
