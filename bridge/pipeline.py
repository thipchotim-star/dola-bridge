"""ลำดับงานกลาง (Pipeline) เชื่อม Dola <-> ChatGPT <-> Cubbit DS3"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bridge.chatgpt import ChatGPTClient
from bridge.config import Settings
from bridge.cubbit import CubbitStore
from bridge.demo import DemoChat, MemoryStore
from bridge.dola import DirectDola, build_deliverer


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Bridge:
    def __init__(
        self,
        settings: Settings,
        chat: Any | None = None,
        store: Any | None = None,
        deliverer: Any | None = None,
        history_limit: int | None = None,
    ) -> None:
        self.settings = settings
        self.history_limit = (
            history_limit if history_limit is not None else settings.history_limit
        )

        if settings.demo_mode:
            self.chat = chat or DemoChat()
            self.store = store or MemoryStore()
            self.deliverer = deliverer or DirectDola()
        else:
            self.chat = chat or ChatGPTClient(settings)
            self.store = store or CubbitStore(settings)
            self.deliverer = deliverer or build_deliverer(settings)

    def ask(self, user_message: str, session_id: str | None = None) -> dict[str, Any]:
        text = (user_message or "").strip()
        if not text:
            raise ValueError("ข้อความต้องไม่ว่าง")

        sid = (session_id or self.settings.dola_session_tag or "default").strip()

        history = self.store.load_history(sid, limit=self.history_limit)
        messages = [
            {"role": m["role"], "content": m["content"]}
            for m in history
            if m.get("role") in ("user", "assistant", "system")
        ]
        messages.append({"role": "user", "content": text})

        reply = self.chat.reply(messages)
        cubbit_key = self.store.append_turn(sid, text, reply)

        delivered_at = _now_iso()
        payload = {
            "session_id": sid,
            "user_message": text,
            "reply": reply,
            "model": "demo" if self.settings.demo_mode else self.settings.openai_model,
            "cubbit_key": cubbit_key,
            "delivered_at": delivered_at,
        }
        delivery = self.deliverer.deliver(payload)

        return {
            "session_id": sid,
            "reply": reply,
            "cubbit_key": cubbit_key,
            "delivery": delivery,
            "model": payload["model"],
            "delivered_at": delivered_at,
        }
