import datetime as dt
from decimal import Decimal
from typing import Annotated, Literal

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
    key: str  # "debt-1", "card-2", "msi-3", "loan-4"
    kind: str = "debt"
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
    min_total: float = 0  # suma de mínimos/mensualidades de todo lo que entra al plan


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


# ---------- Tarjetas y préstamos ----------
# Entrada en Decimal (centavos exactos); la salida se arma en app/credit.py con floats.
Money = Annotated[Decimal, Field(ge=0, max_digits=12, decimal_places=2)]
PosMoney = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]
Rate = Annotated[Decimal, Field(ge=0, le=999, decimal_places=2)]


class CardIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    bank: str = Field("", max_length=80)
    last4: str = Field("", pattern=r"^(\d{4})?$")
    color: str = "#3DDC97"
    credit_limit: Money = Decimal(0)
    balance: Money = Decimal(0)
    rate_annual: Rate = Decimal(0)
    cut_day: int = Field(ge=1, le=31)
    pay_days_after_cut: int = Field(20, ge=1, le=60)
    archived: bool = False


class StatementIn(BaseModel):
    cut_date: dt.date
    due_date: dt.date | None = None  # vacío = corte + días de la tarjeta
    min_payment: Money = Decimal(0)
    no_interest_payment: Money = Decimal(0)


class StatementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    card_id: int
    cut_date: dt.date
    due_date: dt.date
    min_payment: float
    no_interest_payment: float


class InstallmentIn(BaseModel):
    description: str = Field(min_length=1, max_length=120)
    total_amount: PosMoney
    months: int = Field(ge=1, le=60)
    purchase_date: dt.date


class CreditPaymentIn(BaseModel):
    amount: PosMoney
    date: dt.date | None = None
    note: str = Field("", max_length=200)
    create_transaction: bool = False  # también registrarlo como gasto del mes
    category_id: int | None = None
    is_extra: bool = False  # solo préstamos: abono a capital


class CreditPaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    amount: float
    date: dt.date
    note: str
    transaction_id: int | None
    is_extra: bool = False


class LoanIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    institution: str = Field("", max_length=80)
    kind: Literal["personal", "automotriz", "nomina", "hipotecario", "otro"] = "personal"
    original_amount: Money = Decimal(0)
    balance: Money = Decimal(0)
    rate_annual: Rate = Decimal(0)
    term_months: int = Field(ge=1, le=480)
    payment_amount: Money = Decimal(0)
    frequency: Literal["monthly", "biweekly"] = "monthly"
    payment_day: int = Field(1, ge=1, le=31)
    start_date: dt.date
    paid_before: int = Field(0, ge=0)
    archived: bool = False
