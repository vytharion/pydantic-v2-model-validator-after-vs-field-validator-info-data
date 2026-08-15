from pydantic import BaseModel, EmailStr, Field, ValidationInfo, field_validator


class UserRegistration(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: EmailStr
    password: str = Field(min_length=8)
    password_confirm: str = Field(min_length=8)

    @field_validator("password_confirm")
    @classmethod
    def _password_confirm_matches_password(
        cls, value: str, info: ValidationInfo
    ) -> str:
        # info.data holds fields validated BEFORE password_confirm; if
        # `password` failed its own validation it will be absent here.
        password = info.data.get("password")
        if password is None:
            return value
        if value != password:
            raise ValueError("password_confirm does not match password")
        return value
