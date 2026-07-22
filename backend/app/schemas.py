import datetime as dt
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Kind = Literal["expense", "income"]


# ---------- Auth ----------
class LoginIn(BaseModel):
    password: str


class TokenOut(BaseModel):
    token: str


# ---------- Categorías ----------
class CategoryBase(BaseModel):
    name: str
    kind: Kind = "expense"
    icon: str = "💸"
    color: str = "#3DDC97"
    position: int = 0


class CategoryIn(CategoryBase):
    pass


class CategoryOut(CategoryBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


# ---------- Transacciones ----------
class TransactionIn(BaseModel):
    kind: Kind = "expense"
    amount: float = Field(gt=0)
    category_id: int | None = None
    note: str = ""
    date: dt.date | None = None


class TransactionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kind: Kind
    amount: float
    category_id: int | None
    note: str
    date: dt.date
    category: CategoryOut | None = None


# ---------- Presupuestos ----------
class BudgetUpsert(BaseModel):
    category_id: int
    month: str = Field(pattern=r"^\d{4}-\d{2}$")
    amount: float = Field(ge=0)


class BudgetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    category_id: int
    month: str
    amount: float


# ---------- Deudas ----------
class DebtIn(BaseModel):
    name: str
    balance: float = Field(ge=0)
    rate_annual: float = Field(ge=0)
    min_payment: float = Field(ge=0)


class DebtOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    original_balance: float
    balance: float
    rate_annual: float
    min_payment: float
    archived: bool


class DebtPaymentIn(BaseModel):
    amount: float = Field(gt=0)
    date: dt.date | None = None
    note: str = ""


class DebtPaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    debt_id: int
    amount: float
    date: dt.date
    note: str


class SimulateIn(BaseModel):
    extra_monthly: float = Field(ge=0, default=0)


class SimDebtResult(BaseModel):
    debt_id: int
    name: str
    payoff_month: int  # meses desde hoy
    interest_paid: float


class SimStrategyResult(BaseModel):
    strategy: str
    months: int
    total_interest: float
    order: list[SimDebtResult]
    feasible: bool
    warning: str = ""


class SimulateOut(BaseModel):
    snowball: SimStrategyResult
    avalanche: SimStrategyResult
    recommended: str
    interest_saved: float


# ---------- Metas de ahorro ----------
class GoalIn(BaseModel):
    name: str
    target_amount: float = Field(gt=0)
    icon: str = "🎯"


class GoalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    target_amount: float
    icon: str
    archived: bool
    saved: float = 0


class ContributionIn(BaseModel):
    amount: float = Field(gt=0)
    date: dt.date | None = None
    note: str = ""


class ContributionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    goal_id: int
    amount: float
    date: dt.date
    note: str


# ---------- Shortcuts (iOS) ----------
class ShortcutTransactionIn(BaseModel):
    amount: float = Field(gt=0)
    category: str = ""  # nombre de la categoría, se hace match flexible
    note: str = ""
    kind: Kind = "expense"
