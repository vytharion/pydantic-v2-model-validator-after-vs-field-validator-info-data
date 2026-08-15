from typing import Self

from pydantic import BaseModel, EmailStr, Field, model_validator


class RobustUserRegistration(BaseModel):
    # Field order deliberately mirrors MisorderedUserRegistration so the
    # only variable under test is the validator style. model_validator
    # runs AFTER every field has been coerced and per-field-validated,
    # so `self` here is a fully-populated instance rather than the
    # partial dict exposed via ValidationInfo.data.
    username: str = Field(min_length=3, max_length=32)
    email: EmailStr
    password_confirm: str = Field(min_length=8)
    password: str = Field(min_length=8)

    @model_validator(mode="after")
    def _password_and_confirm_match(self) -> Self:
        if self.password != self.password_confirm:
            raise ValueError("password_confirm does not match password")
        return self
