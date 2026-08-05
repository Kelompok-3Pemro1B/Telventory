from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Supabase
    supabase_url: str
    supabase_service_role_key: str
    database_url: str | None = None

    # Bootstrap superuser pertama (lihat catatan migrasi di atas)
    superadmin_email: str | None = None

    # Email transaksional (Resend) — dipakai untuk:
    #   - kirim password default ke user saat admin menyetujui pengajuan akun
    #   - kirim notifikasi ke semua Admin/Superuser saat ada pengajuan baru
    # Daftar gratis di https://resend.com, ambil API key-nya.
    # Kalau resend_api_key kosong, email tidak dikirim (endpoint tetap
    # jalan normal, cuma dicatat lewat print/log) — supaya development
    # lokal tanpa API key tidak error.
    resend_api_key: str | None = None
    email_from: str = "Telventory Systems <onboarding@resend.dev>"
    default_user_password: str = "telventory123"
    # Dipakai di isi email supaya user tahu ke mana harus login.
    frontend_url: str = "http://localhost:5173"

    # Groq (LLM untuk Tel AI) + fastembed (model embedding lokal untuk RAG)
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"  # 384 dimensi

    # General
    cors_origins: str = "http://localhost:5173"
    environment: str = "development"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
