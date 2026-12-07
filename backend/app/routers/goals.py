from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import today as config_today
from ..auth import require_auth
from ..database import get_db
from ..models import GoalContribution, SavingsGoal
from ..schemas import ContributionIn, ContributionOut, GoalIn, GoalOut

router = APIRouter(prefix="/api/goals", tags=["goals"], dependencies=[Depends(require_auth)])


def _with_saved(db: Session, goal: SavingsGoal) -> GoalOut:
    saved = db.scalar(
        select(func.coalesce(func.sum(GoalContribution.amount), 0.0)).where(GoalContribution.goal_id == goal.id)
    )
    out = GoalOut.model_validate(goal)
    out.saved = round(saved or 0.0, 2)
    return out


@router.get("", response_model=list[GoalOut])
def list_goals(include_archived: bool = False, db: Session = Depends(get_db)):
    q = select(SavingsGoal).order_by(SavingsGoal.created_at)
    if not include_archived:
        q = q.where(SavingsGoal.archived.is_(False))
    return [_with_saved(db, g) for g in db.scalars(q).all()]


@router.post("", response_model=GoalOut)
def create_goal(body: GoalIn, db: Session = Depends(get_db)):
    goal = SavingsGoal(**body.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return _with_saved(db, goal)


@router.put("/{goal_id}", response_model=GoalOut)
def update_goal(goal_id: int, body: GoalIn, db: Session = Depends(get_db)):
    goal = db.get(SavingsGoal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta no encontrada")
    for k, v in body.model_dump().items():
        setattr(goal, k, v)
    db.commit()
    return _with_saved(db, goal)


@router.delete("/{goal_id}")
def delete_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.get(SavingsGoal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta no encontrada")
    db.delete(goal)
    db.commit()
    return {"ok": True}


@router.get("/{goal_id}/contributions", response_model=list[ContributionOut])
def list_contributions(goal_id: int, db: Session = Depends(get_db)):
    return db.scalars(
        select(GoalContribution).where(GoalContribution.goal_id == goal_id).order_by(GoalContribution.date.desc())
    ).all()


@router.post("/{goal_id}/contributions", response_model=GoalOut)
def add_contribution(goal_id: int, body: ContributionIn, db: Session = Depends(get_db)):
    goal = db.get(SavingsGoal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta no encontrada")
    db.add(
        GoalContribution(
            goal_id=goal_id,
            amount=body.amount,
            date=body.date or config_today(),
            note=body.note,
        )
    )
    db.commit()
    return _with_saved(db, goal)
