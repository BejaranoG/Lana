from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import today as config_today
from ..auth import require_auth
from .. import credit
from ..credit import simulation_items
from ..database import get_db
from ..models import Debt, DebtPayment
from ..schemas import (
    DebtIn,
    DebtOut,
    DebtPaymentIn,
    DebtPaymentOut,
    SimDebtResult,
    SimStrategyResult,
    SimulateIn,
    SimulateOut,
)
from .upcoming import load_credit

router = APIRouter(prefix="/api/debts", tags=["debts"], dependencies=[Depends(require_auth)])

MAX_MONTHS = 600  # tope de simulación: 50 años


@router.get("", response_model=list[DebtOut])
def list_debts(include_archived: bool = False, db: Session = Depends(get_db)):
    q = select(Debt).order_by(Debt.created_at)
    if not include_archived:
        q = q.where(Debt.archived.is_(False))
    return db.scalars(q).all()


@router.post("", response_model=DebtOut)
def create_debt(body: DebtIn, db: Session = Depends(get_db)):
    debt = Debt(**body.model_dump(), original_balance=body.balance)
    db.add(debt)
    db.commit()
    db.refresh(debt)
    return debt


@router.put("/{debt_id}", response_model=DebtOut)
def update_debt(debt_id: int, body: DebtIn, db: Session = Depends(get_db)):
    debt = db.get(Debt, debt_id)
    if not debt:
        raise HTTPException(404, "Deuda no encontrada")
    for k, v in body.model_dump().items():
        setattr(debt, k, v)
    if debt.balance > debt.original_balance:
        debt.original_balance = debt.balance
    if debt.balance <= 0:
        debt.balance = 0
        debt.archived = True
    db.commit()
    db.refresh(debt)
    return debt


@router.delete("/{debt_id}")
def delete_debt(debt_id: int, db: Session = Depends(get_db)):
    debt = db.get(Debt, debt_id)
    if not debt:
        raise HTTPException(404, "Deuda no encontrada")
    db.delete(debt)
    db.commit()
    return {"ok": True}


@router.get("/{debt_id}/payments", response_model=list[DebtPaymentOut])
def list_payments(debt_id: int, db: Session = Depends(get_db)):
    return db.scalars(
        select(DebtPayment).where(DebtPayment.debt_id == debt_id).order_by(DebtPayment.date.desc())
    ).all()


@router.post("/{debt_id}/payments", response_model=DebtOut)
def register_payment(debt_id: int, body: DebtPaymentIn, db: Session = Depends(get_db)):
    """Registra un pago y descuenta el saldo. Si llega a cero, archiva la deuda. 🎉"""
    debt = db.get(Debt, debt_id)
    if not debt:
        raise HTTPException(404, "Deuda no encontrada")
    payment = DebtPayment(
        debt_id=debt_id,
        amount=body.amount,
        date=body.date or config_today(),
        note=body.note,
    )
    db.add(payment)
    debt.balance = max(0.0, round(debt.balance - body.amount, 2))
    if debt.balance == 0:
        debt.archived = True
    db.commit()
    db.refresh(debt)
    return debt


def _simulate(debts: list[dict], extra: float, strategy: str) -> SimStrategyResult:
    """Simulación mes a mes. snowball = menor saldo primero, avalanche = mayor tasa primero."""
    items = [dict(d) for d in debts if d["balance"] > 0]
    if not items:
        return SimStrategyResult(strategy=strategy, months=0, total_interest=0, order=[], feasible=True)

    if strategy == "snowball":
        items.sort(key=lambda d: d["balance"])
    else:
        items.sort(key=lambda d: -d["rate"])

    total_interest = 0.0
    results: dict[str, SimDebtResult] = {}
    month = 0

    while any(d["balance"] > 0.005 for d in items):
        month += 1
        if month > MAX_MONTHS:
            return SimStrategyResult(
                strategy=strategy,
                months=MAX_MONTHS,
                total_interest=round(total_interest, 2),
                order=list(results.values()),
                feasible=False,
                warning="Con esos pagos la deuda no se liquida en 50 años; los pagos no cubren los intereses.",
            )

        # 1. Intereses del mes
        for d in items:
            if d["balance"] > 0:
                interest = d["balance"] * (d["rate"] / 100 / 12)
                d["balance"] += interest
                d["interest"] += interest
                total_interest += interest

        # 2. Pagos mínimos
        freed = 0.0
        for d in items:
            if d["balance"] > 0:
                pay = min(d["min_payment"], d["balance"])
                d["balance"] -= pay
            else:
                freed += d["min_payment"]  # mínimo liberado de deudas ya pagadas

        # 3. Extra + mínimos liberados van a la deuda objetivo (la primera viva en el orden)
        pool = extra + freed
        for d in items:
            if pool <= 0:
                break
            if d["balance"] > 0:
                pay = min(pool, d["balance"])
                d["balance"] -= pay
                pool -= pay

        # 4. Registrar liquidaciones
        for d in items:
            if d["balance"] <= 0.005 and d["key"] not in results:
                results[d["key"]] = SimDebtResult(
                    key=d["key"],
                    kind=d["kind"],
                    debt_id=d["id"],
                    name=d["name"],
                    payoff_month=month,
                    interest_paid=round(d["interest"], 2),
                )

    ordered = sorted(results.values(), key=lambda r: r.payoff_month)
    return SimStrategyResult(
        strategy=strategy,
        months=month,
        total_interest=round(total_interest, 2),
        order=ordered,
        feasible=True,
    )


@router.post("/simulate", response_model=SimulateOut)
def simulate(body: SimulateIn, db: Session = Depends(get_db)):
    """Plan de pago con todo: deudas sueltas + tarjetas (las MSI al 0%) + préstamos."""
    debts = db.scalars(select(Debt).where(Debt.archived.is_(False), Debt.balance > 0)).all()
    base = [
        {
            "key": f"debt-{d.id}",
            "kind": "debt",
            "id": d.id,
            "name": d.name,
            "balance": d.balance,
            "rate": d.rate_annual,
            "min_payment": d.min_payment,
            "interest": 0.0,
        }
        for d in debts
    ]
    base += [{**i, "interest": 0.0} for i in simulation_items(*load_credit(db), credit.today())]
    snowball = _simulate(base, body.extra_monthly, "snowball")
    avalanche = _simulate(base, body.extra_monthly, "avalanche")
    saved = round(snowball.total_interest - avalanche.total_interest, 2)
    recommended = "avalanche" if saved > 0 else "snowball"
    return SimulateOut(
        snowball=snowball,
        avalanche=avalanche,
        recommended=recommended,
        interest_saved=abs(saved),
        min_total=round(sum(d["min_payment"] for d in base), 2),
    )
