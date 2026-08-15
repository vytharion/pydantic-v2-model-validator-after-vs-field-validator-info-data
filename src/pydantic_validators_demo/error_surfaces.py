from typing import Self

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

BANNED_USERNAMES: frozenset[str] = frozenset({"admin", "root", "system"})


class TypedErrorRegistration(BaseModel):
    # Same shape as RobustUserRegistration, but the failures are raised via
    # PydanticCustomError so downstream consumers can key on a stable `type`
    # code and structured `ctx` instead of pattern-matching human-readable
    # `msg` strings.
    username: str = Field(min_length=3, max_length=32)
    email: EmailStr
    password_confirm: str = Field(min_length=8)
    password: str = Field(min_length=8)

    @field_validator("username")
    @classmethod
    def _username_not_banned(cls, value: str) -> str:
        if value.lower() not in BANNED_USERNAMES:
            return value
        raise PydanticCustomError(
            "banned_username",
            "'{username}' is reserved and cannot be registered",
            {"username": value},
        )

    @model_validator(mode="after")
    def _password_and_confirm_match(self) -> Self:
        if self.password == self.password_confirm:
            return self
        raise PydanticCustomError(
            "password_mismatch",
            "password_confirm does not match password",
            {
                "password_len": len(self.password),
                "confirm_len": len(self.password_confirm),
            },
        )
