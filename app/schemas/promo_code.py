import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

CODE_PATTERN = r"^[A-Z0-9_-]{3,40}$"


def _upper(v):
    return v.strip().upper() if isinstance(v, str) else v


class PromoCodeCreate(BaseModel):
    code: str = Field(pattern=CODE_PATTERN)
    discount_percent: Decimal = Field(default=Decimal("0"), ge=0, lt=100, decimal_places=2)
    partner: str | None = Field(default=None, max_length=100)
    is_active: bool = True

    @field_validator("code", mode="before")
    @classmethod
    def _normalize_code(cls, v):
        return _upper(v)


class PromoCodeUpdate(BaseModel):
    discount_percent: Decimal | None = Field(default=None, ge=0, lt=100, decimal_places=2)
    partner: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class PromoCodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    discount_percent: Decimal
    partner: str | None = None
    is_active: bool
    created_at: datetime


class PromoCodePublic(BaseModel):
    """Bron formasi uchun: kod to'g'rimi va qancha chegirma beradi (hamkor nomi ko'rsatilmaydi)."""
    model_config = ConfigDict(from_attributes=True)

    code: str
    discount_percent: Decimal
