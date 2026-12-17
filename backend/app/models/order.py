from app.extensions import db
from app.models.base import TimestampMixin

ORDER_STATUSES = [
    "Pending",
    "Confirmed",
    "Preparing",
    "Out for Delivery",
    "Delivered",
    "Cancelled",
]

ALLOWED_STATUS_TRANSITIONS = {
    "Pending": ["Confirmed", "Cancelled"],
    "Confirmed": ["Preparing", "Cancelled"],
    "Preparing": ["Out for Delivery", "Cancelled"],
    "Out for Delivery": ["Delivered", "Cancelled"],
    "Delivered": [],
    "Cancelled": [],
}

CUSTOMER_CANCELLABLE_STATUSES = {"Pending", "Confirmed"}


class Address(TimestampMixin, db.Model):
    __tablename__ = "addresses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label = db.Column(db.String(50), nullable=False, default="Home")
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    address_line = db.Column(db.Text, nullable=False)
    landmark = db.Column(db.String(200), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    state = db.Column(db.String(100), nullable=True)
    pincode = db.Column(db.String(12), nullable=False)
    is_default = db.Column(db.Boolean, nullable=False, default=False)

    user = db.relationship("User", back_populates="addresses")

    def to_dict(self):
        return {
            "id": self.id,
            "label": self.label,
            "full_name": self.full_name,
            "phone": self.phone,
            "address_line": self.address_line,
            "landmark": self.landmark,
            "city": self.city,
            "state": self.state,
            "pincode": self.pincode,
            "is_default": self.is_default,
        }


class Order(TimestampMixin, db.Model):
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(40), unique=True, nullable=False, index=True)
    idempotency_key = db.Column(db.String(120), unique=True, nullable=True, index=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    customer_name = db.Column(db.String(120), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=False, index=True)
    customer_email = db.Column(db.String(255), nullable=True)
    delivery_address = db.Column(db.Text, nullable=False)
    landmark = db.Column(db.String(200), nullable=True)
    pincode = db.Column(db.String(12), nullable=False)
    delivery_instructions = db.Column(db.Text, nullable=True)

    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    discount_amount = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    delivery_charge = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    coupon_code = db.Column(db.String(40), nullable=True)

    payment_method = db.Column(db.String(40), nullable=False, default="COD")
    payment_status = db.Column(db.String(30), nullable=False, default="Pending")

    cancel_reason = db.Column(db.Text, nullable=True)
    cancelled_at = db.Column(db.DateTime(timezone=True), nullable=True)
    delivered_at = db.Column(db.DateTime(timezone=True), nullable=True)

    user = db.relationship("User", back_populates="orders")
    items = db.relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan", order_by="OrderItem.id"
    )
    payments = db.relationship(
        "Payment", back_populates="order", cascade="all, delete-orphan"
    )

    def to_dict(self, include_items=True):
        data = {
            "id": self.id,
            "order_number": self.order_number,
            "user_id": self.user_id,
            "customer_name": self.customer_name,
            "customer_phone": self.customer_phone,
            "customer_email": self.customer_email,
            "delivery_address": self.delivery_address,
            "landmark": self.landmark,
            "pincode": self.pincode,
            "delivery_instructions": self.delivery_instructions,
            "status": self.status,
            "subtotal": float(self.subtotal),
            "discount_amount": float(self.discount_amount),
            "delivery_charge": float(self.delivery_charge),
            "total_amount": float(self.total_amount),
            "coupon_code": self.coupon_code,
            "payment_method": self.payment_method,
            "payment_status": self.payment_status,
            "cancel_reason": self.cancel_reason,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "delivered_at": self.delivered_at.isoformat() if self.delivered_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "can_customer_cancel": self.status in CUSTOMER_CANCELLABLE_STATUSES,
            "allowed_next_statuses": ALLOWED_STATUS_TRANSITIONS.get(self.status, []),
            "item_count": sum(item.quantity for item in self.items),
        }
        if include_items:
            data["items"] = [item.to_dict() for item in self.items]
        return data


class OrderItem(TimestampMixin, db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id", ondelete="SET NULL"), nullable=True, index=True
    )
    product_name = db.Column(db.String(200), nullable=False)
    product_sku = db.Column(db.String(64), nullable=True)
    unit = db.Column(db.String(50), nullable=False)
    product_image_url = db.Column(db.String(500), nullable=True)
    unit_original_price = db.Column(db.Numeric(10, 2), nullable=False)
    unit_selling_price = db.Column(db.Numeric(10, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    line_total = db.Column(db.Numeric(10, 2), nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product")

    def to_dict(self):
        return {
            "id": self.id,
            "product_id": self.product_id,
            "product_name": self.product_name,
            "product_sku": self.product_sku,
            "unit": self.unit,
            "product_image_url": self.product_image_url,
            "unit_original_price": float(self.unit_original_price),
            "unit_selling_price": float(self.unit_selling_price),
            "quantity": self.quantity,
            "line_total": float(self.line_total),
        }


class Payment(TimestampMixin, db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(
        db.Integer, db.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider = db.Column(db.String(50), nullable=False, default="offline_cod")
    method = db.Column(db.String(40), nullable=False, default="COD")
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    transaction_reference = db.Column(db.String(120), unique=True, nullable=True)
    raw_payload = db.Column(db.JSON, nullable=True)

    order = db.relationship("Order", back_populates="payments")

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "provider": self.provider,
            "method": self.method,
            "amount": float(self.amount),
            "status": self.status,
            "transaction_reference": self.transaction_reference,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
