from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..config import today as config_today
from ..auth import require_auth
from ..database import get_db
from ..models import Transaction
from ..schemas import TransactionIn, TransactionOut

router = APIRouter(prefix="/api/transactions", tags=["transactions"], dependencies=[Depends(require_auth)])


def month_range(month: str) -> tuple[date, date]:
    year, m = int(month[:4]), int(month[5:7])
    start = date(year, m, 1)
    end = date(year + 1, 1, 1) if m == 12 else date(year, m + 1, 1)
    return start, end


@router.get("", response_model=list[TransactionOut])
def list_transactions(
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    kind: str | None = Query(default=None, pattern=r"^(expense|income)$"),
    category_id: int | None = None,
    limit: int = Query(default=200, le=1000),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = select(Transaction).options(joinedload(Transaction.category))
    if month:
        start, end = month_range(month)
        q = q.where(Transaction.date >= start, Transaction.date < end)
    if kind:
        q = q.where(Transaction.kind == kind)
    if category_id:
        q = q.where(Transaction.category_id == category_id)
    q = q.order_by(Transaction.date.desc(), Transaction.id.desc()).limit(limit).offset(offset)
    return db.scalars(q).all()


@router.post("", response_model=TransactionOut)
def create_transaction(body: TransactionIn, db: Session = Depends(get_db)):
    data = body.model_dump()
    if data["date"] is None:
        data["date"] = config_today()
    tx = Transaction(**data)
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx


@router.put("/{tx_id}", response_model=TransactionOut)
def update_transaction(tx_id: int, body: TransactionIn, db: Session = Depends(get_db)):
    tx = db.get(Transaction, tx_id)
    if not tx:
        raise HTTPException(404, "Movimiento no encontrado")
    data = body.model_dump()
    if data["date"] is None:
        data["date"] = tx.date
    for k, v in data.items():
        setattr(tx, k, v)
    db.commit()
    db.refresh(tx)
    return tx


@router.delete("/{tx_id}")
def delete_transaction(tx_id: int, db: Session = Depends(get_db)):
    tx = db.get(Transaction, tx_id)
    if not tx:
        raise HTTPException(404, "Movimiento no encontrado")
    db.delete(tx)
    db.commit()
    return {"ok": True}
