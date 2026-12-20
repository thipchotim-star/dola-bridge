"""Cubbit DS3 (S3-compatible) client สำหรับเก็บประวัติการสนทนาเป็น JSONL"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from bridge.config import Settings

try:
    from botocore.exceptions import ClientError
except ImportError:  # pragma: no cover - allows demo/tests without botocore
    class ClientError(Exception):
        def __init__(self, response: dict | None = None, operation_name: str = "") -> None:
            super().__init__(operation_name)
            self.response = response or {}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def session_key(session_id: str) -> str:
    clean = session_id.strip().replace("/", "_") or "default"
    return f"conversations/{clean}/messages.jsonl"


class CubbitStore:
    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        self.bucket = settings.cubbit_bucket
        if client is not None:
            self.s3 = client
        else:
            import boto3

            self.s3 = boto3.client(
                "s3",
                endpoint_url=settings.cubbit_endpoint_url,
                aws_access_key_id=settings.cubbit_access_key_id,
                aws_secret_access_key=settings.cubbit_secret_access_key,
                region_name=settings.cubbit_region,
            )

    def ensure_bucket(self) -> None:
        try:
            self.s3.head_bucket(Bucket=self.bucket)
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            if code in ("404", "NoSuchBucket", "NotFound"):
                self.s3.create_bucket(Bucket=self.bucket)
            else:
                raise

    def load_history(self, session_id: str, limit: int = 20) -> list[dict[str, str]]:
        key = session_key(session_id)
        try:
            obj = self.s3.get_object(Bucket=self.bucket, Key=key)
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            if code in ("NoSuchKey", "404", "NotFound", "403", "AccessDenied"):
                return []
            raise

        raw = obj["Body"].read().decode("utf-8")
        records: list[dict[str, str]] = []
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "role" in item and "content" in item:
                records.append(item)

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
        existing = self.load_history(session_id, limit=0)
        ts = _now_iso()
        existing.append({"ts": ts, "role": "user", "content": user_message})
        existing.append({"ts": ts, "role": "assistant", "content": assistant_reply})

        body = "\n".join(json.dumps(rec, ensure_ascii=False) for rec in existing) + "\n"
        try:
            self.s3.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=body.encode("utf-8"),
                ContentType="application/x-ndjson; charset=utf-8",
            )
            return key
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", "Error"))
            return f"cubbit_skipped:{code}"
