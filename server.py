"""FastAPI Webhook Server สำหรับรับคำสั่งจากโทรศัพท์ (iOS Shortcuts / Android / LINE / Telegram / Dola)

วิธีรันทดสอบในเครื่อง:
    uvicorn server:app --host 0.0.0.0 --port 8000

วิธีรันโหมดสาธิต (ไม่ต้องใช้ API key):
    DEMO_MODE=1 uvicorn server:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import os
import uuid
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from bridge.config import Settings
from bridge.pipeline import Bridge

app = FastAPI(
    title="Dola ↔ ChatGPT ↔ Cubbit Bridge API",
    version="1.0.0",
    description="รับคำสั่งจากโทรศัพท์/Webhook → ให้ ChatGPT ตอบ → บันทึกลง Cubbit → ส่งกลับ Dola",
)

_bridge_instance: Bridge | None = None


def get_bridge() -> Bridge:
    global _bridge_instance
    if _bridge_instance is None:
        settings = Settings.from_env()
        _bridge_instance = Bridge(settings)
    return _bridge_instance


def verify_api_token(authorization: str | None = Header(default=None)) -> None:
    """ป้องกันคนอื่นยิงเข้ามาใช้เครดิต OpenAI ถ้าตั้งค่า BRIDGE_API_TOKEN ไว้ใน .env"""
    expected = os.getenv("BRIDGE_API_TOKEN", "").strip()
    if not expected:
        return
    if not authorization or authorization.strip() != f"Bearer {expected}":
        raise HTTPException(status_code=401, detail="Unauthorized: invalid or missing Bearer token")


class AskRequest(BaseModel):
    message: str | None = Field(default=None, description="ข้อความคำสั่งจากผู้ใช้")
    text: str | None = Field(default=None, description="ชื่อฟิลด์สำรองสำหรับ webhook")
    prompt: str | None = Field(default=None, description="ชื่อฟิลด์สำรองสำหรับ webhook")
    user_message: str | None = Field(default=None, description="ชื่อฟิลด์สำรองจาก Dola")
    session_id: str | None = Field(default=None, description="รหัสห้องแชตสำหรับจำบริบทต่อเนื่อง")

    def resolved_message(self) -> str:
        for candidate in (self.message, self.text, self.prompt, self.user_message):
            if candidate and candidate.strip():
                return candidate.strip()
        return ""


@app.get("/")
@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "service": "dola-chatgpt-cubbit-bridge",
        "demo_mode": os.getenv("DEMO_MODE", "").strip().lower() in ("1", "true", "yes", "on"),
    }


@app.post("/ask", dependencies=[Depends(verify_api_token)])
@app.post("/webhook/dola", dependencies=[Depends(verify_api_token)])
def ask(req: AskRequest) -> dict[str, Any]:
    text = req.resolved_message()
    if not text:
        raise HTTPException(status_code=400, detail="กรุณาส่งฟิลด์ message (ข้อความต้องไม่ว่าง)")

    bridge = get_bridge()
    sid = (req.session_id or f"{bridge.settings.dola_session_tag}-{uuid.uuid4().hex[:8]}").strip()

    try:
        return bridge.ask(text, session_id=sid)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"ประมวลผลไม่สำเร็จ: {exc}") from exc
