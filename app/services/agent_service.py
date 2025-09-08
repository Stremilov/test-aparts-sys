import os
import re
import asyncio
from typing import List, Optional, Tuple
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup
from rapidfuzz import fuzz, process

from .llm_service import LLMService
from ..services.excel_service import ExcelService
from ..services.google_drive_service import GoogleDriveService
from ..models import TableRow

class AgentService:
	def __init__(self):
		self.drive = GoogleDriveService()
		self.excel = ExcelService()
		self.llm = LLMService(provider=self._resolve_provider())

	def _resolve_provider(self) -> str:
		provider = "openai"
		if not (os.environ.get("OPENAI_API_KEY")):
			provider = "local"
		return provider

	async def answer(self, file_id: str, question: str, sheet_name: Optional[str] = None, max_rows: int = 200) -> Tuple[str, List[TableRow]]:
		content = self.drive.download_file(file_id)
		rows = self.excel.read_rows(content, sheet_name=sheet_name, max_rows=max_rows)
		best = self._find_best_row(rows, question)
		context_rows: List[TableRow] = []
		page_text = ""
		if best:
			context_rows = [best]
			page_text = await self._fetch_page_text(best.url)
		prompt = self._build_prompt(question, context_rows, page_text)
		answer = await self.llm.chat(system=self._system_prompt(), messages=[{"role": "user", "content": prompt}])
		return answer, context_rows

	def _find_best_row(self, rows: List[TableRow], query: str) -> Optional[TableRow]:
		candidates = [(r.name, r) for r in rows if r.name]
		if not candidates:
			return None
		match = process.extractOne(query, [name for name, _ in candidates], scorer=fuzz.WRatio)
		if not match:
			return None
		best_name, score, idx = match
		if score < 60:
			return None
		return candidates[idx][1]

	async def _fetch_page_text(self, url: str) -> str:
		if not url or not urlparse(url).scheme:
			return ""
		try:
			async with httpx.AsyncClient(timeout=20) as client:
				resp = await client.get(url, follow_redirects=True)
				resp.raise_for_status()
				html = resp.text
				soup = BeautifulSoup(html, "lxml")
				for tag in soup(["script", "style", "noscript"]):
					tag.decompose()
				text = " ".join(soup.get_text(separator=" ").split())
				return text[:4000]
		except Exception:
			return ""

	def _system_prompt(self) -> str:
		return (
			"Ты помощник по продукту realtycalendar.ru. Отвечай кратко и по делу. "
			"Если информации недостаточно, скажи об этом и предложи, какой раздел открыть."
		)

	def _build_prompt(self, question: str, rows: List[TableRow], page_text: str) -> str:
		context = "\n".join([f"Инструмент: {r.name}\nСсылка: {r.url}" for r in rows]) if rows else ""
		web = f"\n\nКонтент страницы:\n{page_text}" if page_text else ""
		return f"Вопрос: {question}\n\nКонтекст из таблицы:\n{context}{web}"
