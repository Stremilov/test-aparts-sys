from typing import List, Optional, Tuple
import logging
from io import BytesIO
from openpyxl import load_workbook
from ..models import TableRow

class ExcelService:
	def read_rows(self, content: bytes, sheet_name: Optional[str] = None, max_rows: Optional[int] = None) -> List[TableRow]:
		logger = logging.getLogger(self.__class__.__name__)
		wb = load_workbook(filename=BytesIO(content), read_only=True, data_only=True)
		ws = wb[sheet_name] if sheet_name else wb.active
		rows: List[TableRow] = []
		for row in ws.iter_rows(min_row=1, values_only=True):
			if not row:
				continue
			name = str(row[0]).strip() if row[0] is not None else ""
			url = str(row[1]).strip() if len(row) > 1 and row[1] is not None else ""
			if name or url:
				rows.append(TableRow(name=name, url=url))
			if max_rows and len(rows) >= max_rows:
				break
		logger.info("Excel rows read: %d", len(rows))
		return rows

	def read_cell(self, content: bytes, cell: str, sheet_name: Optional[str] = None) -> Tuple[str, str]:
		logger = logging.getLogger(self.__class__.__name__)
		wb = load_workbook(filename=BytesIO(content), read_only=True, data_only=True)
		ws = wb[sheet_name] if sheet_name else wb.active
		value = ws[cell].value
		if value is None:
			logger.info("Cell %s empty", cell)
			return "", ""
		value_str = str(value).strip()
		row_idx = ws[cell].row
		name = str(ws.cell(row=row_idx, column=1).value or "").strip()
		url = str(ws.cell(row=row_idx, column=2).value or "").strip()
		if not name:
			name = value_str
		logger.info("Cell %s read instrument='%s'", cell, name)
		return name, url
