import os

import pytest

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    pytest.exit("TEST_DATABASE_URL kerak (bo'sh PostgreSQL bazasi)", returncode=2)

# app import qilinishidan oldin: testlar hech qachon haqiqiy bazaga ulanmasligi va xabar yubormasligi kerak
os.environ.update(
    DATABASE_URL=TEST_DATABASE_URL, SECRET_KEY="test", SMTP_USER="", SMTP_PASSWORD="",
    TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="", BOOKING_NOTIFY_EMAIL="",
)

from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402, F401
from app.core import rate_limit  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.tour import Tour  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.create_all(engine)
    rate_limit._hits.clear()
    yield TestClient(app)
    Base.metadata.drop_all(engine)


@pytest.fixture
def tour(client):
    with SessionLocal() as db:
        tour = Tour(
            title={"uz": "Xiva", "ru": "Хива", "en": "Khiva"}, slug="khiva", duration_days=1, price=80,
            pricing_options=[
                {"id": "private", "type": "private", "label": {"uz": "Shaxsiy", "en": "Private"},
                 "price": 120.5, "currency": "USD"},
            ],
        )
        db.add(tour)
        db.commit()
        return str(tour.id)
