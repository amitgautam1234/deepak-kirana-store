from decimal import Decimal
import pytest
from app import create_app
from app.extensions import db
from app.models import AdminProfile, Category, Coupon, CustomerProfile, Product, User


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
        _seed_test_fixtures()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def _seed_test_fixtures():
    admin = User(name="Deepak Admin", email="admin@test.com", phone="9999999999", role="admin")
    admin.set_password("AdminPass123!")
    db.session.add(admin)
    db.session.flush()
    db.session.add(AdminProfile(user_id=admin.id, notify_email="admin@test.com"))

    customer = User(name="Test Customer", email="cust@test.com", phone="9876543210", role="customer")
    customer.set_password("CustPass123!")
    db.session.add(customer)
    db.session.flush()
    db.session.add(CustomerProfile(user_id=customer.id))

    cat = Category(name="Fruits", slug="fruits", description="Fresh fruits", is_active=True)
    db.session.add(cat)
    db.session.flush()

    p1 = Product(
        category_id=cat.id,
        name="Shimla Apples",
        slug="shimla-apples",
        sku="TEST-001",
        brand="Farm",
        unit="1 kg",
        original_price=Decimal("180.00"),
        selling_price=Decimal("150.00"),
        stock_quantity=10,
        low_stock_threshold=3,
        is_available=True,
        is_featured=True,
        is_bestseller=True,
    )
    p2 = Product(
        category_id=cat.id,
        name="Bananas",
        slug="bananas",
        sku="TEST-002",
        brand="Farm",
        unit="1 dozen",
        original_price=Decimal("60.00"),
        selling_price=Decimal("50.00"),
        stock_quantity=2,
        low_stock_threshold=5,
        is_available=True,
    )
    db.session.add_all([p1, p2])

    coupon = Coupon(
        code="SAVE10",
        description="10% off",
        discount_type="percent",
        discount_value=Decimal("10"),
        min_order_amount=Decimal("100"),
        max_discount_amount=Decimal("50"),
        is_active=True,
    )
    db.session.add(coupon)
    db.session.commit()


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def customer_token(client):
    res = client.post(
        "/api/auth/login",
        json={"email": "cust@test.com", "password": "CustPass123!"},
    )
    return res.get_json()["data"]["access_token"]


@pytest.fixture
def admin_token(client):
    res = client.post(
        "/api/auth/admin/login",
        json={"email": "admin@test.com", "password": "AdminPass123!"},
    )
    return res.get_json()["data"]["access_token"]
