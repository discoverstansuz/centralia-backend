from decimal import Decimal

from sqlalchemy import String, Boolean, Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import UUIDPKMixin, TimestampMixin


class PromoCode(UUIDPKMixin, TimestampMixin, Base):
    """
    Hamkor (masalan, mehmonxona) promo-kodlari. Mijoz bron formasida kodni kiritsa,
    shu foizda chegirma beriladi va kod bron bilan birga saqlanadi - qaysi bron qaysi
    hamkordan kelganini admin panelda ko'rish/filtrlash uchun.
    """
    __tablename__ = "promo_codes"

    # Har doim KATTA harflarda saqlanadi (OLDRADIO15)
    code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    discount_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=0)
    # Hamkor nomi yoki uning ?ref= qiymati (masalan, "oldradio") - faqat admin uchun ma'lumot
    partner: Mapped[str | None] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
