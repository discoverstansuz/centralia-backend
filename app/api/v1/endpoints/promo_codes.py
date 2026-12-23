import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.database import get_db
from app.crud import promo_code as promo_code_crud
from app.schemas.promo_code import PromoCodeCreate, PromoCodeOut, PromoCodePublic, PromoCodeUpdate
from app.models.promo_code import PromoCode

router = APIRouter(prefix="/promo-codes", tags=["Promo codes"])


def _get_or_404(db: Session, promo_id: uuid.UUID) -> PromoCode:
    promo = db.get(PromoCode, promo_id)
    if not promo:
        raise HTTPException(status_code=404, detail="Promo-kod topilmadi")
    return promo


@router.get("/validate/{code}", response_model=PromoCodePublic)
def validate_promo_code(code: str, db: Session = Depends(get_db)):
    """Bron formasi uchun: kod faolmi va qancha chegirma beradi."""
    promo = promo_code_crud.get_active_by_code(db, code)
    if not promo:
        raise HTTPException(status_code=404, detail="Promo-kod noto'g'ri yoki faol emas")
    return promo


@router.get("", response_model=list[PromoCodeOut], dependencies=[Depends(require_admin)])
def list_promo_codes(db: Session = Depends(get_db)):
    return promo_code_crud.list_all(db)


@router.post("", response_model=PromoCodeOut, status_code=201, dependencies=[Depends(require_admin)])
def create_promo_code(data: PromoCodeCreate, db: Session = Depends(get_db)):
    if promo_code_crud.get_by_code(db, data.code):
        raise HTTPException(status_code=409, detail="Bunday promo-kod allaqachon bor")
    return promo_code_crud.create(db, data)


@router.patch("/{promo_id}", response_model=PromoCodeOut, dependencies=[Depends(require_admin)])
def update_promo_code(promo_id: uuid.UUID, data: PromoCodeUpdate, db: Session = Depends(get_db)):
    return promo_code_crud.update(db, _get_or_404(db, promo_id), data)


@router.delete("/{promo_id}", status_code=204, dependencies=[Depends(require_admin)])
def delete_promo_code(promo_id: uuid.UUID, db: Session = Depends(get_db)):
    promo_code_crud.delete(db, _get_or_404(db, promo_id))
    return Response(status_code=204)
