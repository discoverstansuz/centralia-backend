import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from pydantic import BaseModel, EmailStr, ConfigDict, Field, computed_field, field_validator

from app.models.booking import BookingStatus


class BookingCreate(BaseModel):
    tour_id: uuid.UUID
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(min_length=5, max_length=20)
    tour_date: date
    num_adults: int = Field(default=1, ge=1, le=100)
    num_children: int = Field(default=0, ge=0, le=100)
    notes: str | None = Field(default=None, max_length=2000)
    pricing_option_id: str | None = None
    lang: str = Field(default="en", max_length=5)  # mijozga yuboriladigan email tili
    # ?ref=... qiymati (frontend cookie'dan oladi). Faqat harf, raqam, "-" va "_".
    ref_code: str | None = Field(default=None, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    promo_code: str | None = Field(default=None, max_length=40)

    @field_validator("ref_code", mode="before")
    @classmethod
    def _normalize_ref(cls, v):
        if isinstance(v, str):
            v = v.strip().lower()
        return v or None

    @field_validator("promo_code", mode="before")
    @classmethod
    def _normalize_promo(cls, v):
        if isinstance(v, str):
            v = v.strip().upper()
        return v or None

    @field_validator("tour_date")
    @classmethod
    def tour_date_not_in_past(cls, value: date) -> date:
        # Mijozning mahalliy sanasi UTC'dan bir kun orqada bo'lishi mumkin.
        if value < datetime.now(timezone.utc).date() - timedelta(days=1):
            raise ValueError("Sana o'tib ketgan")
        return value


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    booking_number: str
    tour_id: uuid.UUID
    full_name: str
    email: EmailStr
    phone: str
    tour_date: date
    num_adults: int
    num_children: int
    total_price: Decimal
    currency: str
    status: BookingStatus
    notes: str | None = None
    ref_code: str | None = None
    promo_code: str | None = None
    discount_percent: Decimal | None = None
    discount_amount: Decimal | None = None
    created_at: datetime

    @computed_field
    @property
    def can_review(self) -> bool:
        """Frontendga: bu buyurtma uchun 'Izoh qoldirish' tugmasini ko'rsatish kerakmi."""
        return self.status == BookingStatus.completed


class BookingStatusUpdate(BaseModel):
    status: BookingStatus
