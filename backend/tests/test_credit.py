from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app import config, credit
from app.credit import (
    cut_after,
    cut_on_or_before,
    cuts_between,
    due_for_cut,
    loan_dates,
    msi_schedule,
    periods_to_payoff,
)

HOY = date(2026, 12, 7)  # lunes
TOKEN = {"X-Api-Token": "test-token"}


@pytest.fixture(autouse=True)
def hoy_fijo(monkeypatch):
    monkeypatch.setattr(credit, "today", lambda: HOY)


# ---------- Zona horaria ----------
def test_hoy_es_en_hora_de_mexico():
    # 8 dic 02:00 UTC = 7 dic 20:00 en CDMX: todavía es 7
    assert config.today(datetime(2026, 12, 8, 2, 0, tzinfo=timezone.utc)) == date(2026, 12, 7)
    assert config.today(datetime(2026, 12, 8, 7, 0, tzinfo=timezone.utc)) == date(2026, 12, 8)


# ---------- Fechas de corte y pago ----------
def test_corte_dia_31_en_meses_cortos():
    assert cuts_between(date(2026, 1, 1), date(2026, 5, 31), 31) == [
        date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31), date(2026, 4, 30), date(2026, 5, 31),
    ]
    assert cuts_between(date(2028, 2, 1), date(2028, 2, 29), 31) == [date(2028, 2, 29)]  # bisiesto
    assert cuts_between(date(2026, 2, 1), date(2026, 3, 31), 30) == [date(2026, 2, 28), date(2026, 3, 30)]


def test_corte_anterior_y_siguiente():
    assert cut_on_or_before(date(2026, 3, 15), 31) == date(2026, 2, 28)
    assert cut_on_or_before(date(2026, 3, 31), 31) == date(2026, 3, 31)
    assert cut_after(date(2026, 2, 28), 31) == date(2026, 3, 31)  # el día del corte no cuenta
    assert cut_after(date(2026, 12, 31), 5) == date(2027, 1, 5)


def test_fecha_limite_dias_despues_del_corte():
    assert due_for_cut(date(2026, 1, 31), 20) == date(2026, 2, 20)
    assert due_for_cut(date(2026, 2, 28), 20) == date(2026, 3, 20)
    assert due_for_cut(date(2026, 12, 25), 20) == date(2027, 1, 14)  # cruza de año


# ---------- MSI ----------
def test_msi_mensualidades_y_redondeo():
    sched = msi_schedule(Decimal("1000"), 3, date(2026, 1, 31), 31)
    assert sched == [
        (date(2026, 2, 28), Decimal("333.33")),
        (date(2026, 3, 31), Decimal("333.33")),
        (date(2026, 4, 30), Decimal("333.34")),
    ]
    assert [a for _, a in msi_schedule(Decimal("200"), 3, date(2026, 1, 1), 10)] == [
        Decimal("66.67"), Decimal("66.67"), Decimal("66.66"),
    ]
    assert sum(a for _, a in msi_schedule(Decimal("12345.67"), 18, date(2026, 5, 3), 15)) == Decimal("12345.67")


# ---------- Préstamos ----------
def test_calendario_de_prestamos():
    assert loan_dates(date(2026, 1, 10), "biweekly", 1, 4) == [
        date(2026, 1, 15), date(2026, 1, 31), date(2026, 2, 15), date(2026, 2, 28),
    ]
    assert loan_dates(date(2026, 1, 31), "monthly", 31, 3) == [date(2026, 2, 28), date(2026, 3, 31), date(2026, 4, 30)]


def test_pagos_restantes_por_saldo():
    assert periods_to_payoff(10000, 0, 1000) == 10
    assert periods_to_payoff(100000, 0.01, 2224.44) == 60  # PMT de 60 meses al 1% mensual
    assert periods_to_payoff(100000, 0.01, 1000) is None  # no cubre ni el interés


# ---------- Endpoints ----------
def _setup(client):
    card = client.post("/api/cards", json={
        "name": "BBVA", "color": "#5EC8F2", "credit_limit": 50000, "balance": 12000,
        "rate_annual": 45, "cut_day": 31, "pay_days_after_cut": 20,
    }).json()
    client.post(f"/api/cards/{card['id']}/msi", json={
        "description": "Laptop", "total_amount": 12000, "months": 12, "purchase_date": "2026-10-15",
    })
    client.post(f"/api/cards/{card['id']}/statements", json={
        "cut_date": "2026-11-30", "min_payment": 600, "no_interest_payment": 4000,
    })
    loan = client.post("/api/loans", json={
        "name": "Auto", "institution": "Banorte", "kind": "automotriz", "balance": 100000, "rate_annual": 12,
        "term_months": 24, "payment_amount": 5400, "frequency": "monthly", "payment_day": 9,
        "start_date": "2026-01-09", "paid_before": 10,
    }).json()
    return card, loan


def test_tarjeta_disponible_uso_y_msi(client):
    card, _ = _setup(client)
    c = client.get(f"/api/cards/{card['id']}").json()
    assert c["available"] == 38000 and c["usage_pct"] == 24.0
    assert c["next_cut"] == "2026-12-31"
    assert c["next_due"] == "2026-12-20"  # corte 30 nov (nov no tiene 31) + 20 días
    assert c["last_statement"]["due_date"] == "2026-12-20"
    m = c["msi"][0]
    assert (m["monthly"], m["charged"], m["remaining"], m["pending_amount"]) == (1000, 2, 10, 10000)
    assert m["next_charge"] == "2026-12-31"


def test_estado_de_cuenta_se_reemplaza_por_periodo(client):
    card, _ = _setup(client)
    client.post(f"/api/cards/{card['id']}/statements", json={
        "cut_date": "2026-11-30", "due_date": "2026-12-21", "min_payment": 700, "no_interest_payment": 4100,
    })
    stmts = client.get(f"/api/cards/{card['id']}/statements").json()
    assert len(stmts) == 1 and stmts[0]["min_payment"] == 700 and stmts[0]["due_date"] == "2026-12-21"


def test_prestamo_pagos_y_liquidacion(client):
    _, loan = _setup(client)
    assert loan["payments_made"] == 10 and loan["payments_remaining"] == 14
    assert loan["next_due"] == "2026-12-09" and loan["payoff_date"] == "2028-01-09"

    after = client.post(f"/api/loans/{loan['id']}/payments", json={"amount": 5400, "date": "2026-12-08"}).json()
    assert after["balance"] == 95600  # 5400 - 1000 de interés del mes
    assert after["payments_made"] == 11 and after["next_due"] == "2027-01-09"

    extra = client.post(f"/api/loans/{loan['id']}/payments", json={"amount": 50000, "is_extra": True}).json()
    assert extra["balance"] == 45600 and extra["payments_made"] == 11  # abono a capital no cuenta como mensualidad
    assert after["payments_remaining"] == 13 and extra["payments_remaining"] == 9  # el saldo manda sobre el plazo
    assert extra["payoff_date"] == "2027-09-09"

    pid = next(p["id"] for p in client.get(f"/api/loans/{loan['id']}/payments").json() if p["is_extra"])
    client.delete(f"/api/loans/payments/{pid}")
    assert client.get(f"/api/loans/{loan['id']}").json()["balance"] == 95600


def test_proximos_pagos(client):
    _setup(client)
    data = client.get("/api/upcoming?days=45").json()
    got = [(i["date"], i["kind"], i["amount"], i["status"], i.get("estimated")) for i in data["items"]]
    assert got == [
        ("2026-12-09", "loan", 5400, "pronto", None),
        ("2026-12-20", "card", 4000, "ok", False),
        ("2027-01-09", "loan", 5400, "ok", None),
        ("2027-01-20", "card", 1000, "ok", True),  # sin estado de cuenta: mensualidad MSI estimada
    ]
    assert data["month_total"] == 9400 and data["month_pending"] == 9400


def test_pagos_a_tarjeta_cubren_el_periodo(client):
    card, _ = _setup(client)
    client.post(f"/api/cards/{card['id']}/payments", json={"amount": 600, "date": "2026-12-08"})
    data = client.get("/api/upcoming").json()
    bbva = next(i for i in data["items"] if i["date"] == "2026-12-20")
    assert bbva["paid"] == 600 and data["month_pending"] == 8800

    client.post(f"/api/cards/{card['id']}/payments", json={"amount": 3400, "date": "2026-12-10"})
    data = client.get("/api/upcoming").json()
    assert all(i["date"] != "2026-12-20" for i in data["items"])  # pagado para no generar intereses
    assert data["month_total"] == 9400 and data["month_pending"] == 5400
    assert client.get(f"/api/cards/{card['id']}").json()["balance"] == 8000


def test_pago_tardio_cubre_el_periodo_vencido(client):
    card = client.post("/api/cards", json={"name": "Nu", "balance": 3200, "credit_limit": 20000, "cut_day": 5}).json()
    client.post(f"/api/cards/{card['id']}/statements", json={
        "cut_date": "2026-11-05", "min_payment": 400, "no_interest_payment": 3200,
    })
    items = client.get("/api/upcoming").json()["items"]
    assert [(i["date"], i["status"], i["amount"]) for i in items] == [
        ("2026-11-25", "vencido", 3200),
        ("2026-12-25", "ok", 0),  # ya pasó el corte del 5 dic: falta capturar su estado de cuenta
    ]

    # Se paga el 7 dic, después del corte del 5 dic: debe cubrir el periodo vencido de noviembre
    client.post(f"/api/cards/{card['id']}/payments", json={"amount": 3200, "date": "2026-12-07"})
    assert client.get("/api/upcoming").json()["items"] == []  # vencido cubierto y saldo en cero


def test_pago_con_movimiento_y_borrado(client):
    card, _ = _setup(client)
    client.post(f"/api/cards/{card['id']}/payments", json={"amount": 500, "date": "2026-12-08", "create_transaction": True})
    pay = client.get(f"/api/cards/{card['id']}/payments").json()[0]
    assert pay["transaction_id"]
    assert client.get("/api/transactions?month=2026-12").json()[0]["amount"] == 500

    client.delete(f"/api/cards/payments/{pay['id']}")
    assert client.get(f"/api/cards/{card['id']}").json()["balance"] == 12000
    assert client.get("/api/transactions?month=2026-12").json() == []


def test_vencidos_y_mensaje_para_siri(client):
    _setup(client)
    client.post("/api/loans", json={
        "name": "Nómina", "balance": 20000, "term_months": 12, "payment_amount": 2000,
        "payment_day": 1, "start_date": "2026-01-01", "paid_before": 10,
    })
    items = client.get("/api/upcoming").json()["items"]
    assert items[0]["name"] == "Nómina" and items[0]["status"] == "vencido" and items[0]["days_left"] == -6

    r = client.get("/api/shortcuts/upcoming", headers=TOKEN).json()
    assert r["message"] == (
        "Esta semana pagas: Nómina $2,000 vencido desde el martes 1, Auto $5,400 el miércoles. Total: $7,400."
    )
    assert client.get("/api/shortcuts/upcoming").status_code == 401


def test_simulador_y_dashboard_incluyen_tarjetas_y_prestamos(client):
    _setup(client)
    client.post("/api/debts", json={"name": "Préstamo familiar", "balance": 5000, "rate_annual": 0, "min_payment": 500})
    sim = client.post("/api/debts/simulate", json={"extra_monthly": 2000}).json()
    assert {o["kind"] for o in sim["avalanche"]["order"]} == {"debt", "card", "msi", "loan"}
    assert sim["avalanche"]["feasible"]
    # mínimos: deuda 500 + tarjeta (600 - 1000 MSI → 0) + MSI 1000 + préstamo 5400
    assert sim["min_total"] == 6900

    dash = client.get("/api/dashboard?month=2026-12").json()
    assert dash["total_debt"] == 5000 + 12000 + 100000
