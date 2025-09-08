from fastapi import Depends
from .core.settings import Settings, get_settings
from .services.google_drive_service import GoogleDriveService
from .services.excel_service import ExcelService
from .services.llm_service import LLMService
from .services.embedding_service import EmbeddingService
from .services.rag_service import RAGService
from .services.agent_service import AgentService


def get_drive(settings: Settings = Depends(get_settings)) -> GoogleDriveService:
	return GoogleDriveService(service_account_json_path=settings.google_service_account_json_path)


def get_excel() -> ExcelService:
	return ExcelService()


def get_llm(settings: Settings = Depends(get_settings)) -> LLMService:
	provider = "openai" if settings.openai_api_key else "local"
	return LLMService(provider=provider)


def get_embed() -> EmbeddingService:
	return EmbeddingService()


def get_rag() -> RAGService:
	return RAGService()


def get_agent() -> AgentService:
	return AgentService()


