from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    wialon_base_url: str = 'https://hst-api.wialon.com/wialon/ajax.html'
    wialon_token: str
    wialon_report_resource_id: int = 600148718
    wialon_report_template_id: int = 6
    wialon_report_object_id: int = 601661605
    wialon_report_object_sec_id: int = 0

    database_url: str
    tz: str = 'Europe/Istanbul'
    app_host: str = '127.0.0.1'
    app_port: int = 8016


@lru_cache
def get_settings() -> Settings:
    return Settings()
