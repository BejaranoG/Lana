"""Endpoints pensados para iOS Shortcuts (Atajos).

Se autentican con el header `X-Api-Token` (variable de entorno API_TOKEN),
para no lidiar con JWT desde un atajo. Las respuestas incluyen un campo
`message` listo para mostrarse en una notificación o leerse con Siri.
"""
from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..auth import require_api_token
from ..database import get_db
from ..models import Category, Transaction
from ..schemas import ShortcutTransactionIn
from .transactions import month_range

router = APIRouter(prefix="/api/shortcuts", tags=["shortcuts"], dependencies=[Depends(require_api_token)])


def _match_category(db: Session, name: str, kind: str) -> Category | None:
    if not name:
        return None
    name_l = name.strip().lower()
    cats = db.scalars(select(Category).where(Category.kind == kind)).all()
    for c in cats:  # match exacto
        if c.name.lower() == name_l:
            return c
    for c in cats:  # match parcial
        if name_l in c.name.lower() or c.name.lower() in name_l:
            return c
    return None


def _fmt(amount: float) -> str:
    return f"${amount:,.2f}"


@router.post("/transaction")
def shortcut_transaction(body: ShortcutTransactionIn, db: Session = Depends(get_db)):
    cat = _match_category(db, body.category, body.kind)
    tx = Transaction(
        kind=body.kind,
        amount=body.amount,
        category_id=cat.id if cat else None,
        note=body.note,
        date=date.today(),
    )
    db.add(tx)
    db.commit()

    start, end = month_range(date.today().strftime("%Y-%m"))
    month_total = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
            Transaction.kind == "expense", Transaction.date >= start, Transaction.date < end
        )
    )
    label = "Gasto" if body.kind == "expense" else "Ingreso"
    cat_txt = f" en {cat.icon} {cat.name}" if cat else ""
    message = f"{label} de {_fmt(body.amount)}{cat_txt} registrado. Llevas {_fmt(month_total)} gastados este mes."
    return {"ok": True, "id": tx.id, "category": cat.name if cat else None, "message": message}


@router.get("/summary")
def shortcut_summary(db: Session = Depends(get_db)):
    today = date.today()
    start, end = month_range(today.strftime("%Y-%m"))

    def total(kind: str, s, e) -> float:
        return round(
            db.scalar(
                select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
                    Transaction.kind == kind, Transaction.date >= s, Transaction.date < e
                )
            )
            or 0.0,
            2,
        )

    day_expense = round(
        db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
                Transaction.kind == "expense", Transaction.date == today
            )
        )
        or 0.0,
        2,
    )
    month_expense = total("expense", start, end)
    month_income = total("income", start, end)
    balance = round(month_income - month_expense, 2)
    message = (
        f"Hoy llevas {_fmt(day_expense)} gastados. En el mes: {_fmt(month_expense)} de gastos, "
        f"{_fmt(month_income)} de ingresos. Te quedan {_fmt(balance)}."
    )
    return {
        "today_expense": day_expense,
        "month_expense": month_expense,
        "month_income": month_income,
        "balance": balance,
        "message": message,
    }


@router.get("/categories")
def shortcut_categories(kind: str = "expense", db: Session = Depends(get_db)):
    """Lista de nombres de categorías, útil para armar un menú en el atajo."""
    cats = db.scalars(select(Category).where(Category.kind == kind).order_by(Category.position)).all()
    return {"categories": [c.name for c in cats]}
