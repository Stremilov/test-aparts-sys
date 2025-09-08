import os
import json
import math
import asyncio
from typing import List, Dict, Tuple, Optional
from urllib.parse import urlparse

import numpy as np
import httpx
from bs4 import BeautifulSoup
import logging

from ..services.google_drive_service import GoogleDriveService
from ..services.excel_service import ExcelService
from .embedding_service import EmbeddingService
from .llm_service import LLMService
from ..models import TableRow

RAG_DIR = os.path.join(os.getcwd(), ".rag")

class RAGService:
	def __init__(self):
		self._logger = logging.getLogger(self.__class__.__name__)
		self.drive = GoogleDriveService()
		self.excel = ExcelService()
		self.embed = EmbeddingService()
		self.llm = LLMService()
		os.makedirs(RAG_DIR, exist_ok=True)

	async def build_index(self, file_id: str, sheet_name: Optional[str] = None, max_rows: int = 200, fetch_pages: bool = True, chunk_size: int = 800, chunk_overlap: int = 100) -> Dict:
		self._logger.info("RAG build_index file=%s max_rows=%d fetch_pages=%s", file_id, max_rows, fetch_pages)
		content = self.drive.download_file(file_id)
		rows = self.excel.read_rows(content, sheet_name=sheet_name, max_rows=max_rows)
		chunks, metas = await self._rows_to_chunks(rows, fetch_pages=fetch_pages, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
		vectors = await self.embed.embed_texts(chunks)
		self._save_index(file_id, vectors, metas)
		self._logger.info("RAG index built: rows=%d chunks=%d", len(rows), len(chunks))
		return {"rows": len(rows), "chunks": len(chunks)}

	async def answer(self, file_id: str, question: str, top_k: int = 5) -> Tuple[str, List[Dict]]:
		self._logger.info("RAG answer file=%s top_k=%d", file_id, top_k)
		vectors, metas = self._load_index(file_id)
		if vectors is None:
			raise RuntimeError("Индекс не найден. Постройте индекс через /rag/build_index")
		q_vec = await self.embed.embed_texts([question])
		scores, idxs = self._topk_cosine(q_vec[0], vectors, k=top_k)
		contexts = [metas[i] | {"score": float(scores[j])} for j, i in enumerate(idxs)]
		prompt = self._build_prompt(question, contexts)
		answer = await self.llm.chat(system=self._system_prompt(), messages=[{"role": "user", "content": prompt}], temperature=0.2, max_tokens=512)
		self._logger.info("RAG answer produced with %d contexts", len(contexts))
		return answer, contexts

	async def _rows_to_chunks(self, rows: List[TableRow], fetch_pages: bool, chunk_size: int, chunk_overlap: int) -> Tuple[List[str], List[Dict]]:
		texts: List[str] = []
		metas: List[Dict] = []
		for row in rows:
			base_text = f"Инструмент: {row.name}\nСсылка: {row.url}".strip()
			texts.append(base_text)
			metas.append({"name": row.name, "url": row.url, "snippet": base_text})
			if fetch_pages and row.url and urlparse(row.url).scheme:
				page = await self._fetch_page_text(row.url)
				for chunk in self._chunk_text(page, chunk_size=chunk_size, overlap=chunk_overlap):
					texts.append(chunk)
					metas.append({"name": row.name, "url": row.url, "snippet": chunk[:300]})
		return texts, metas

	def _chunk_text(self, text: str, chunk_size: int, overlap: int) -> List[str]:
		if not text:
			return []
		chunks: List[str] = []
		start = 0
		while start < len(text):
			end = min(len(text), start + chunk_size)
			chunks.append(text[start:end])
			start = end - overlap
			if start < 0:
				start = 0
		return chunks

	async def _fetch_page_text(self, url: str) -> str:
		try:
			async with httpx.AsyncClient(timeout=20) as client:
				resp = await client.get(url, follow_redirects=True)
				resp.raise_for_status()
				html = resp.text
				soup = BeautifulSoup(html, "lxml")
				for tag in soup(["script", "style", "noscript"]):
					tag.decompose()
				text = " ".join(soup.get_text(separator=" ").split())
				return text
		except Exception:
			return ""

	def _save_index(self, file_id: str, vectors: np.ndarray, metas: List[Dict]):
		vec_path = os.path.join(RAG_DIR, f"{file_id}.npz")
		meta_path = os.path.join(RAG_DIR, f"{file_id}.json")
		np.savez_compressed(vec_path, vectors=vectors)
		with open(meta_path, "w", encoding="utf-8") as f:
			json.dump(metas, f, ensure_ascii=False)

	def _load_index(self, file_id: str) -> Tuple[Optional[np.ndarray], Optional[List[Dict]]]:
		vec_path = os.path.join(RAG_DIR, f"{file_id}.npz")
		meta_path = os.path.join(RAG_DIR, f"{file_id}.json")
		if not (os.path.exists(vec_path) and os.path.exists(meta_path)):
			return None, None
		vectors = np.load(vec_path)["vectors"]
		with open(meta_path, "r", encoding="utf-8") as f:
			metas = json.load(f)
		return vectors, metas

	def _topk_cosine(self, query_vec: np.ndarray, matrix: np.ndarray, k: int = 5) -> Tuple[np.ndarray, List[int]]:
		if matrix.size == 0:
			return np.array([]), []
		# normalize
		q = query_vec / (np.linalg.norm(query_vec) + 1e-8)
		m = matrix / (np.linalg.norm(matrix, axis=1, keepdims=True) + 1e-8)
		scores = m @ q
		idxs = np.argsort(-scores)[:k]
		return scores[idxs], idxs.tolist()

	def _system_prompt(self) -> str:
		return (
			"Ты помощник по продукту realtycalendar.ru. Отвечай на основе контекста. "
			"Если контекст недостаточен — скажи об этом."
		)

	def _build_prompt(self, question: str, contexts: List[Dict]) -> str:
		ctx = "\n\n".join([f"[{i+1}] {c['snippet']}\nИсточник: {c['url']}" for i, c in enumerate(contexts)])
		return f"Вопрос: {question}\n\nКонтекст:\n{ctx}\n\nДай точный и краткий ответ, ссылаясь на источники [номерами] при необходимости."
