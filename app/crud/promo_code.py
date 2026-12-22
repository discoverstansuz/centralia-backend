from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.promo_code import PromoCode
from app.schemas.promo_code import PromoCodeCreate, PromoCodeUpdate


def get_by_code(db: Session, code: str) -> PromoCode | None:
    return db.execute(select(PromoCode).where(PromoCode.code == code.strip().upper())).scalar_one_or_none()


def get_active_by_code(db: Session, code: str) -> PromoCode | None:
    promo = get_by_code(db, code)
    return promo if promo and promo.is_active else None


def list_all(db: Session) -> list[PromoCode]:
    return list(db.execute(select(PromoCode).order_by(PromoCode.created_at.desc())).scalars())


def create(db: Session, data: PromoCodeCreate) -> PromoCode:
    promo = PromoCode(**data.model_dump())
    db.add(promo)
    db.commit()
    db.refresh(promo)
    return promo


def update(db: Session, promo: PromoCode, data: PromoCodeUpdate) -> PromoCode:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(promo, field, value)
    db.commit()
    db.refresh(promo)
    return promo


def delete(db: Session, promo: PromoCode) -> None:
    db.delete(promo)
    db.commit()
