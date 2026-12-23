from decimal import Decimal
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Centralia Travel API"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    DATABASE_URL: str
    DIRECT_URL: str = ""  # Alembic migratsiyalar uchun (bo'sh bo'lsa DATABASE_URL ishlatiladi)

    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    PAYME_MERCHANT_ID: str = ""
    PAYME_SECRET_KEY: str = ""
    PAYME_TEST_KEY: str = ""
    PAYME_ACCOUNT_FIELD: str = "booking_id"

    CLICK_SERVICE_ID: str = ""
    CLICK_MERCHANT_ID: str = ""
    CLICK_SECRET_KEY: str = ""
    CLICK_MERCHANT_USER_ID: str = ""

    STRIPE_SECRET_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    FRONTEND_SUCCESS_URL: str = "http://localhost:3000/booking/success"
    FRONTEND_CANCEL_URL: str = "http://localhost:3000/booking/cancel"

    # Bolalar narxi kattalar narxining shu qismi (saytdagi forma ham 0.5 ko'rsatadi)
    CHILD_PRICE_RATIO: Decimal = Decimal("0.5")

    # Yangi buyurtma xabarnomalari. Bo'sh qoldirilgan kanal ishlatilmaydi.
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    # Xat jo'natuvchisi, masalan booking@discover-stans.uz. Bo'sh bo'lsa SMTP_USER ishlatiladi.
    SMTP_FROM_EMAIL: str = ""
    SMTP_FROM_NAME: str = "Discover Stans"
    BOOKING_NOTIFY_EMAIL: str = ""  # bo'sh bo'lsa CONTACT_EMAIL manziliga yuboriladi
    CONTACT_EMAIL: str = "discoverstans.uz@gmail.com"  # mijoz javob yozganda shu manzilga boradi
    CONTACT_WHATSAPP: str = "+998 99 343 40 94"

    MEDIA_ROOT: str = "media"
    MEDIA_URL: str = "/media/"

    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_STORAGE_BUCKET: str = "media"

    # Bosh sahifa statistikasi: sayt ishga tushishidan OLDINGI haqiqiy tarix.
    # Saytdagi yakunlangan buyurtmalar shu bazaviy raqamlar USTIGA qo'shiladi.
    SITE_STATS_BASE_COMPLETED_TRIPS: int = 2000
    SITE_STATS_BASE_HAPPY_TRAVELERS: int = 5000
    # 0 bo'lsa - sharhlardan jonli hisoblanadi; aks holda shu foiz ko'rsatiladi.
    SITE_STATS_SATISFACTION_PERCENT: int = 98

    SUPPORTED_LANGUAGES: List[str] = ["uz", "ru", "en"]
    DEFAULT_LANGUAGE: str = "uz"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True)


settings = Settings()
