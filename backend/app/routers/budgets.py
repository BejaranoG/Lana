from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..auth import require_auth
from ..database import get_db
from ..models import Budget
from ..schemas import BudgetOut, BudgetUpsert

router = APIRouter(prefix="/api/budgets", tags=["budgets"], dependencies=[Depends(require_auth)])


@router.get("", response_model=list[BudgetOut])
def list_budgets(month: str = Query(pattern=r"^\d{4}-\d{2}$"), db: Session = Depends(get_db)):
    return db.scalars(select(Budget).where(Budget.month == month)).all()


@router.put("", response_model=BudgetOut)
def upsert_budget(body: BudgetUpsert, db: Session = Depends(get_db)):
    budget = db.scalar(
        select(Budget).where(Budget.category_id == body.category_id, Budget.month == body.month)
    )
    if budget:
        budget.amount = body.amount
    else:
        budget = Budget(**body.model_dump())
        db.add(budget)
    db.commit()
    db.refresh(budget)
    return budget


@router.post("/copy-previous")
def copy_previous_month(month: str = Query(pattern=r"^\d{4}-\d{2}$"), db: Session = Depends(get_db)):
    """Copia los presupuestos del mes anterior al mes indicado (solo los que falten)."""
    year, m = int(month[:4]), int(month[5:7])
    prev = f"{year - 1}-12" if m == 1 else f"{year}-{m - 1:02d}"
    prev_budgets = db.scalars(select(Budget).where(Budget.month == prev)).all()
    existing = {b.category_id for b in db.scalars(select(Budget).where(Budget.month == month)).all()}
    copied = 0
    for b in prev_budgets:
        if b.category_id not in existing:
            db.add(Budget(category_id=b.category_id, month=month, amount=b.amount))
            copied += 1
    db.commit()
    return {"copied": copied, "from": prev}


@router.delete("/{budget_id}")
def delete_budget(budget_id: int, db: Session = Depends(get_db)):
    budget = db.get(Budget, budget_id)
    if not budget:
        raise HTTPException(404, "Presupuesto no encontrado")
    db.delete(budget)
    db.commit()
    return {"ok": True}
