import os
import pytest

os.environ["DATABASE_PATH"] = "test_expenses.db"

from app import app
from database import initialize_database


@pytest.fixture
def client():
    if os.path.exists("test_expenses.db"):
        os.remove("test_expenses.db")

    initialize_database()

    app.config["TESTING"] = True

    with app.test_client() as client:
        yield client