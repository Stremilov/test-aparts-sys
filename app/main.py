from fastapi import FastAPI, Request
import logging
import time
from .routers.excel import router as excel_router
from .routers.qa import router as qa_router
from .routers.agent import router as agent_router
from .routers.rag import router as rag_router
from .logging_config import setup_logging

tags_metadata = [
	{"name": "excel", "description": "Доступ к Excel-файлам из Google Drive: список, предпросмотр, выгрузка строк."},
	{"name": "qa", "description": "Быстрые ответы на основе таблицы: по ячейке и поиску по названию."},
	{"name": "agent", "description": "Полный LLM-агент: ищет инструмент, подтягивает страницу и формирует ответ."},
 	{"name": "rag", "description": "RAG: построение индекса эмбеддингов и ответы с поиском по контексту."},
]

setup_logging()
logger = logging.getLogger("app")

app = FastAPI(
	title="Drive Excel QA API",
	description=(
		"API для чтения Excel из Google Drive и ответов на вопросы по данным таблицы.\n"
		"Содержимое таблицы: 2 колонки — название инструмента и ссылка на раздел."
	),
	version="1.0.0",
	openapi_tags=tags_metadata,
)

@app.middleware("http")
async def log_requests(request: Request, call_next):
	start = time.time()
	response = await call_next(request)
	duration_ms = int((time.time() - start) * 1000)
	logger.info("%s %s %s %dms", request.method, request.url.path, response.status_code, duration_ms)
	return response

@app.get(
	"/health",
	summary="Проверка работоспособности",
	description="Возвращает статус сервиса и пригоден для health-check мониторинга.",
	responses={200: {"description": "Сервис отвечает и готов к работе"}},
)
def health():
	return {"status": "ok"}

app.include_router(excel_router, prefix="/excel", tags=["excel"])
app.include_router(qa_router, prefix="/qa", tags=["qa"])
app.include_router(agent_router, prefix="/agent", tags=["agent"])
app.include_router(rag_router, prefix="/rag", tags=["rag"])
