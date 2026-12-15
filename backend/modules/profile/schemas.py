from pydantic import BaseModel, Field, ConfigDict


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )

    full_name: str = Field(min_length=2, max_length=100)
    professional_title: str | None = Field(
        default=None, max_length=100
    )
    phone: str | None = Field(
        default=None, max_length=30
    )


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(
        min_length=1, max_length=256
    )
    new_password: str = Field(
        min_length=8, max_length=256
    )
