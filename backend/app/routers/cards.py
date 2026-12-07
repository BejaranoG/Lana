from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_auth
from .. import credit
from ..credit import card_view, due_for_cut
from ..database import get_db
from ..models import CardInstallment, CardPayment, CardStatement, Category, CreditCard, Transaction
from ..schemas import CardIn, CreditPaymentIn, CreditPaymentOut, InstallmentIn, StatementIn, StatementOut

router = APIRouter(prefix="/api/cards", tags=["cards"], dependencies=[Depends(require_auth)])


def _get(db: Session, model, obj_id: int, what: str):
    obj = db.get(model, obj_id)
    if not obj:
        raise HTTPException(404, f"{what} no encontrada")
    return obj


def make_transaction(db: Session, body: CreditPaymentIn, note: str) -> int | None:
    """Gasto opcional ligado a un pago (tarjeta o préstamo) para que cuente en el flujo del mes."""
    if not body.create_transaction:
        return None
    if body.category_id is not None and not db.get(Category, body.category_id):
        raise HTTPException(404, "Categoría no encontrada")
    tx = Transaction(
        kind="expense", amount=float(body.amount), category_id=body.category_id,
        note=(body.note or note)[:200], date=body.date or credit.today(),
    )
    db.add(tx)
    db.flush()
    return tx.id


def delete_transaction(db: Session, tx_id: int | None) -> None:
    if tx_id and (tx := db.get(Transaction, tx_id)):
        db.delete(tx)


@router.get("")
def list_cards(include_archived: bool = False, db: Session = Depends(get_db)):
    q = select(CreditCard).order_by(CreditCard.created_at)
    if not include_archived:
        q = q.where(CreditCard.archived.is_(False))
    return [card_view(c, credit.today()) for c in db.scalars(q).all()]


@router.post("")
def create_card(body: CardIn, db: Session = Depends(get_db)):
    card = CreditCard(**body.model_dump())
    db.add(card)
    db.commit()
    db.refresh(card)
    return card_view(card, credit.today())


@router.get("/{card_id}")
def get_card(card_id: int, db: Session = Depends(get_db)):
    return card_view(_get(db, CreditCard, card_id, "Tarjeta"), credit.today())


@router.put("/{card_id}")
def update_card(card_id: int, body: CardIn, db: Session = Depends(get_db)):
    card = _get(db, CreditCard, card_id, "Tarjeta")
    for k, v in body.model_dump().items():
        setattr(card, k, v)
    db.commit()
    db.refresh(card)
    return card_view(card, credit.today())


@router.delete("/{card_id}")
def delete_card(card_id: int, db: Session = Depends(get_db)):
    db.delete(_get(db, CreditCard, card_id, "Tarjeta"))
    db.commit()
    return {"ok": True}


# ---- Estados de cuenta (uno por periodo) ----
@router.get("/{card_id}/statements", response_model=list[StatementOut])
def list_statements(card_id: int, db: Session = Depends(get_db)):
    return _get(db, CreditCard, card_id, "Tarjeta").statements


@router.post("/{card_id}/statements", response_model=StatementOut)
def upsert_statement(card_id: int, body: StatementIn, db: Session = Depends(get_db)):
    """Crea o reemplaza el estado de cuenta del mes de `cut_date`."""
    card = _get(db, CreditCard, card_id, "Tarjeta")
    stmt = next((s for s in card.statements
                 if (s.cut_date.year, s.cut_date.month) == (body.cut_date.year, body.cut_date.month)), None)
    if not stmt:
        stmt = CardStatement(card_id=card_id)
        db.add(stmt)
    stmt.cut_date = body.cut_date
    stmt.due_date = body.due_date or due_for_cut(body.cut_date, card.pay_days_after_cut)
    stmt.min_payment = body.min_payment
    stmt.no_interest_payment = body.no_interest_payment
    db.commit()
    db.refresh(stmt)
    return stmt


@router.delete("/statements/{statement_id}")
def delete_statement(statement_id: int, db: Session = Depends(get_db)):
    db.delete(_get(db, CardStatement, statement_id, "Estado de cuenta"))
    db.commit()
    return {"ok": True}


# ---- Compras a meses sin intereses ----
@router.post("/{card_id}/msi")
def create_msi(card_id: int, body: InstallmentIn, db: Session = Depends(get_db)):
    card = _get(db, CreditCard, card_id, "Tarjeta")
    card.installments.append(CardInstallment(**body.model_dump()))
    db.commit()
    db.refresh(card)
    return card_view(card, credit.today())


@router.put("/msi/{msi_id}")
def update_msi(msi_id: int, body: InstallmentIn, db: Session = Depends(get_db)):
    plan = _get(db, CardInstallment, msi_id, "Compra a meses")
    for k, v in body.model_dump().items():
        setattr(plan, k, v)
    db.commit()
    db.refresh(plan.card)
    return card_view(plan.card, credit.today())


@router.delete("/msi/{msi_id}")
def delete_msi(msi_id: int, db: Session = Depends(get_db)):
    db.delete(_get(db, CardInstallment, msi_id, "Compra a meses"))
    db.commit()
    return {"ok": True}


# ---- Pagos ----
@router.get("/{card_id}/payments", response_model=list[CreditPaymentOut])
def list_payments(card_id: int, db: Session = Depends(get_db)):
    return _get(db, CreditCard, card_id, "Tarjeta").payments


@router.post("/{card_id}/payments")
def register_payment(card_id: int, body: CreditPaymentIn, db: Session = Depends(get_db)):
    """Pago a la tarjeta: baja el saldo y, si se pide, registra el gasto del mes."""
    card = _get(db, CreditCard, card_id, "Tarjeta")
    tx_id = make_transaction(db, body, f"Pago tarjeta {card.name}")
    card.payments.append(CardPayment(amount=body.amount, date=body.date or credit.today(), note=body.note, transaction_id=tx_id))
    card.balance = max(0, card.balance - body.amount)
    db.commit()
    db.refresh(card)
    return card_view(card, credit.today())


@router.delete("/payments/{payment_id}")
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    """Borra el pago: regresa el saldo y borra el gasto ligado, si lo hay."""
    payment = _get(db, CardPayment, payment_id, "Pago")
    payment.card.balance += payment.amount
    delete_transaction(db, payment.transaction_id)
    db.delete(payment)
    db.commit()
    return {"ok": True}
