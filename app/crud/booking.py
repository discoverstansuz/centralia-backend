import secrets
import string
import uuid
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.i18n import localize
from app.models.booking import Booking, BookingStatus
from app.models.promo_code import PromoCode
from app.models.tour import Tour
from app.schemas.booking import BookingCreate


def _generate_booking_number() -> str:
    # Masalan: CT-7K3F91
    suffix = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
    return f"CT-{suffix}"


def find_pricing_option(tour: Tour, option_id: str) -> dict | None:
    return next((opt for opt in tour.pricing_options or [] if opt.get("id") == option_id), None)


def _notes_with_option(notes: str | None, option: dict | None) -> str | None:
    """Tanlangan narx turini operator admin panelda ko'rishi uchun izohga qo'shadi."""
    if not option:
        return notes
    label = localize(option.get("label"), settings.DEFAULT_LANGUAGE) or option.get("type")
    line = f"Narx turi: {label} ({option['price']} {option.get('currency', 'USD')})"
    return f"{line}\n{notes}" if notes else line


def create_booking(
    db: Session,
    data: BookingCreate,
    tour: Tour,
    user_id: uuid.UUID | None,
    option: dict | None = None,
    promo: PromoCode | None = None,
) -> Booking:
    # Narxni serverda hisoblaymiz (frontenddan kelgan narxga ishonmaymiz)
    unit_price = Decimal(str(option["price"])) if option else Decimal(tour.price)
    total = unit_price * (data.num_adults + data.num_children * settings.CHILD_PRICE_RATIO)
    total = total.quantize(Decimal("0.01"))

    # Promo-kod chegirmasi ham faqat serverda, bazadagi foiz bo'yicha hisoblanadi
    discount_percent = None
    discount_amount = None
    if promo:
        discount_percent = Decimal(promo.discount_percent)
        discount_amount = (total * discount_percent / 100).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total = total - discount_amount

    booking = Booking(
        booking_number=_generate_booking_number(),
        tour_id=tour.id,
        user_id=user_id,
        full_name=data.full_name,
        email=data.email,
        phone=data.phone,
        tour_date=data.tour_date,
        num_adults=data.num_adults,
        num_children=data.num_children,
        total_price=total,
        currency=option.get("currency", tour.currency) if option else tour.currency,
        notes=_notes_with_option(data.notes, option),
        ref_code=data.ref_code,
        promo_code=promo.code if promo else None,
        discount_percent=discount_percent,
        discount_amount=discount_amount,
        status=BookingStatus.pending,
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


def get_by_id(db: Session, booking_id: uuid.UUID) -> Booking | None:
    return db.execute(select(Booking).where(Booking.id == booking_id)).scalar_one_or_none()


def get_by_number(db: Session, booking_number: str) -> Booking | None:
    return db.execute(select(Booking).where(Booking.booking_number == booking_number)).scalar_one_or_none()


def list_for_user(db: Session, user_id: uuid.UUID) -> list[Booking]:
    return list(db.execute(select(Booking).where(Booking.user_id == user_id).order_by(Booking.created_at.desc())).scalars())


def get_reviewable_booking(db: Session, user_id: uuid.UUID, tour_id: uuid.UUID) -> Booking | None:
    """
    Foydalanuvchi shu tur uchun izoh qoldirishi mumkinmi - FAQAT tur allaqachon
    o'tib bo'lgan (tour_date bugungidan oldin) buyurtma uchun ruxsat beriladi.
    `confirmed` holatdagi, sanasi o'tgan buyurtmalarni avtomatik `completed`ga o'tkazamiz.
    """
    candidates = list(
        db.execute(
            select(Booking).where(
                Booking.user_id == user_id,
                Booking.tour_id == tour_id,
                Booking.status.in_([BookingStatus.confirmed, BookingStatus.completed]),
            )
        ).scalars()
    )

    today = date.today()
    reviewable = None
    for booking in candidates:
        if booking.status == BookingStatus.confirmed and booking.tour_date < today:
            booking.status = BookingStatus.completed
            db.commit()
            db.refresh(booking)

        if booking.status == BookingStatus.completed and reviewable is None:
            reviewable = booking

    return reviewable


def list_all(
    db: Session,
    status: BookingStatus | None = None,
    ref_code: str | None = None,
    promo_code: str | None = None,
) -> list[Booking]:
    query = select(Booking).order_by(Booking.created_at.desc())
    if status:
        query = query.where(Booking.status == status)
    if ref_code:
        query = query.where(Booking.ref_code == ref_code.strip().lower())
    if promo_code:
        query = query.where(Booking.promo_code == promo_code.strip().upper())
    return list(db.execute(query).scalars())


def update_status(db: Session, booking: Booking, status: BookingStatus) -> Booking:
    booking.status = status
    db.commit()
    db.refresh(booking)
    return booking


def auto_complete_past_bookings(db: Session) -> int:
    """
    Tur sanasi o'tib ketgan, hali 'confirmed' turgan barcha buyurtmalarni
    'completed'ga o'tkazadi. Kunlik cron/scheduler orqali chaqirish tavsiya etiladi
    (masalan har kuni tunda), lekin admin panel tugmasi orqali ham chaqirish mumkin.
    Qaytadi: nechta buyurtma yangilangani.
    """
    today = date.today()
    past_bookings = list(
        db.execute(
            select(Booking).where(Booking.status == BookingStatus.confirmed, Booking.tour_date < today)
        ).scalars()
    )
    for booking in past_bookings:
        booking.status = BookingStatus.completed
    db.commit()
    return len(past_bookings)
