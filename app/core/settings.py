from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	google_service_account_json_path: str | None = None
	google_drive_folder_id: str | None = None

	openai_api_key: str | None = None
	openai_base_url: str = "https://api.openai.com/v1"
	local_llm_base_url: str = "http://localhost:11434/v1"
	llm_model: str = "gpt-4o-mini"

	embedding_model: str = "text-embedding-3-small"
	local_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

	log_level: str = "INFO"

	model_config = SettingsConfigDict(
		env_file=".env",
		env_file_encoding="utf-8",
		case_sensitive=False,
	)


@lru_cache()
def get_settings() -> Settings:
	return Settings()


