from app.extensions import db
from app.models.base import TimestampMixin


class Cart(TimestampMixin, db.Model):
    __tablename__ = "carts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=True, index=True
    )
    session_id = db.Column(db.String(120), unique=True, nullable=True, index=True)
    coupon_code = db.Column(db.String(40), nullable=True)

    user = db.relationship("User", back_populates="cart")
    items = db.relationship(
        "CartItem", back_populates="cart", cascade="all, delete-orphan", order_by="CartItem.id"
    )


class CartItem(TimestampMixin, db.Model):
    __tablename__ = "cart_items"
    __table_args__ = (
        db.UniqueConstraint("cart_id", "product_id", name="uq_cart_product"),
    )

    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(
        db.Integer, db.ForeignKey("carts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id = db.Column(
        db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quantity = db.Column(db.Integer, nullable=False, default=1)

    cart = db.relationship("Cart", back_populates="items")
    product = db.relationship("Product")

    def to_dict(self):
        prod = self.product
        selling = float(prod.selling_price) if prod else 0.0
        original = float(prod.original_price) if prod else 0.0
        return {
            "id": self.id,
            "product_id": self.product_id,
            "quantity": self.quantity,
            "line_total": round(selling * self.quantity, 2),
            "line_savings": round(max(original - selling, 0.0) * self.quantity, 2),
            "product": prod.to_dict() if prod else None,
        }
