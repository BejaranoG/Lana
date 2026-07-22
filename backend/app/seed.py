from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Category

DEFAULT_CATEGORIES = [
    # (nombre, kind, icono, color)
    ("Comida", "expense", "🌮", "#FF9F5A"),
    ("Súper", "expense", "🛒", "#5EC8F2"),
    ("Gasolina", "expense", "⛽", "#F2785E"),
    ("Casa", "expense", "🏠", "#B08DF2"),
    ("Servicios", "expense", "💡", "#FFC24B"),
    ("Salud", "expense", "🩺", "#63E6BE"),
    ("Entretenimiento", "expense", "🎮", "#F26EB4"),
    ("Suscripciones", "expense", "📺", "#8A7DF2"),
    ("Ropa", "expense", "👕", "#6EC9F2"),
    ("Educación", "expense", "📚", "#7DE38A"),
    ("Otros", "expense", "🧾", "#9AA8A1"),
    ("Sueldo", "income", "💼", "#3DDC97"),
    ("Ingreso extra", "income", "✨", "#7DE38A"),
]


def seed_categories(db: Session) -> None:
    existing = db.execute(select(Category.id).limit(1)).first()
    if existing:
        return
    for i, (name, kind, icon, color) in enumerate(DEFAULT_CATEGORIES):
        db.add(Category(name=name, kind=kind, icon=icon, color=color, position=i))
    db.commit()
