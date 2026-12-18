"""Cấu hình đọc từ biến môi trường (hoặc tệp .env)."""
import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # python-dotenv không bắt buộc khi chạy test
    pass


@dataclass(frozen=True)
class Settings:
    mode: str = os.getenv("GUARD_MODE", "monitor")
    th_monitor: float = float(os.getenv("TH_MONITOR", "0.30"))
    th_block: float = float(os.getenv("TH_BLOCK", "0.50"))
    db_backend: str = os.getenv("DB_BACKEND", "postgres")
    pg_host: str = os.getenv("PG_HOST", "127.0.0.1")
    pg_port: int = int(os.getenv("PG_PORT", "5433"))
    pg_db: str = os.getenv("PG_DB", "demo")
    pg_user: str = os.getenv("PG_USER", "lab")
    pg_password: str = os.getenv("PG_PASSWORD", "lab_only_password")
    max_body: int = 64 * 1024

    def __post_init__(self):
        if self.mode not in ("off", "monitor", "block"):
            raise ValueError(f"GUARD_MODE không hợp lệ: {self.mode}")
        if not (0 <= self.th_monitor <= self.th_block <= 1):
            raise ValueError("Cần 0 <= TH_MONITOR <= TH_BLOCK <= 1")


def get_settings() -> Settings:
    return Settings()
