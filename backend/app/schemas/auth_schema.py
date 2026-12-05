from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=False, allow_inf_nan=False, hide_input_in_errors=True
    )


class LoginRequest(StrictModel):
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return str(value).strip().casefold()


class RegisterRequest(LoginRequest):
    name: str = Field(min_length=2, max_length=100)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if len(value.strip()) < 2 or any(ord(char) < 32 for char in value):
            raise ValueError("Provide a valid display name")
        return value.strip()

    @field_validator("password")
    @classmethod
    def strong_password(cls, value):
        password = value.get_secret_value()
        if len(password) < 12 or not all(
            (
                any(c.islower() for c in password),
                any(c.isupper() for c in password),
                any(c.isdigit() for c in password),
                any(not c.isalnum() and not c.isspace() for c in password),
            )
        ):
            raise ValueError("Use 12-128 characters with upper/lowercase letters, a digit, and a symbol")
        return value


class DeleteAccountRequest(StrictModel):
    confirmation: str = Field(pattern="^DELETE$")
