"""อ่านค่าตั้งต้นของระบบจากไฟล์ .env และ environment variables"""
from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback if python-dotenv is absent
    def load_dotenv(*_args, **_kwargs) -> bool:
        return False


def _as_bool(value: str | None) -> bool:
    return (value or "").strip().lower() in ("1", "true", "yes", "on")


@dataclass
class Settings:
    # OpenAI (ChatGPT)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"

    # Cubbit DS3 (S3-compatible)
    cubbit_endpoint_url: str = "https://s3.cubbit.eu"
    cubbit_access_key_id: str = ""
    cubbit_secret_access_key: str = ""
    cubbit_region: str = "eu-west-1"
    cubbit_bucket: str = "dola-gpt-logs"

    # Dola
    dola_webhook_url: str = ""
    dola_webhook_token: str = ""
    dola_session_tag: str = "default"

    # Mode / pipeline
    demo_mode: bool = False
    history_limit: int = 20
    request_timeout: int = 60

    @classmethod
    def from_env(cls, demo: bool = False) -> "Settings":
        load_dotenv()
        env_demo = _as_bool(os.getenv("DEMO_MODE"))
        is_demo = bool(demo or env_demo)

        settings = cls(
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini",
            openai_base_url=(
                os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").strip().rstrip("/")
                or "https://api.openai.com/v1"
            ),
            cubbit_endpoint_url=(
                os.getenv("CUBBIT_ENDPOINT_URL", "https://s3.cubbit.eu").strip().rstrip("/")
                or "https://s3.cubbit.eu"
            ),
            cubbit_access_key_id=os.getenv("CUBBIT_ACCESS_KEY_ID", "").strip(),
            cubbit_secret_access_key=os.getenv("CUBBIT_SECRET_ACCESS_KEY", "").strip(),
            cubbit_region=os.getenv("CUBBIT_REGION", "eu-west-1").strip() or "eu-west-1",
            cubbit_bucket=os.getenv("CUBBIT_BUCKET", "dola-gpt-logs").strip() or "dola-gpt-logs",
            dola_webhook_url=os.getenv("DOLA_WEBHOOK_URL", "").strip(),
            dola_webhook_token=os.getenv("DOLA_WEBHOOK_TOKEN", "").strip(),
            dola_session_tag=os.getenv("DOLA_SESSION_TAG", "default").strip() or "default",
            demo_mode=is_demo,
            history_limit=int(os.getenv("HISTORY_LIMIT", "20") or "20"),
            request_timeout=int(os.getenv("REQUEST_TIMEOUT", "60") or "60"),
        )
        if not is_demo:
            settings.validate()
        return settings

    def validate(self) -> None:
        missing = []
        if not self.openai_api_key:
            missing.append("OPENAI_API_KEY")
        if not self.cubbit_access_key_id:
            missing.append("CUBBIT_ACCESS_KEY_ID")
        if not self.cubbit_secret_access_key:
            missing.append("CUBBIT_SECRET_ACCESS_KEY")
        if not self.cubbit_bucket:
            missing.append("CUBBIT_BUCKET")
        if missing:
            raise ValueError(
                "กรุณากรอกค่าต่อไปนี้ในไฟล์ .env ก่อนรันโหมดจริง "
                f"(หรือใช้ --demo เพื่อทดสอบ): {', '.join(missing)}"
            )
