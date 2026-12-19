"""ของจำลอง (Mock) สำหรับโหมดสาธิต --demo และการทดสอบแบบไม่ต่อเน็ต"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from bridge.cubbit import session_key


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class DemoChat:
    """จำลองคำตอบจาก ChatGPT โดยไม่ต้องใช้ OpenAI API key"""

    def reply(self, messages: Sequence[dict[str, str]]) -> str:
        last_user = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                last_user = msg.get("content", "")
                break
        turn_count = sum(1 for msg in messages if msg.get("role") == "user")
        return (
            f"[DEMO] ได้รับข้อความที่ {turn_count}: \"{last_user}\" "
            "(ระบบเชื่อมต่อ Dola ↔ ChatGPT ↔ Cubbit ทำงานปกติในโหมดสาธิต)"
        )


class MemoryStore:
    """จำลอง Cubbit DS3 ไว้ในหน่วยความจำ RAM"""

    def __init__(self) -> None:
        self._data: dict[str, list[dict[str, str]]] = {}

    def ensure_bucket(self) -> None:
        return None

    def load_history(self, session_id: str, limit: int = 20) -> list[dict[str, str]]:
        key = session_key(session_id)
        records = list(self._data.get(key, []))
        if limit > 0:
            return records[-limit:]
        return records

    def append_turn(
        self,
        session_id: str,
        user_message: str,
        assistant_reply: str,
    ) -> str:
        key = session_key(session_id)
        ts = _now_iso()
        records = self._data.setdefault(key, [])
        records.append({"ts": ts, "role": "user", "content": user_message})
        records.append({"ts": ts, "role": "assistant", "content": assistant_reply})
        return key
