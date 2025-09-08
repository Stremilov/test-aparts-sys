import os
from typing import List, Optional
import httpx
import logging

class LLMService:
	def __init__(self, provider: str = "openai"):
		self.provider = provider
		self.openai_api_key = os.environ.get("OPENAI_API_KEY")
		self.openai_base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
		self.local_base_url = os.environ.get("LOCAL_LLM_BASE_URL", "http://localhost:11434/v1")
		self.model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
		self._logger = logging.getLogger(self.__class__.__name__)

	async def chat(self, system: str, messages: List[dict], temperature: float = 0.2, max_tokens: int = 512) -> str:
		if self.provider == "openai":
			return await self._chat_openai(system, messages, temperature, max_tokens)
		return await self._chat_local(system, messages, temperature, max_tokens)

	async def _chat_openai(self, system: str, messages: List[dict], temperature: float, max_tokens: int) -> str:
		url = f"{self.openai_base_url}/chat/completions"
		headers = {
			"Authorization": f"Bearer {self.openai_api_key}",
			"Content-Type": "application/json",
		}
		payload = {
			"model": self.model,
			"temperature": temperature,
			"max_tokens": max_tokens,
			"messages": [{"role": "system", "content": system}] + messages,
		}
		self._logger.info("LLM(openai) model=%s tokens<=%d", self.model, max_tokens)
		async with httpx.AsyncClient(timeout=60) as client:
			resp = await client.post(url, headers=headers, json=payload)
			resp.raise_for_status()
			data = resp.json()
			return data["choices"][0]["message"]["content"].strip()

	async def _chat_local(self, system: str, messages: List[dict], temperature: float, max_tokens: int) -> str:
		url = f"{self.local_base_url}/chat/completions"
		headers = {"Content-Type": "application/json"}
		payload = {
			"model": self.model,
			"temperature": temperature,
			"max_tokens": max_tokens,
			"messages": [{"role": "system", "content": system}] + messages,
		}
		self._logger.info("LLM(local) model=%s tokens<=%d", self.model, max_tokens)
		async with httpx.AsyncClient(timeout=60) as client:
			resp = await client.post(url, headers=headers, json=payload)
			resp.raise_for_status()
			data = resp.json()
			return data["choices"][0]["message"]["content"].strip()
