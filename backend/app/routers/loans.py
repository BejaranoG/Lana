from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_auth
from .. import credit
from ..credit import loan_principal, loan_view
from ..database import get_db
from ..models import Loan, LoanPayment
from ..schemas import CreditPaymentIn, CreditPaymentOut, LoanIn
from .cards import _get, delete_transaction, make_transaction

router = APIRouter(prefix="/api/loans", tags=["loans"], dependencies=[Depends(require_auth)])


@router.get("")
def list_loans(include_archived: bool = False, db: Session = Depends(get_db)):
    q = select(Loan).order_by(Loan.created_at)
    if not include_archived:
        q = q.where(Loan.archived.is_(False))
    return [loan_view(ln, credit.today()) for ln in db.scalars(q).all()]


@router.post("")
def create_loan(body: LoanIn, db: Session = Depends(get_db)):
    loan = Loan(**body.model_dump())
    if not loan.original_amount:
        loan.original_amount = loan.balance
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan_view(loan, credit.today())


@router.get("/{loan_id}")
def get_loan(loan_id: int, db: Session = Depends(get_db)):
    return loan_view(_get(db, Loan, loan_id, "Préstamo"), credit.today())


@router.put("/{loan_id}")
def update_loan(loan_id: int, body: LoanIn, db: Session = Depends(get_db)):
    loan = _get(db, Loan, loan_id, "Préstamo")
    for k, v in body.model_dump().items():
        setattr(loan, k, v)
    db.commit()
    db.refresh(loan)
    return loan_view(loan, credit.today())


@router.delete("/{loan_id}")
def delete_loan(loan_id: int, db: Session = Depends(get_db)):
    db.delete(_get(db, Loan, loan_id, "Préstamo"))
    db.commit()
    return {"ok": True}


@router.get("/{loan_id}/payments", response_model=list[CreditPaymentOut])
def list_payments(loan_id: int, db: Session = Depends(get_db)):
    return _get(db, Loan, loan_id, "Préstamo").payments


@router.post("/{loan_id}/payments")
def register_payment(loan_id: int, body: CreditPaymentIn, db: Session = Depends(get_db)):
    """Mensualidad (baja el saldo menos el interés del periodo) o abono a capital (todo al saldo).
    Si el saldo llega a cero, el préstamo se archiva. 🎉"""
    loan = _get(db, Loan, loan_id, "Préstamo")
    principal = loan_principal(loan, body.amount, body.is_extra)
    tx_id = make_transaction(db, body, f"Pago préstamo {loan.name}")
    loan.payments.append(LoanPayment(
        amount=body.amount, principal=principal, is_extra=body.is_extra,
        date=body.date or credit.today(), note=body.note, transaction_id=tx_id,
    ))
    loan.balance -= principal
    if loan.balance <= 0:
        loan.balance, loan.archived = 0, True
    db.commit()
    db.refresh(loan)
    return loan_view(loan, credit.today())


@router.delete("/payments/{payment_id}")
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    payment = _get(db, LoanPayment, payment_id, "Pago")
    payment.loan.balance += payment.principal
    payment.loan.archived = False
    delete_transaction(db, payment.transaction_id)
    db.delete(payment)
    db.commit()
    return {"ok": True}
