import os
import logging
from fastapi import APIRouter, Query, HTTPException, Depends
from typing import Optional
from ..services.google_drive_service import GoogleDriveService
from ..services.excel_service import ExcelService
from ..dependencies import get_drive, get_excel
from ..models import FileInfo, RowsResponse

router = APIRouter()
excel = ExcelService()
logger = logging.getLogger("router.excel")

@router.get(
	"/files",
	response_model=list[FileInfo],
	summary="Список Excel-файлов",
	description=(
		"Возвращает список Excel-файлов в Google Drive. Если указан `GOOGLE_DRIVE_FOLDER_ID`,"
		" поиск ограничен этой папкой. Требуется доступ сервис-аккаунта к файлам."
	),
	responses={
		200: {"description": "Список файлов найден"},
		503: {"description": "Сервис Drive недоступен или ошибка авторизации"},
	},
)
def list_files(drive: GoogleDriveService = Depends(get_drive)):
	folder_id = os.environ.get("GOOGLE_DRIVE_FOLDER_ID")
	try:
		files = drive.list_excel_files(folder_id)
		logger.info("GET /excel/files -> %d files", len(files))
		return [FileInfo(**f) for f in files]
	except Exception as e:
		logger.exception("/excel/files error")
		raise HTTPException(status_code=503, detail=f"Drive недоступен: {e}")

@router.get(
	"/preview/{file_id}",
	response_model=RowsResponse,
	summary="Предпросмотр строк Excel",
	description=(
		"Скачивает файл по `file_id` и возвращает первые `limit` строк активного листа"
		" (или указанного `sheet_name`). Каждая строка: название инструмента и ссылка."
	),
	responses={
		200: {"description": "Предпросмотр успешно возвращён"},
		503: {"description": "Ошибка скачивания файла или чтения Excel"},
	},
)
def preview(file_id: str, limit: int = Query(10, ge=1, le=200), sheet_name: Optional[str] = None, drive: GoogleDriveService = Depends(get_drive)):
	try:
		content = drive.download_file(file_id)
		rows = excel.read_rows(content, sheet_name=sheet_name, max_rows=limit)
		logger.info("GET /excel/preview file=%s rows=%d", file_id, len(rows))
		return RowsResponse(rows=rows, count=len(rows))
	except Exception as e:
		logger.exception("/excel/preview error")
		raise HTTPException(status_code=503, detail=f"Drive/Excel ошибка: {e}")

@router.get(
	"/rows/{file_id}",
	response_model=RowsResponse,
	summary="Все строки Excel",
	description=(
		"Скачивает файл по `file_id` и возвращает все строки активного листа"
		" (или указанного `sheet_name`). Каждая строка: название инструмента и ссылка."
	),
	responses={
		200: {"description": "Строки успешно возвращены"},
		503: {"description": "Ошибка скачивания файла или чтения Excel"},
	},
)
def all_rows(file_id: str, sheet_name: Optional[str] = None, drive: GoogleDriveService = Depends(get_drive)):
	try:
		content = drive.download_file(file_id)
		rows = excel.read_rows(content, sheet_name=sheet_name)
		logger.info("GET /excel/rows file=%s rows=%d", file_id, len(rows))
		return RowsResponse(rows=rows, count=len(rows))
	except Exception as e:
		logger.exception("/excel/rows error")
		raise HTTPException(status_code=503, detail=f"Drive/Excel ошибка: {e}")
