"""OpenAI Chat Completions client สำหรับให้ ChatGPT ตอบคำถาม"""
from __future__ import annotations

from typing import Sequence

import requests

from bridge.config import Settings


class ChatGPTClient:
    def __init__(self, settings: Settings, system_prompt: str | None = None) -> None:
        self.settings = settings
        self.system_prompt = system_prompt or (
            "คุณเป็นผู้ช่วยอัจฉริยะที่เชื่อมต่อกับ Dola และบันทึกประวัติลง Cubbit DS3 "
            "ตอบคำถามอย่างชัดเจน กระชับ และสุภาพเป็นภาษาเดียวกับผู้ใช้"
        )

    def reply(self, messages: Sequence[dict[str, str]]) -> str:
        payload_messages: list[dict[str, str]] = []
        if self.system_prompt:
            payload_messages.append({"role": "system", "content": self.system_prompt})
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role in ("system", "user", "assistant") and content:
                payload_messages.append({"role": role, "content": content})

        url = f"{self.settings.openai_base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": self.settings.openai_model,
            "messages": payload_messages,
        }

        resp = requests.post(
            url,
            headers=headers,
            json=body,
            timeout=self.settings.request_timeout,
        )
        if resp.status_code == 401:
            raise RuntimeError("OpenAI 401: OPENAI_API_KEY ไม่ถูกต้องหรือหมดสิทธิ์")
        if resp.status_code == 429:
            raise RuntimeError(
                f"OpenAI 429: เกินโควตาหรือเครดิตหมด ({resp.text[:300]})"
            )
        resp.raise_for_status()

        data = resp.json()
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(f"OpenAI ไม่คืนค่า choices: {data}")
        return (choices[0].get("message", {}).get("content") or "").strip()
