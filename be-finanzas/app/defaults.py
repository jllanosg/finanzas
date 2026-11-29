from sqlalchemy.orm import Session

from app.models import Category

DEMO_EMAIL = "jamie@quesito.app"
DEMO_PASSWORD = "quesito123"
DEMO_FULL_NAME = "Jamie Davis"
DEFAULT_AVATAR_COLOR = "#c5e6b4"

DEFAULT_CATEGORIES: list[tuple[str, str, str, str]] = [
    ("Housing", "home", "blue", "expense"),
    ("Groceries", "shopping", "gold", "expense"),
    ("Food & drink", "coffee", "peach", "expense"),
    ("Transport", "transport", "blue", "expense"),
    ("Utilities", "utilities", "lavender", "expense"),
    ("Lifestyle", "sparkle", "purple", "expense"),
    ("Income", "arrow-down-left", "mint", "income"),
    ("Other", "tag", "gray", "expense"),
]


def create_default_categories(db: Session, user_id: int) -> dict[str, Category]:
    """Create the starter categories for a user and return them by name."""
    categories = {
        name: Category(user_id=user_id, name=name, icon=icon, color=color, kind=kind)
        for name, icon, color, kind in DEFAULT_CATEGORIES
    }
    db.add_all(categories.values())
    return categories
