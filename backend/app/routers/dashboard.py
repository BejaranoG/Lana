from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..auth import require_auth
from ..database import get_db
from ..models import Budget, Category, CreditCard, Debt, GoalContribution, Loan, SavingsGoal, Transaction
from .transactions import month_range

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"], dependencies=[Depends(require_auth)])


def shift_month(month: str, delta: int) -> str:
    year, m = int(month[:4]), int(month[5:7])
    idx = year * 12 + (m - 1) + delta
    return f"{idx // 12}-{idx % 12 + 1:02d}"


@router.get("")
def dashboard(month: str = Query(pattern=r"^\d{4}-\d{2}$"), db: Session = Depends(get_db)):
    start, end = month_range(month)

    def total(kind: str, s: date, e: date) -> float:
        val = db.scalar(
            select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
                Transaction.kind == kind, Transaction.date >= s, Transaction.date < e
            )
        )
        return round(val or 0.0, 2)

    income = total("income", start, end)
    expense = total("expense", start, end)

    # Gasto por categoría del mes + presupuesto
    rows = db.execute(
        select(
            Category.id,
            Category.name,
            Category.icon,
            Category.color,
            func.coalesce(func.sum(Transaction.amount), 0.0).label("spent"),
        )
        .join(Transaction, Transaction.category_id == Category.id)
        .where(Transaction.kind == "expense", Transaction.date >= start, Transaction.date < end)
        .group_by(Category.id)
        .order_by(func.sum(Transaction.amount).desc())
    ).all()
    budgets = {
        b.category_id: b.amount for b in db.scalars(select(Budget).where(Budget.month == month)).all()
    }
    # Gastos sin categoría
    uncat = db.scalar(
        select(func.coalesce(func.sum(Transaction.amount), 0.0)).where(
            Transaction.kind == "expense",
            Transaction.category_id.is_(None),
            Transaction.date >= start,
            Transaction.date < end,
        )
    )
    by_category = [
        {
            "category_id": r.id,
            "name": r.name,
            "icon": r.icon,
            "color": r.color,
            "spent": round(r.spent, 2),
            "budget": budgets.get(r.id),
        }
        for r in rows
    ]
    if uncat and uncat > 0:
        by_category.append(
            {"category_id": None, "name": "Sin categoría", "icon": "❔", "color": "#9AA8A1", "spent": round(uncat, 2), "budget": None}
        )

    # Tendencia de los últimos 6 meses (incluyendo el actual)
    trend = []
    for delta in range(-5, 1):
        mth = shift_month(month, delta)
        s, e = month_range(mth)
        trend.append({"month": mth, "income": total("income", s, e), "expense": total("expense", s, e)})

    # Últimos movimientos
    recent = db.scalars(
        select(Transaction)
        .options(joinedload(Transaction.category))
        .order_by(Transaction.date.desc(), Transaction.id.desc())
        .limit(8)
    ).all()
    recent_out = [
        {
            "id": t.id,
            "kind": t.kind,
            "amount": t.amount,
            "note": t.note,
            "date": t.date.isoformat(),
            "category": {"name": t.category.name, "icon": t.category.icon, "color": t.category.color}
            if t.category
            else None,
        }
        for t in recent
    ]

    # Resumen de deudas y ahorro
    total_debt = sum(
        float(db.scalar(select(func.coalesce(func.sum(m.balance), 0)).where(m.archived.is_(False))) or 0)
        for m in (Debt, CreditCard, Loan)
    )
    total_saved = db.scalar(select(func.coalesce(func.sum(GoalContribution.amount), 0.0)))
    total_targets = db.scalar(
        select(func.coalesce(func.sum(SavingsGoal.target_amount), 0.0)).where(SavingsGoal.archived.is_(False))
    )
    total_budget = round(sum(budgets.values()), 2)

    return {
        "month": month,
        "income": income,
        "expense": expense,
        "balance": round(income - expense, 2),
        "total_budget": total_budget,
        "by_category": by_category,
        "trend": trend,
        "recent": recent_out,
        "total_debt": round(total_debt or 0.0, 2),
        "total_saved": round(total_saved or 0.0, 2),
        "total_targets": round(total_targets or 0.0, 2),
    }
