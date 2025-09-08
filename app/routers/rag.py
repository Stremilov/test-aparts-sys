from fastapi import APIRouter, Depends
import logging
from pydantic import BaseModel
from typing import Optional, List, Dict

from ..services.rag_service import RAGService
from ..dependencies import get_rag

router = APIRouter()
logger = logging.getLogger("router.rag")

class BuildIndexRequest(BaseModel):
	file_id: str
	sheet_name: Optional[str] = None
	max_rows: int = 200
	fetch_pages: bool = True
	chunk_size: int = 800
	chunk_overlap: int = 100

class BuildIndexResponse(BaseModel):
	rows: int
	chunks: int

class RAGAnswerRequest(BaseModel):
	file_id: str
	question: str
	top_k: int = 5

class ContextItem(BaseModel):
	name: str
	url: str
	snippet: str
	score: float

class RAGAnswerResponse(BaseModel):
	answer: str
	contexts: List[ContextItem]

@router.post(
	"/build_index",
	response_model=BuildIndexResponse,
	summary="Построить RAG-индекс по Excel",
	description=(
		"Скачивает Excel, парсит строки, опционально подтягивает страницы,"
		" чанкит тексты и строит эмбеддинги. Индекс сохраняется на диске (.rag)."
	),
)
async def build_index(body: BuildIndexRequest, service: RAGService = Depends(get_rag)):
	res = await service.build_index(
		file_id=body.file_id,
		sheet_name=body.sheet_name,
		max_rows=body.max_rows,
		fetch_pages=body.fetch_pages,
		chunk_size=body.chunk_size,
		chunk_overlap=body.chunk_overlap,
	)
	logger.info("POST /rag/build_index file=%s -> rows=%d chunks=%d", body.file_id, res["rows"], res["chunks"])
	return BuildIndexResponse(**res)

@router.post(
	"/answer",
	response_model=RAGAnswerResponse,
	summary="Ответ через RAG",
	description="Ищет релевантный контекст в индексе и формирует ответ через LLM.",
)
async def rag_answer(body: RAGAnswerRequest, service: RAGService = Depends(get_rag)):
	answer, contexts = await service.answer(file_id=body.file_id, question=body.question, top_k=body.top_k)
	logger.info("POST /rag/answer file=%s top_k=%d ctx=%d", body.file_id, body.top_k, len(contexts))
	return RAGAnswerResponse(answer=answer, contexts=contexts)
