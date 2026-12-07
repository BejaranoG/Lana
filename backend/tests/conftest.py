import os
import tempfile

# Antes de importar la app: BD temporal y token del atajo
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["API_TOKEN"] = "test-token"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app import migrate  # noqa: E402
from app.auth import require_auth  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

migrate.run()  # el esquema de pruebas sale de las migraciones, igual que en producción
app.dependency_overrides[require_auth] = lambda: "owner"


@pytest.fixture
def client():
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(text(f"DELETE FROM {table.name}"))
    with TestClient(app) as c:
        yield c
