import os
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

# Contraseña de acceso a la app (obligatoria en producción).
APP_PASSWORD = os.getenv("APP_PASSWORD", "cambiame")

# Llave para firmar los JWT. Cámbiala en Railway.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-cambiame")

# Token estático para iOS Shortcuts (header X-Api-Token). Si está vacío,
# el endpoint de shortcuts queda deshabilitado.
API_TOKEN = os.getenv("API_TOKEN", "")

# Días de vigencia de la sesión (es una app personal, sesión larga).
TOKEN_DAYS = int(os.getenv("TOKEN_DAYS", "30"))

# Base de datos: SQLite por default; apunta DATABASE_URL a Postgres si quieres.
_default_sqlite = "sqlite:///./data/lana.db"
DATABASE_URL = os.getenv("DATABASE_URL", _default_sqlite)



def pg_url(url: str) -> str:
    """Railway entrega postgres://. Se fija el driver psycopg2 (el que instala requirements.txt):
    desde SQLAlchemy 2.1, postgresql:// sin driver usa psycopg v3 y el arranque truena."""
    if url.startswith(("postgres://", "postgresql://")):
        return "postgresql+psycopg2://" + url.split("://", 1)[1]
    return url


DATABASE_URL = pg_url(DATABASE_URL)

if DATABASE_URL.startswith("sqlite"):
    # Asegura que exista la carpeta del archivo .db
    db_path = DATABASE_URL.split("sqlite:///")[-1]
    if db_path and db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)

# Carpeta con el build del frontend (la llena el Dockerfile).
STATIC_DIR = os.getenv("STATIC_DIR", str(Path(__file__).resolve().parents[2] / "frontend" / "dist"))

# Zona horaria para decidir qué día es "hoy" (el servidor de Railway corre en UTC:
# sin esto, después de las 6 pm en CDMX ya sería mañana).
TIMEZONE = ZoneInfo(os.getenv("APP_TIMEZONE", "America/Mexico_City"))


def today(now: datetime | None = None) -> date:
    return (now or datetime.now(TIMEZONE)).astimezone(TIMEZONE).date()
