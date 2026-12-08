from logging.config import fileConfig

from alembic import context

from app import models  # noqa: F401  registra las tablas en Base.metadata
from app.database import Base, engine

config = context.config
if config.config_file_name and config.attributes.get("configure_logger", True):
    fileConfig(config.config_file_name, disable_existing_loggers=False)


def _run(connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_as_batch=connection.dialect.name == "sqlite",  # SQLite no soporta ALTER completo
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


# ponytail: solo modo online; agrega offline (--sql) si algún día necesitas generar SQL a mano.
connection = config.attributes.get("connection")
if connection is None:
    with engine.begin() as connection:
        _run(connection)
else:
    _run(connection)
