from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..auth import require_auth
from .. import credit
from ..credit import upcoming
from ..database import get_db
from ..models import CreditCard, Loan

router = APIRouter(prefix="/api/upcoming", tags=["upcoming"], dependencies=[Depends(require_auth)])


def load_credit(db: Session) -> tuple[list[CreditCard], list[Loan]]:
    """Tarjetas y préstamos activos con todo lo que necesitan los cálculos."""
    cards = db.scalars(
        select(CreditCard).where(CreditCard.archived.is_(False)).options(
            selectinload(CreditCard.statements), selectinload(CreditCard.installments), selectinload(CreditCard.payments)
        )
    ).all()
    loans = db.scalars(select(Loan).where(Loan.archived.is_(False)).options(selectinload(Loan.payments))).all()
    return cards, loans


@router.get("")
def list_upcoming(days: int = Query(45, ge=1, le=120), db: Session = Depends(get_db)):
    return upcoming(*load_credit(db), credit.today(), days)
