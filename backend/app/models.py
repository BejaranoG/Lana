import datetime as dt
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    kind: Mapped[str] = mapped_column(String(10), default="expense")  # expense | income
    icon: Mapped[str] = mapped_column(String(8), default="💸")
    color: Mapped[str] = mapped_column(String(9), default="#3DDC97")
    position: Mapped[int] = mapped_column(default=0)

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="category")


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(10), default="expense")  # expense | income
    amount: Mapped[float] = mapped_column(Float)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    note: Mapped[str] = mapped_column(String(200), default="")
    date: Mapped[dt.date] = mapped_column(Date, default=dt.date.today)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    category: Mapped[Category | None] = relationship(back_populates="transactions")


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (UniqueConstraint("category_id", "month", name="uq_budget_cat_month"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id", ondelete="CASCADE"))
    month: Mapped[str] = mapped_column(String(7))  # YYYY-MM
    amount: Mapped[float] = mapped_column(Float, default=0)

    category: Mapped[Category] = relationship()


class Debt(Base):
    __tablename__ = "debts"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    original_balance: Mapped[float] = mapped_column(Float, default=0)
    balance: Mapped[float] = mapped_column(Float, default=0)  # saldo actual
    rate_annual: Mapped[float] = mapped_column(Float, default=0)  # % anual
    min_payment: Mapped[float] = mapped_column(Float, default=0)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    payments: Mapped[list["DebtPayment"]] = relationship(back_populates="debt", cascade="all, delete-orphan")


class DebtPayment(Base):
    __tablename__ = "debt_payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    debt_id: Mapped[int] = mapped_column(ForeignKey("debts.id", ondelete="CASCADE"))
    amount: Mapped[float] = mapped_column(Float)
    date: Mapped[dt.date] = mapped_column(Date, default=dt.date.today)
    note: Mapped[str] = mapped_column(String(200), default="")

    debt: Mapped[Debt] = relationship(back_populates="payments")


class SavingsGoal(Base):
    __tablename__ = "savings_goals"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    target_amount: Mapped[float] = mapped_column(Float, default=0)
    icon: Mapped[str] = mapped_column(String(8), default="🎯")
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    contributions: Mapped[list["GoalContribution"]] = relationship(back_populates="goal", cascade="all, delete-orphan")


class GoalContribution(Base):
    __tablename__ = "goal_contributions"

    id: Mapped[int] = mapped_column(primary_key=True)
    goal_id: Mapped[int] = mapped_column(ForeignKey("savings_goals.id", ondelete="CASCADE"))
    amount: Mapped[float] = mapped_column(Float)
    date: Mapped[dt.date] = mapped_column(Date, default=dt.date.today)
    note: Mapped[str] = mapped_column(String(200), default="")

    goal: Mapped[SavingsGoal] = relationship(back_populates="contributions")


# ---------- Tarjetas de crédito y préstamos ----------
# Montos nuevos en Numeric(12,2): centavos exactos (Decimal), sin errores de float.
Money = Numeric(12, 2)
Rate = Numeric(6, 2)  # % anual, p. ej. 45.50


class CreditCard(Base):
    __tablename__ = "credit_cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    bank: Mapped[str] = mapped_column(String(80), default="")
    last4: Mapped[str] = mapped_column(String(4), default="")
    color: Mapped[str] = mapped_column(String(9), default="#3DDC97")
    credit_limit: Mapped[Decimal] = mapped_column(Money, default=0)
    balance: Mapped[Decimal] = mapped_column(Money, default=0)
    rate_annual: Mapped[Decimal] = mapped_column(Rate, default=0)
    cut_day: Mapped[int] = mapped_column(default=1)  # 1-31; si el mes es más corto, el último día
    pay_days_after_cut: Mapped[int] = mapped_column(default=20)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    statements: Mapped[list["CardStatement"]] = relationship(
        back_populates="card", cascade="all, delete-orphan", order_by="CardStatement.cut_date.desc()"
    )
    installments: Mapped[list["CardInstallment"]] = relationship(
        back_populates="card", cascade="all, delete-orphan", order_by="CardInstallment.purchase_date"
    )
    payments: Mapped[list["CardPayment"]] = relationship(
        back_populates="card", cascade="all, delete-orphan", order_by="CardPayment.date.desc()"
    )


class CardStatement(Base):
    """Estado de cuenta de un periodo: lo capturas a mano cuando llega."""

    __tablename__ = "card_statements"
    __table_args__ = (UniqueConstraint("card_id", "cut_date", name="uq_statement_card_cut"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("credit_cards.id", ondelete="CASCADE"))
    cut_date: Mapped[dt.date] = mapped_column(Date)
    due_date: Mapped[dt.date] = mapped_column(Date)  # la real del estado de cuenta
    min_payment: Mapped[Decimal] = mapped_column(Money, default=0)
    no_interest_payment: Mapped[Decimal] = mapped_column(Money, default=0)

    card: Mapped[CreditCard] = relationship(back_populates="statements")


class CardInstallment(Base):
    """Compra a meses sin intereses (MSI)."""

    __tablename__ = "card_installments"

    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("credit_cards.id", ondelete="CASCADE"))
    description: Mapped[str] = mapped_column(String(120))
    total_amount: Mapped[Decimal] = mapped_column(Money)
    months: Mapped[int] = mapped_column()
    purchase_date: Mapped[dt.date] = mapped_column(Date)

    card: Mapped[CreditCard] = relationship(back_populates="installments")


class CardPayment(Base):
    __tablename__ = "card_payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    card_id: Mapped[int] = mapped_column(ForeignKey("credit_cards.id", ondelete="CASCADE"))
    amount: Mapped[Decimal] = mapped_column(Money)
    date: Mapped[dt.date] = mapped_column(Date, default=dt.date.today)
    note: Mapped[str] = mapped_column(String(200), default="")
    transaction_id: Mapped[int | None] = mapped_column(ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True)

    card: Mapped[CreditCard] = relationship(back_populates="payments")


class Loan(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    institution: Mapped[str] = mapped_column(String(80), default="")
    kind: Mapped[str] = mapped_column(String(20), default="personal")  # personal|automotriz|nomina|hipotecario|otro
    original_amount: Mapped[Decimal] = mapped_column(Money, default=0)
    balance: Mapped[Decimal] = mapped_column(Money, default=0)
    rate_annual: Mapped[Decimal] = mapped_column(Rate, default=0)
    term_months: Mapped[int] = mapped_column(default=12)
    payment_amount: Mapped[Decimal] = mapped_column(Money, default=0)
    frequency: Mapped[str] = mapped_column(String(10), default="monthly")  # monthly | biweekly
    payment_day: Mapped[int] = mapped_column(default=1)  # solo mensual; quincenal = 15 y último del mes
    start_date: Mapped[dt.date] = mapped_column(Date)
    paid_before: Mapped[int] = mapped_column(default=0)  # pagos hechos antes de registrarlo en Lana
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    payments: Mapped[list["LoanPayment"]] = relationship(
        back_populates="loan", cascade="all, delete-orphan", order_by="LoanPayment.date.desc()"
    )


class LoanPayment(Base):
    __tablename__ = "loan_payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="CASCADE"))
    amount: Mapped[Decimal] = mapped_column(Money)
    principal: Mapped[Decimal] = mapped_column(Money)  # lo que bajó el saldo (para revertir al borrar)
    is_extra: Mapped[bool] = mapped_column(Boolean, default=False)  # abono a capital: no cuenta como mensualidad
    date: Mapped[dt.date] = mapped_column(Date, default=dt.date.today)
    note: Mapped[str] = mapped_column(String(200), default="")
    transaction_id: Mapped[int | None] = mapped_column(ForeignKey("transactions.id", ondelete="SET NULL"), nullable=True)

    loan: Mapped[Loan] = relationship(back_populates="payments")
