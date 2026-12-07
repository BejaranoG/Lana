"""Cálculos de tarjetas y préstamos: fechas de corte/pago, MSI, calendario de pagos
y la lista de próximos pagos. Funciones puras (no tocan la BD) para probarlas fácil.

Regla de fechas: el día de corte se guarda como día del mes (1-31) y si el mes es
más corto se usa su último día (31 → 28/29 feb, 30 abr). La fecha límite se guarda
como "días después del corte": es como la define el banco (días naturales, ~20) y
no se descuadra con meses cortos. Si capturas el estado de cuenta, su fecha real manda.
"""
import calendar
import math
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from . import config

CENT = Decimal("0.01")


def today() -> date:
    """Un solo punto para "hoy" en la zona horaria de la app (los tests lo fijan)."""
    return config.today()


# ---------- Fechas ----------
def clamp_day(year: int, month: int, day: int) -> date:
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def month_add(year: int, month: int, delta: int) -> tuple[int, int]:
    idx = year * 12 + month - 1 + delta
    return idx // 12, idx % 12 + 1


def cut_on_or_before(d: date, cut_day: int) -> date:
    c = clamp_day(d.year, d.month, cut_day)
    if c <= d:
        return c
    return clamp_day(*month_add(d.year, d.month, -1), cut_day)


def cut_after(d: date, cut_day: int) -> date:
    """Primer corte estrictamente después de `d`."""
    c = clamp_day(d.year, d.month, cut_day)
    if c > d:
        return c
    return clamp_day(*month_add(d.year, d.month, 1), cut_day)


def cuts_between(start: date, end: date, cut_day: int) -> list[date]:
    """Cortes con start <= corte <= end."""
    out, (y, m) = [], (start.year, start.month)
    while (c := clamp_day(y, m, cut_day)) <= end:
        if c >= start:
            out.append(c)
        y, m = month_add(y, m, 1)
    return out


def due_for_cut(cut: date, days_after: int) -> date:
    # ponytail: no recorre a día hábil; la fecha real del estado de cuenta la corrige.
    return cut + timedelta(days=days_after)


# ---------- MSI ----------
def msi_monthly(total: Decimal, months: int) -> Decimal:
    return (Decimal(total) / months).quantize(CENT, ROUND_HALF_UP)


def msi_schedule(total: Decimal, months: int, purchase_date: date, cut_day: int) -> list[tuple[date, Decimal]]:
    """(corte en que se carga, monto) de cada mensualidad. La primera cae en el primer
    corte después de la compra; la última absorbe los centavos del redondeo."""
    total = Decimal(total)
    first = cut_after(purchase_date, cut_day)
    monthly = msi_monthly(total, months)
    out = []
    for i in range(months):
        amount = monthly if i < months - 1 else total - monthly * (months - 1)
        out.append((clamp_day(*month_add(first.year, first.month, i), cut_day), amount))
    return out


def msi_status(plan, cut_day: int, today: date) -> dict:
    sched = msi_schedule(plan.total_amount, plan.months, plan.purchase_date, cut_day)
    charged = sum(1 for c, _ in sched if c <= today)
    pending = sum((a for c, a in sched if c > today), Decimal(0))
    return {
        "id": plan.id,
        "description": plan.description,
        "total_amount": float(plan.total_amount),
        "months": plan.months,
        "purchase_date": plan.purchase_date,
        "monthly": float(sched[0][1]),
        "charged": charged,
        "remaining": plan.months - charged,
        "pending_amount": float(pending),
        "next_charge": next((c for c, _ in sched if c > today), None),
        "last_charge": sched[-1][0],
    }


# ---------- Tarjetas ----------
def _statement_for(card, cut: date):
    """Estado de cuenta del periodo: se empata por mes del corte (el banco puede moverlo unos días)."""
    return next((s for s in card.statements if (s.cut_date.year, s.cut_date.month) == (cut.year, cut.month)), None)


def card_periods(card, start: date, end: date, today: date) -> list[dict]:
    """Periodos cuya fecha límite cae entre start y end, con lo que toca pagar."""
    periods = []
    for cut in cuts_between(start - timedelta(days=card.pay_days_after_cut + 40), end, card.cut_day):
        stmt = _statement_for(card, cut)
        due = stmt.due_date if stmt else due_for_cut(cut, card.pay_days_after_cut)
        if due > end:
            continue
        msi = sum(
            (a for p in card.installments for c, a in msi_schedule(p.total_amount, p.months, p.purchase_date, card.cut_day)
             if (c.year, c.month) == (cut.year, cut.month)),
            Decimal(0),
        )
        if not stmt and (due < today or (not msi and (cut > today or card.balance <= 0))):
            # Sin estado de cuenta no hay cómo saber si un periodo pasado quedó pagado,
            # y un periodo futuro sin MSI todavía no tiene monto conocido.
            continue
        # Con estado de cuenta: los montos del banco (ya incluyen las MSI).
        # Sin él: estimado con las mensualidades MSI de ese corte.
        periods.append((cut, due, stmt, msi, stmt.no_interest_payment if stmt else msi))

    # Los pagos hechos después de un corte cubren primero el periodo pendiente más viejo
    # (un pago tardío liquida lo vencido, no el periodo siguiente).
    pool = sorted([[p.date, Decimal(p.amount)] for p in card.payments], key=lambda x: x[0])
    out = []
    for cut, due, stmt, msi, target in periods:
        paid = Decimal(0)
        for pay in pool:
            if pay[0] > cut and paid < target:
                take = min(pay[1], target - paid)
                pay[1] -= take
                paid += take
        if not start <= due <= end:
            continue
        covered = bool(
            (target > 0 and paid >= target)
            or (stmt and target <= 0)
            or (stmt and due < today and paid >= stmt.min_payment)  # pasó la fecha con el mínimo cubierto
        )
        out.append({
            "date": due,
            "kind": "card",
            "id": card.id,
            "name": card.name,
            "color": card.color,
            "cut_date": cut,
            "amount": float(target),
            "min_payment": float(stmt.min_payment) if stmt else None,
            "no_interest_payment": float(stmt.no_interest_payment) if stmt else None,
            "msi_amount": float(msi),
            "estimated": stmt is None,
            "paid": float(paid),
            "covered": covered,
        })
    return out


def card_view(card, today: date) -> dict:
    limit, balance = Decimal(card.credit_limit), Decimal(card.balance)
    msi = [msi_status(p, card.cut_day, today) for p in card.installments]
    periods = card_periods(card, today, today + timedelta(days=62), today)
    last = card.statements[0] if card.statements else None
    return {
        "id": card.id,
        "name": card.name,
        "bank": card.bank,
        "last4": card.last4,
        "color": card.color,
        "credit_limit": float(limit),
        "balance": float(balance),
        "rate_annual": float(card.rate_annual),
        "cut_day": card.cut_day,
        "pay_days_after_cut": card.pay_days_after_cut,
        "archived": card.archived,
        "available": float(limit - balance),
        "usage_pct": round(float(balance / limit * 100), 1) if limit > 0 else 0.0,
        "next_cut": cut_after(today - timedelta(days=1), card.cut_day),
        "next_due": next((p["date"] for p in periods), None),
        "last_statement": {
            "id": last.id,
            "cut_date": last.cut_date,
            "due_date": last.due_date,
            "min_payment": float(last.min_payment),
            "no_interest_payment": float(last.no_interest_payment),
        } if last else None,
        "msi": msi,
        "msi_pending": round(sum(m["pending_amount"] for m in msi), 2),
        "msi_monthly": round(sum(m["monthly"] for m in msi if m["remaining"] > 0), 2),
    }


# ---------- Préstamos ----------
def periodic_rate(loan) -> float:
    return float(loan.rate_annual) / 100 / (24 if loan.frequency == "biweekly" else 12)


def loan_dates(start: date, frequency: str, payment_day: int, count: int) -> list[date]:
    """Fechas de pago después de `start`. Mensual: `payment_day` de cada mes.
    Quincenal: día 15 y último día de cada mes (calendario de nómina)."""
    out, (y, m) = [], (start.year, start.month)
    while len(out) < count:
        days = (15, 31) if frequency == "biweekly" else (payment_day,)
        out += [d for dd in days if (d := clamp_day(y, m, dd)) > start]
        y, m = month_add(y, m, 1)
    return out[:count]


def periods_to_payoff(balance: float, r: float, payment: float) -> int | None:
    """Pagos que faltan según saldo y tasa (fórmula de amortización). None = no se liquida."""
    if balance <= 0:
        return 0
    if payment <= 0 or payment <= balance * r:
        return None
    if r == 0:
        return math.ceil(balance / payment - 1e-9)
    # -0.01: un residuo de centavos (mensualidad redondeada) no cuenta como otro pago
    return math.ceil(-math.log(1 - r * balance / payment) / math.log(1 + r) - 0.01)


def loan_paid_count(loan) -> int:
    return loan.paid_before + sum(1 for p in loan.payments if not p.is_extra)


def loan_remaining(loan) -> int:
    if loan.balance <= 0:
        return 0
    total = loan.term_months * (2 if loan.frequency == "biweekly" else 1)
    by_count = max(0, total - loan_paid_count(loan))
    by_balance = periods_to_payoff(float(loan.balance), periodic_rate(loan), float(loan.payment_amount))
    remaining = by_count if by_balance is None else min(by_count, by_balance)
    return max(remaining, 1)  # queda saldo: al menos un pago más


def loan_principal(loan, amount: Decimal, extra: bool) -> Decimal:
    """Cuánto baja el saldo un pago. Mensualidad: el monto menos el interés del periodo.
    Abono a capital: todo el monto."""
    balance = Decimal(loan.balance)
    interest = Decimal(0) if extra else (balance * Decimal(str(periodic_rate(loan)))).quantize(CENT, ROUND_HALF_UP)
    return min(balance, max(Decimal(0), Decimal(amount) - interest))


def loan_view(loan, today: date) -> dict:
    paid, remaining = loan_paid_count(loan), loan_remaining(loan)
    dates = loan_dates(loan.start_date, loan.frequency, loan.payment_day, paid + remaining)
    return {
        "id": loan.id,
        "name": loan.name,
        "institution": loan.institution,
        "kind": loan.kind,
        "original_amount": float(loan.original_amount),
        "balance": float(loan.balance),
        "rate_annual": float(loan.rate_annual),
        "term_months": loan.term_months,
        "payment_amount": float(loan.payment_amount),
        "frequency": loan.frequency,
        "payment_day": loan.payment_day,
        "start_date": loan.start_date,
        "paid_before": loan.paid_before,
        "archived": loan.archived,
        "payments_made": paid,
        "payments_remaining": remaining,
        "next_due": dates[paid] if remaining else None,
        "payoff_date": dates[-1] if remaining else None,
    }


def loan_items(loan, start: date, end: date) -> list[dict]:
    paid, remaining = loan_paid_count(loan), loan_remaining(loan)
    dates = loan_dates(loan.start_date, loan.frequency, loan.payment_day, paid + remaining)
    return [
        {
            "date": d,
            "kind": "loan",
            "id": loan.id,
            "name": loan.name,
            "color": "#FFC24B",
            "amount": float(loan.payment_amount),
            "paid": float(loan.payment_amount) if i < paid else 0.0,
            "covered": i < paid,
        }
        for i, d in enumerate(dates)
        if start <= d <= end
    ]


# ---------- Próximos pagos ----------
def upcoming(cards, loans, today: date, days: int = 45) -> dict:
    horizon = today + timedelta(days=days)
    m_start = today.replace(day=1)
    m_end = clamp_day(today.year, today.month, 31)
    lo, hi = min(today - timedelta(days=31), m_start), max(horizon, m_end)

    everything = [p for c in cards for p in card_periods(c, lo, hi, today)]
    everything += [i for ln in loans for i in loan_items(ln, lo, hi)]
    everything.sort(key=lambda i: (i["date"], i["name"]))

    for i in everything:
        left = (i["date"] - today).days
        i["days_left"] = left
        i["status"] = "vencido" if left < 0 else "pronto" if left <= 3 else "ok"

    in_month = [i for i in everything if m_start <= i["date"] <= m_end]
    return {
        "today": today,
        "items": [i for i in everything if not i["covered"] and today - timedelta(days=31) <= i["date"] <= horizon],
        "month_total": round(sum(i["amount"] for i in in_month), 2),
        "month_pending": round(sum(max(0.0, i["amount"] - i["paid"]) for i in in_month if not i["covered"]), 2),
    }


# ---------- Simulador de deudas ----------
def simulation_items(cards, loans, today: date) -> list[dict]:
    """Tarjetas y préstamos en el formato del simulador. Las MSI entran como deudas al 0%."""
    out = []
    for c in cards:
        msi = [msi_status(p, c.cut_day, today) for p in c.installments]
        active = [m for m in msi if m["pending_amount"] > 0]
        msi_monthly_total = sum(m["monthly"] for m in active)
        revolving = float(c.balance) - sum(m["pending_amount"] for m in active)
        last_min = float(c.statements[0].min_payment) if c.statements else 0.0
        if revolving > 0:
            out.append({"key": f"card-{c.id}", "kind": "card", "id": c.id, "name": c.name, "balance": revolving,
                        "rate": float(c.rate_annual), "min_payment": max(0.0, last_min - msi_monthly_total)})
        for m in active:
            out.append({"key": f"msi-{m['id']}", "kind": "msi", "id": m["id"], "name": f"{c.name} · {m['description']}",
                        "balance": m["pending_amount"], "rate": 0.0, "min_payment": m["monthly"]})
    for ln in loans:
        if ln.balance > 0:
            per_month = 2 if ln.frequency == "biweekly" else 1
            out.append({"key": f"loan-{ln.id}", "kind": "loan", "id": ln.id, "name": ln.name, "balance": float(ln.balance),
                        "rate": float(ln.rate_annual), "min_payment": float(ln.payment_amount) * per_month})
    return out
