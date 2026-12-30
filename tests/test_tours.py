import pytest

from app.core.database import SessionLocal
from app.models.content import Review
from app.models.tour import Tour


@pytest.fixture
def tours(client):
    def add(db, slug, reviews=0, hidden_reviews=0, **extra):
        tour = Tour(title={"en": slug}, slug=slug, duration_days=1, price=50, **extra)
        db.add(tour)
        db.flush()
        for published in [True] * reviews + [False] * hidden_reviews:
            db.add(Review(tour_id=tour.id, reviewer_name="Guest", rating=5, text="Great", is_published=published))

    with SessionLocal() as db:
        add(db, "plain", hidden_reviews=5)
        add(db, "featured", is_featured=True)
        add(db, "one-review", reviews=1)
        add(db, "three-reviews", reviews=3)
        for i in range(8):
            add(db, f"other-{i}")
        db.commit()


def slugs(client, **params):
    return [t["slug"] for t in client.get("/api/v1/tours", params=params).json()["items"]]


def test_reviewed_tours_come_first_then_featured(client, tours):
    assert slugs(client)[:3] == ["three-reviews", "one-review", "featured"]


def test_every_tour_appears_once_across_pages(client, tours):
    seen = [slug for page in range(1, 5) for slug in slugs(client, page=page, page_size=3)]
    assert len(seen) == 12
    assert len(set(seen)) == 12
