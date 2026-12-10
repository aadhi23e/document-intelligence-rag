from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class ProviderConfigurationRequest(BaseModel):
    """Credentials and model supplied by the user."""

    api_key: SecretStr = Field(min_length=1, max_length=512)
    model_name: str = Field(min_length=1, max_length=128)

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("api_key")
    @classmethod
    def validate_api_key(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("API key cannot be empty.")

        return SecretStr(value.get_secret_value().strip())

    @field_validator("model_name")
    @classmethod
    def validate_model_name(cls, value: str) -> str:
        normalized = value.strip()

        if not normalized:
            raise ValueError("Model name cannot be empty.")

        return normalized


class ProviderStatusResponse(BaseModel):
    """Safe provider status; never includes credentials."""

    provider: str
    configured: bool
    model_name: str
