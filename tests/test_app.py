import os

os.environ["DATABASE_PATH"] = "test_arena.db"   # tests use their own database
import pytest

import app as arena
import pricing


@pytest.fixture
def client():
    arena.init_db()   # fresh tables + seed data for every test
    return arena.app.test_client()


def login(client, email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_quote_weekday_morning():
    assert pricing.quote(400, "2026-12-14", 7, 1)["total"] == 472


def test_quote_6pm_weekday_peak():
    assert pricing.is_peak(18) is True
    q = pricing.quote(400, "2026-12-14", 18, 1)
    assert q["lines"][0]["rate"] == 500
    assert q["total"] == 590


def test_9pm_one_hour_slot_allowed(client):
    assert pricing.check_slot(21, 1) is None
    assert pricing.check_slot(20, 3) == "Arena closes at 22:00"
    resp = client.get("/api/quote?court_id=4&date=2026-12-15&start_hour=21&hours=1")
    assert resp.status_code == 200
    assert resp.get_json()["total"] == 590


def test_gst_half_rounds_up(client):
    resp = client.get("/api/quote?court_id=5&date=2026-12-14&start_hour=19&hours=1")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["subtotal"] == 375
    assert data["gst"] == 68
    assert data["total"] == 443
