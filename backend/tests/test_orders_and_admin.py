from decimal import Decimal
from unittest.mock import patch
from app.extensions import db
from app.models import EmailOutbox, InventoryTransaction, Order, Product
from app.tasks.email_tasks import send_outbox_email_task
from tests.conftest import auth_header


def test_cart_coupon_and_backend_pricing(client, customer_token):
    headers = auth_header(customer_token)
    products = client.get("/api/products").get_json()["data"]
    apple = next(p for p in products if p["sku"] == "TEST-001")

    res = client.post("/api/cart/items", json={"product_id": apple["id"], "quantity": 2}, headers=headers)
    assert res.status_code == 201
    summary = res.get_json()["data"]["summary"]
    assert summary["subtotal"] == 300.0
    assert summary["delivery_charge"] == 29.0  # below 499 free delivery threshold
    assert summary["total_amount"] == 329.0

    # Apply SAVE10 (10% off = Rs. 30)
    res_c = client.post("/api/cart/coupon", json={"code": "SAVE10"}, headers=headers)
    assert res_c.status_code == 200
    summary = res_c.get_json()["data"]["summary"]
    assert summary["coupon_discount"] == 30.0
    assert summary["total_amount"] == 299.0


def test_stock_validation_prevents_overselling(client, customer_token):
    headers = auth_header(customer_token)
    products = client.get("/api/products").get_json()["data"]
    banana = next(p for p in products if p["sku"] == "TEST-002")  # stock = 2

    res = client.post("/api/cart/items", json={"product_id": banana["id"], "quantity": 5}, headers=headers)
    assert res.status_code == 400
    assert "Only 2 unit" in res.get_json()["error"]


def test_checkout_idempotency_price_preservation_and_cancellation(client, app, customer_token, admin_token):
    headers = auth_header(customer_token)
    products = client.get("/api/products").get_json()["data"]
    apple = next(p for p in products if p["sku"] == "TEST-001")  # stock=10, price=150

    client.post("/api/cart/items", json={"product_id": apple["id"], "quantity": 3}, headers=headers)

    checkout_payload = {
        "customer_name": "Test Customer",
        "customer_phone": "9876543210",
        "customer_email": "cust@test.com",
        "delivery_address": "House 42, Main Market Road, Sector 4",
        "landmark": "Near Hanuman Mandir",
        "pincode": "110001",
        "payment_method": "COD",
        "idempotency_key": "idem-order-001",
    }

    res1 = client.post("/api/checkout", json=checkout_payload, headers=headers)
    assert res1.status_code == 201
    order_data = res1.get_json()["data"]
    assert order_data["subtotal"] == 450.0
    assert order_data["status"] == "Pending"

    # Duplicate checkout with same idempotency_key must NOT create a second order or double-deduct stock
    res2 = client.post("/api/checkout", json=checkout_payload, headers=headers)
    assert res2.status_code == 200
    assert res2.get_json()["data"]["order_number"] == order_data["order_number"]

    with app.app_context():
        refreshed = db.session.get(Product, apple["id"])
        assert refreshed.stock_quantity == 7  # 10 - 3
        assert Order.query.count() == 1
        assert EmailOutbox.query.filter_by(event_type="order_confirmation").count() == 1

    # Admin updates product price to 200 -> historical order item price must remain 150
    client.patch(
        f"/api/admin/products/{apple['id']}",
        json={"original_price": 220, "selling_price": 200},
        headers=auth_header(admin_token),
    )
    order_detail = client.get(
        f"/api/orders/{order_data['order_number']}", headers=headers
    ).get_json()["data"]
    assert order_detail["items"][0]["unit_selling_price"] == 150.0

    # Customer cancels order -> inventory must be restored to 10
    cancel_res = client.post(
        f"/api/orders/{order_data['id']}/cancel",
        json={"reason": "Ordered by mistake"},
        headers=headers,
    )
    assert cancel_res.status_code == 200
    assert cancel_res.get_json()["data"]["status"] == "Cancelled"

    with app.app_context():
        refreshed = db.session.get(Product, apple["id"])
        assert refreshed.stock_quantity == 10
        txs = InventoryTransaction.query.filter_by(product_id=apple["id"]).all()
        assert len(txs) == 2


def test_admin_crud_reports_and_csv_export(client, admin_token):
    headers = auth_header(admin_token)

    # Create category
    cat_res = client.post(
        "/api/admin/categories",
        json={"name": "Organic Pulses", "description": "Pure dals"},
        headers=headers,
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.get_json()["data"]["id"]

    # Create product
    prod_res = client.post(
        "/api/admin/products",
        json={
            "name": "Organic Chana Dal",
            "category_id": cat_id,
            "unit": "1 kg",
            "original_price": 140,
            "selling_price": 120,
            "stock_quantity": 25,
        },
        headers=headers,
    )
    assert prod_res.status_code == 201
    prod_id = prod_res.get_json()["data"]["id"]

    # Dashboard & reports
    dash = client.get("/api/admin/dashboard", headers=headers)
    assert dash.status_code == 200
    assert "metrics" in dash.get_json()["data"]

    rep = client.get("/api/admin/reports?period=monthly", headers=headers)
    assert rep.status_code == 200

    csv_res = client.get("/api/admin/reports/export/csv?period=monthly", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.content_type
    assert b"Order Number" in csv_res.data

    # Delete product then delete category
    assert client.delete(f"/api/admin/products/{prod_id}", headers=headers).status_code == 200
    assert client.delete(f"/api/admin/categories/{cat_id}", headers=headers).status_code == 200


def test_celery_email_retry_on_smtp_failure(app):
    with app.app_context():
        ob = EmailOutbox(
            event_type="customer_welcome",
            recipient_email="retry@example.com",
            subject="Welcome",
            template_name="welcome",
            context_json={"customer_name": "Retry User"},
            status="pending",
        )
        db.session.add(ob)
        db.session.commit()
        ob_id = ob.id

        with patch("app.services.email_service.mail.send", side_effect=RuntimeError("SMTP timeout")):
            result = send_outbox_email_task.apply(args=[ob_id]).get()
            assert result["sent"] is False
            refreshed = db.session.get(EmailOutbox, ob_id)
            assert refreshed.status == "failed"
            assert refreshed.attempts >= 1
            assert "SMTP timeout" in refreshed.last_error
