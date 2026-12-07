"""Endpoints pensados para iOS Shortcuts (Atajos).

Se autentican con el header `X-Api-Token` (variable de entorno API_TOKEN),
para no lidiar con JWT desde un atajo. Las respuestas incluyen un campo
`message` listo para mostrarse en una notificación o leerse con Siri.
"""
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import today as config_today
from ..auth import require_api_token
from ..database import get_db
from ..models import Category, Transaction
from ..schemas import ShortcutTransactionIn
from .. import credit
from ..credit import upcoming
from .transactions import month_range
from .upcoming import load_credit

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
        date=config_today(),
    )
    db.add(tx)
    db.commit()

    start, end = month_range(config_today().strftime("%Y-%m"))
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
    today = config_today()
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


DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _when(d: date, today: date) -> str:
    n = (d - today).days
    if n < 0:
        return f"vencido desde el {DIAS[d.weekday()]} {d.day}"
    if n == 0:
        return "hoy"
    if n == 1:
        return "mañana"
    return f"el {DIAS[d.weekday()]}" if n < 7 else f"el {DIAS[d.weekday()]} {d.day}"


def upcoming_message(items: list[dict], today: date) -> str:
    if not items:
        return "No tienes pagos pendientes esta semana."
    parts = []
    for i in items:
        left = i["amount"] - i["paid"]
        what = f"${left:,.0f}" if left > 0 else "monto por confirmar (captura tu estado de cuenta)"
        parts.append(f"{i['name']} {what} {_when(i['date'], today)}")
    total = sum(max(0.0, i["amount"] - i["paid"]) for i in items)
    return f"Esta semana pagas: {', '.join(parts)}. Total: ${total:,.0f}."


@router.get("/upcoming")
def shortcut_upcoming(days: int = Query(7, ge=1, le=60), db: Session = Depends(get_db)):
    """Pagos de tarjetas y préstamos de los próximos días (y lo vencido), listo para Siri."""
    today = credit.today()
    data = upcoming(*load_credit(db), today, days)
    items = [i for i in data["items"] if i["date"] <= today + timedelta(days=days)]
    return {
        "items": [{"name": i["name"], "date": i["date"], "amount": round(i["amount"] - i["paid"], 2), "status": i["status"]}
                  for i in items],
        "message": upcoming_message(items, today),
    }
