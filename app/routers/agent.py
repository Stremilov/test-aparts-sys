from fastapi import APIRouter, Depends
import logging
from pydantic import BaseModel
from typing import Optional

from ..services.agent_service import AgentService
from ..dependencies import get_agent
from ..models import TableRow

router = APIRouter()
logger = logging.getLogger("router.agent")

class AgentAnswerRequest(BaseModel):
	file_id: str
	question: str
	sheet_name: Optional[str] = None
	max_rows: int = 200

class AgentAnswerResponse(BaseModel):
	answer: str
	context_rows: list[TableRow]

@router.post(
	"/answer",
	response_model=AgentAnswerResponse,
	summary="Ответ LLM-агента по данным таблицы",
	description=(
		"Находит наиболее релевантный инструмент (fuzzy-поиск), при наличии ссылки"
		" подтягивает HTML страницы и извлекает текст, а затем формирует ответ через LLM."
	),
	responses={
		200: {"description": "Ответ и контекст сформированы"},
		500: {"description": "Внутренняя ошибка агента/LLM"},
	},
)
async def agent_answer(body: AgentAnswerRequest, service: AgentService = Depends(get_agent)):
	answer, rows = await service.answer(
		file_id=body.file_id,
		question=body.question,
		sheet_name=body.sheet_name,
		max_rows=body.max_rows,
	)
	logger.info("POST /agent/answer file=%s rows_ctx=%d", body.file_id, len(rows))
	return AgentAnswerResponse(answer=answer, context_rows=rows)
