import os
import asyncio
from typing import List
import numpy as np
import httpx

class EmbeddingService:
	def __init__(self):
		self.openai_api_key = os.environ.get("OPENAI_API_KEY")
		self.openai_base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
		self.embedding_model = os.environ.get("EMBEDDING_MODEL", "text-embedding-3-small")
		self.local_model_name = os.environ.get("LOCAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
		self._local_model = None

	def _use_openai(self) -> bool:
		return bool(self.openai_api_key)

	async def embed_texts(self, texts: List[str]) -> np.ndarray:
		if not texts:
			return np.zeros((0, 0), dtype=np.float32)
		if self._use_openai():
			return await self._embed_openai(texts)
		return await self._embed_local(texts)

	async def _embed_openai(self, texts: List[str]) -> np.ndarray:
		url = f"{self.openai_base_url}/embeddings"
		headers = {
			"Authorization": f"Bearer {self.openai_api_key}",
			"Content-Type": "application/json",
		}
		payload = {"model": self.embedding_model, "input": texts}
		async with httpx.AsyncClient(timeout=60) as client:
			resp = await client.post(url, headers=headers, json=payload)
			resp.raise_for_status()
			data = resp.json()
			vectors = [item["embedding"] for item in data["data"]]
			return np.array(vectors, dtype=np.float32)

	async def _embed_local(self, texts: List[str]) -> np.ndarray:
		def _load_and_encode(items: List[str]):
			from sentence_transformers import SentenceTransformer
			if self._local_model is None:
				self._local_model = SentenceTransformer(self.local_model_name)
			vecs = self._local_model.encode(items, normalize_embeddings=True)
			return np.array(vecs, dtype=np.float32)
		return await asyncio.to_thread(_load_and_encode, texts)
