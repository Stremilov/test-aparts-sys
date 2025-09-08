from fastapi import APIRouter, Depends
import logging
from typing import Optional, List
from ..services.google_drive_service import GoogleDriveService
from ..services.excel_service import ExcelService
from ..dependencies import get_drive, get_excel
from ..models import QAByCellRequest, QARequest, QAResponse, TableRow

router = APIRouter()

excel = ExcelService()
logger = logging.getLogger("router.qa")

@router.post(
	"/explain_by_cell",
	response_model=QAResponse,
	summary="Объяснить инструмент по ячейке",
	description=(
		"Определяет строку по адресу ячейки (например, A2) и возвращает ответ формата"
		" ‘Инструмент: <name>. Ссылка: <url>’, а также контекст (строка)."
	),
	responses={
		200: {"description": "Ответ сформирован"},
		503: {"description": "Ошибка доступа к Drive или чтения Excel"},
	},
)
def explain_by_cell(body: QAByCellRequest, drive: GoogleDriveService = Depends(get_drive)):
	content = drive.download_file(body.file_id)
	name, url = excel.read_cell(content, cell=body.cell, sheet_name=body.sheet_name)
	context = [TableRow(name=name, url=url)] if name or url else []
	answer = f"Инструмент: {name}. Ссылка: {url}" if name or url else "Не найдено"
	logger.info("POST /qa/explain_by_cell file=%s cell=%s -> found=%s", body.file_id, body.cell, bool(context))
	return QAResponse(answer=answer, context_rows=context)

@router.post(
	"/find_by_name",
	response_model=QAResponse,
	summary="Найти инструмент по названию",
	description=(
		"Ищет первую строку, где подстрока из `question` встречается в названии"
		" инструмента, и возвращает краткий ответ и контекст."
	),
	responses={
		200: {"description": "Инструмент найден или пустой ответ"},
		503: {"description": "Ошибка доступа к Drive или чтения Excel"},
	},
)
def find_by_name(body: QARequest, drive: GoogleDriveService = Depends(get_drive)):
	content = drive.download_file(body.file_id)
	rows = excel.read_rows(content, max_rows=body.max_rows)
	q = body.question.strip().lower()
	matched: List[TableRow] = [r for r in rows if q in r.name.lower()]
	if not matched:
		logger.info("POST /qa/find_by_name file=%s query='%s' -> 0 matches", body.file_id, body.question)
		return QAResponse(answer="Не найдено", context_rows=[])
	row = matched[0]
	logger.info("POST /qa/find_by_name file=%s query='%s' -> 1 match: %s", body.file_id, body.question, row.name)
	return QAResponse(answer=f"Инструмент: {row.name}. Ссылка: {row.url}", context_rows=[row])
