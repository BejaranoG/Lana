from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from app import migrate
from app.database import Base

LEGACY = ["categories", "transactions", "budgets", "debts", "debt_payments", "savings_goals", "goal_contributions"]


def _head() -> str:
    return ScriptDirectory.from_config(Config(str(migrate.ALEMBIC_INI))).get_current_head()


def _version(eng) -> str:
    with eng.connect() as c:
        return c.execute(text("SELECT version_num FROM alembic_version")).scalar()


def test_migraciones_igualan_a_los_modelos(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path}/fresh.db")
    migrate.run(eng)
    with eng.connect() as c:
        diff = compare_metadata(MigrationContext.configure(c, opts={"compare_type": True}), Base.metadata)
    assert diff == []
    assert _version(eng) == _head()


def test_bd_existente_se_marca_y_conserva_datos(tmp_path):
    eng = create_engine(f"sqlite:///{tmp_path}/legacy.db")
    # Así está producción: tablas creadas con create_all, sin alembic_version
    Base.metadata.create_all(eng, tables=[Base.metadata.tables[t] for t in LEGACY])
    with eng.begin() as c:
        c.execute(text("INSERT INTO debts (name, original_balance, balance, rate_annual, min_payment, archived, created_at)"
                       " VALUES ('TDC vieja', 1000, 800, 40, 100, 0, '2026-01-01')"))
    migrate.run(eng)
    migrate.run(eng)  # idempotente: un segundo arranque no hace nada
    assert _version(eng) == _head()
    assert set(LEGACY) <= set(inspect(eng).get_table_names())
    with eng.connect() as c:
        assert c.execute(text("SELECT balance FROM debts")).scalar() == 800


def test_url_de_postgres_usa_psycopg2():
    from app.config import pg_url

    assert pg_url("postgres://u:p@h:5432/db") == "postgresql+psycopg2://u:p@h:5432/db"
    assert pg_url("postgresql://u:p@h/db") == "postgresql+psycopg2://u:p@h/db"
    assert pg_url("postgresql+psycopg2://u:p@h/db") == "postgresql+psycopg2://u:p@h/db"
    assert pg_url("sqlite:///./data/lana.db") == "sqlite:///./data/lana.db"
