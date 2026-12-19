"""ตัวส่งผลลัพธ์กลับ Dola รองรับ 3 รูปแบบ: Webhook, Direct callback, และ Noop"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests

from bridge.config import Settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class DirectDola:
    """ช่องทาง B: คืนค่าผลลัพธ์กลับให้โค้ด Dola โดยตรง (ไม่ยิง HTTP)"""

    def deliver(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "mode": "direct",
            "ok": True,
            "delivered_at": payload.get("delivered_at") or _now_iso(),
        }


class NoopDola:
    """ปิดการส่งกลับภายนอก"""

    def deliver(self, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "mode": "noop",
            "ok": True,
            "delivered_at": payload.get("delivered_at") or _now_iso(),
        }


class WebhookDola:
    """ช่องทาง A: ส่ง JSON payload กลับไปที่ DOLA_WEBHOOK_URL ด้วย HTTP POST"""

    def __init__(
        self,
        url: str,
        token: str = "",
        timeout: int = 30,
    ) -> None:
        self.url = url.strip()
        self.token = token.strip()
        self.timeout = timeout

    def deliver(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        resp = requests.post(
            self.url,
            headers=headers,
            json=payload,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return {
            "mode": "webhook",
            "ok": True,
            "status_code": resp.status_code,
            "delivered_at": payload.get("delivered_at") or _now_iso(),
        }


def build_deliverer(settings: Settings):
    if settings.dola_webhook_url:
        return WebhookDola(
            url=settings.dola_webhook_url,
            token=settings.dola_webhook_token,
            timeout=settings.request_timeout,
        )
    return DirectDola()
