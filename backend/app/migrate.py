"""Aplica migraciones al arrancar: `python -m app.migrate` (lo corre el Dockerfile).

Si la BD ya tiene tablas pero no `alembic_version` (creada con create_all antes de
Alembic), primero la marca como 0001 sin tocar nada y luego aplica lo pendiente.
"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from .database import engine

BASE_REVISION = "0001"
ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def run(bind=engine) -> None:
    cfg = Config(str(ALEMBIC_INI))
    with bind.begin() as conn:
        cfg.attributes["connection"] = conn
        tables = set(inspect(conn).get_table_names())
        if "transactions" in tables and "alembic_version" not in tables:
            print("BD existente sin Alembic: marcando como 0001 (no se modifica nada)")
            command.stamp(cfg, BASE_REVISION)
        command.upgrade(cfg, "head")


if __name__ == "__main__":
    run()
