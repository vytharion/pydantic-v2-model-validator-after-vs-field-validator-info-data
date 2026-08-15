from pydantic import BaseModel, EmailStr, Field, ValidationInfo, field_validator


class MisorderedUserRegistration(BaseModel):
    # password_confirm is declared BEFORE password on purpose. Pydantic v2
    # validates fields in declaration order and only exposes already-validated
    # siblings via ValidationInfo.data, so the confirm-match check below
    # silently degrades to a no-op when the two fields disagree.
    username: str = Field(min_length=3, max_length=32)
    email: EmailStr
    password_confirm: str = Field(min_length=8)
    password: str = Field(min_length=8)

    @field_validator("password_confirm")
    @classmethod
    def _password_confirm_matches_password(
        cls, value: str, info: ValidationInfo
    ) -> str:
        password = info.data.get("password")
        if password is None:
            return value
        if value != password:
            raise ValueError("password_confirm does not match password")
        return value
