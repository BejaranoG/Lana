from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .config import STATIC_DIR
from .database import SessionLocal
from .routers import (
    auth_routes, budgets, cards, categories, dashboard, debts, goals, loans, shortcuts, transactions, upcoming,
)
from .seed import seed_categories


@asynccontextmanager
async def lifespan(_: FastAPI):
    # El esquema lo maneja Alembic (python -m app.migrate corre antes de uvicorn)
    with SessionLocal() as db:
        seed_categories(db)
    yield


app = FastAPI(title="Lana", docs_url="/api/docs", openapi_url="/api/openapi.json", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_routes.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(budgets.router)
app.include_router(debts.router)
app.include_router(cards.router)
app.include_router(loans.router)
app.include_router(upcoming.router)
app.include_router(goals.router)
app.include_router(dashboard.router)
app.include_router(shortcuts.router)


@app.get("/api/health")
def health():
    return {"ok": True}


# ---- Frontend (build de Vite) + fallback de SPA ----
static_path = Path(STATIC_DIR)
if static_path.exists():
    app.mount("/assets", StaticFiles(directory=static_path / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        candidate = static_path / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(static_path / "index.html")
