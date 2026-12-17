from app.models import EmailOutbox, User
from tests.conftest import auth_header


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.get_json()
    assert body["success"] is True
    assert body["data"]["database"] == "ok"


def test_customer_registration_and_welcome_outbox(client, app):
    res = client.post(
        "/api/auth/register",
        json={
            "name": "Priya Verma",
            "email": "priya@example.com",
            "phone": "9811223344",
            "password": "Password123",
        },
    )
    assert res.status_code == 201
    data = res.get_json()["data"]
    assert data["user"]["role"] == "customer"
    assert "access_token" in data

    with app.app_context():
        user = User.query.filter_by(email="priya@example.com").first()
        assert user is not None
        assert user.password_hash != "Password123"
        outbox = EmailOutbox.query.filter_by(
            recipient_email="priya@example.com", event_type="customer_welcome"
        ).first()
        assert outbox is not None
        assert outbox.status == "sent"


def test_customer_cannot_access_admin_routes(client, customer_token):
    res = client.get("/api/admin/dashboard", headers=auth_header(customer_token))
    assert res.status_code == 403


def test_customer_cannot_use_admin_login(client):
    res = client.post(
        "/api/auth/admin/login",
        json={"email": "cust@test.com", "password": "CustPass123!"},
    )
    assert res.status_code == 401


def test_password_reset_workflow(client, app):
    res = client.post("/api/auth/password-reset/request", json={"email": "cust@test.com"})
    assert res.status_code == 200

    with app.app_context():
        ob = EmailOutbox.query.filter_by(event_type="password_reset").first()
        assert ob is not None
        raw_token = ob.context_json["reset_token"]

    res2 = client.post(
        "/api/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "NewSecurePassword123!"},
    )
    assert res2.status_code == 200

    login_res = client.post(
        "/api/auth/login",
        json={"email": "cust@test.com", "password": "NewSecurePassword123!"},
    )
    assert login_res.status_code == 200
