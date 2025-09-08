from pydantic import BaseModel
from typing import Optional, List

class FileInfo(BaseModel):
	id: str
	name: str
	mimeType: Optional[str] = None

class TableRow(BaseModel):
	name: str
	url: str

class RowsResponse(BaseModel):
	rows: List[TableRow]
	count: int

class QAByCellRequest(BaseModel):
	file_id: str
	sheet_name: Optional[str] = None
	cell: str

class QARequest(BaseModel):
	file_id: str
	question: str
	max_rows: int = 100

class QAResponse(BaseModel):
	answer: str
	context_rows: List[TableRow]
