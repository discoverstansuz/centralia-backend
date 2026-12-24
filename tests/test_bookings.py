import uuid
from datetime import date, timedelta

import pytest
import requests

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.promo_code import PromoCode
from app.models.tour import Tour
from app.services import notify


def payload(tour_id, **extra):
    return {
        "tour_id": tour_id, "full_name": "Test Guest", "email": "guest@example.com", "phone": "+491701234567",
        "tour_date": (date.today() + timedelta(days=30)).isoformat(), "num_adults": 2, "num_children": 1, **extra,
    }


@pytest.fixture
def sent(monkeypatch):
    messages = []
    monkeypatch.setattr(notify, "_send_telegram", lambda text: messages.append(("telegram", text)))
    monkeypatch.setattr(
        notify, "_send_email", lambda to, subject, body, reply_to=None: messages.append((to, subject + "\n" + body))
    )
    return messages


def test_booking_is_saved_and_everyone_is_notified(client, tour, sent, monkeypatch):
    monkeypatch.setattr(settings, "BOOKING_NOTIFY_EMAIL", "operator@example.com")
    res = client.post("/api/v1/bookings", json=payload(tour, lang="de", notes="Vegetarian"))
    assert res.status_code == 201
    number = res.json()["booking_number"]
    assert res.json()["total_price"] == "200.00"  # 80 * (2 + 0.5)

    assert [to for to, _ in sent] == ["telegram", "operator@example.com", "guest@example.com"]
    assert all(number in text and "Khiva" in text for _, text in sent)
    assert "Vegetarian" in sent[0][1]
    assert "Buchungsnummer" in sent[2][1]


def test_price_comes_from_the_selected_option(client, tour, sent):
    body = client.post("/api/v1/bookings", json=payload(tour, pricing_option_id="private")).json()
    assert body["total_price"] == "301.25"  # 120.5 * 2.5
    assert "Shaxsiy" in body["notes"]


@pytest.fixture
def tiered_tour(client, tour):
    """Narxi odam soniga bog'liq tur, saytdagi turlarning ko'pi kabi."""
    def tier(option_id, price, low, high, type_="private"):
        return {"id": option_id, "type": type_, "label": {"en": option_id}, "price": price, "currency": "USD",
                "min_people": low, "max_people": high}

    with SessionLocal() as db:
        db.get(Tour, uuid.UUID(tour)).pricing_options = [
            tier("solo", 6135, 1, 1), tier("two", 3395, 2, 2), tier("three", 2845, 3, 3),
            tier("five", 2440, 5, 16), tier("shared", 500, 2, 20, "group"),
        ]
        db.commit()
    return tour


@pytest.mark.parametrize("option, adults, children, total, note", [
    ("solo", 1, 0, "6135.00", None),
    ("two", 2, 0, "6790.00", None),
    ("three", 2, 1, "7112.50", None),  # bola bilan 3 kishi
    ("solo", 2, 0, "6790.00", "moslandi"),  # saytda standart holat: "1 person" + 2 katta
    ("solo", 2, 1, "8487.50", "moslandi"),
    ("five", 1, 0, "2440.00", "DIQQAT"),  # to'g'ri narx qimmatroq: ko'rsatilgani qoladi
    ("solo", 4, 0, "24540.00", "DIQQAT"),  # 4 kishiga shu turdagi narx yo'q
    ("shared", 1, 0, "500.00", "DIQQAT"),  # guruhdan shaxsiy turga o'tkazilmaydi
])
def test_price_tier_follows_party_size(client, tiered_tour, sent, option, adults, children, total, note):
    res = client.post("/api/v1/bookings", json=payload(
        tiered_tour, pricing_option_id=option, num_adults=adults, num_children=children,
    ))
    assert res.status_code == 201
    assert res.json()["total_price"] == total
    warned = [word for word in ("moslandi", "DIQQAT") if word in sent[0][1]]
    assert warned == ([note] if note else [])
    assert total in sent[2][1] and "DIQQAT" not in sent[2][1]


def test_promo_code_discounts_the_selected_option(client, tour, sent):
    with SessionLocal() as db:
        db.add(PromoCode(code="HOTEL10", discount_percent=10))
        db.commit()
    body = client.post(
        "/api/v1/bookings", json=payload(tour, pricing_option_id="private", promo_code="hotel10", ref_code="hotel")
    ).json()
    assert (body["discount_amount"], body["total_price"]) == ("30.13", "271.12")  # 301.25 - 10%
    assert "HOTEL10" in sent[0][1] and "Hamkor havolasi: hotel" in sent[0][1]


@pytest.mark.parametrize("extra, status", [
    ({"pricing_option_id": "missing"}, 400),
    ({"promo_code": "MISSING"}, 400),
    ({"tour_date": "2020-01-01"}, 422),
    ({"phone": "1" * 21}, 422),
    ({"num_adults": 0}, 422),
])
def test_invalid_bookings_are_rejected(client, tour, sent, extra, status):
    assert client.post("/api/v1/bookings", json=payload(tour, **extra)).status_code == status
    assert sent == []


def test_booking_survives_notification_failure(client, tour, monkeypatch):
    def fail(*args, **kwargs):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "x")
    monkeypatch.setattr(settings, "TELEGRAM_CHAT_ID", "1")
    monkeypatch.setattr(settings, "SMTP_USER", "a@example.com")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "x")
    monkeypatch.setattr(requests, "post", fail)
    monkeypatch.setattr(notify.smtplib, "SMTP", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    assert client.post("/api/v1/bookings", json=payload(tour)).status_code == 201


def test_public_forms_are_rate_limited(client, tour, sent):
    codes = [client.post("/api/v1/bookings", json=payload(tour)).status_code for _ in range(11)]
    assert codes == [201] * 10 + [429]


def test_contact_message_reaches_telegram(client, sent):
    res = client.post("/api/v1/contact-messages", json={"name": "Ann", "email": "a@example.com", "message": "Hello"})
    assert res.status_code == 201
    assert sent[0][0] == "telegram" and "Hello" in sent[0][1]


def test_site_domain_is_allowed_by_cors(client):
    res = client.options("/api/v1/bookings", headers={
        "Origin": "https://www.discover-stans.uz", "Access-Control-Request-Method": "POST",
    })
    assert res.headers["access-control-allow-origin"] == "https://www.discover-stans.uz"


def test_customer_email_comes_from_the_site_domain(monkeypatch):
    delivered = []

    class FakeSMTP:
        def __init__(self, *args, **kwargs): ...
        def __enter__(self): return self
        def __exit__(self, *args): ...
        def starttls(self): ...
        def login(self, user, password): ...
        def send_message(self, message): delivered.append(message)

    monkeypatch.setattr(notify.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(settings, "SMTP_USER", "resend")
    monkeypatch.setattr(settings, "SMTP_PASSWORD", "x")
    monkeypatch.setattr(settings, "SMTP_FROM_EMAIL", "booking@discover-stans.uz")
    notify.notify_new_booking(notify.BookingNotice(
        number="CT-1", tour_title="Khiva", tour_date="2027-03-01", adults=1, children=0, total="80.00 USD",
        full_name="Ann", email="ann@example.com", phone="+1", notes=None, promo=None, ref_code=None, lang="en",
    ))
    operator, customer = delivered
    assert operator["To"] == settings.CONTACT_EMAIL and operator["Reply-To"] == "ann@example.com"
    assert customer["To"] == "ann@example.com" and customer["Reply-To"] == settings.CONTACT_EMAIL
    assert customer["From"] == "Discover Stans <booking@discover-stans.uz>"
    assert customer["Message-ID"].endswith("@discover-stans.uz>") and customer["Date"]
    assert "http" not in customer.get_content()
