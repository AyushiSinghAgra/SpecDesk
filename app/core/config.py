from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "SpecDesk"
    DATABASE_URL: str = "sqlite:///./specdesk.db"
    SECRET_KEY: str 
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    MODEL_NAME : str
    MY_OPENAIAPI_KEY : str 

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def OPENAI_API_KEY(self) -> str:
        return self.MY_OPENAIAPI_KEY

@lru_cache
def get_settings() -> Settings:
    return Settings()



settings = get_settings()
