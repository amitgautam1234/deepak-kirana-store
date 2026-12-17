from werkzeug.security import check_password_hash, generate_password_hash
from app.extensions import db
from app.models.base import TimestampMixin


class User(TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer", index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    reset_token_hash = db.Column(db.String(255), nullable=True, index=True)
    reset_token_expires_at = db.Column(db.DateTime(timezone=True), nullable=True)

    customer_profile = db.relationship(
        "CustomerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    admin_profile = db.relationship(
        "AdminProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    addresses = db.relationship(
        "Address", back_populates="user", cascade="all, delete-orphan", lazy="dynamic"
    )
    orders = db.relationship("Order", back_populates="user", lazy="dynamic")
    cart = db.relationship(
        "Cart", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    notifications = db.relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan", lazy="dynamic"
    )

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password, method="pbkdf2:sha256:260000")

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class CustomerProfile(TimestampMixin, db.Model):
    __tablename__ = "customer_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    total_orders = db.Column(db.Integer, nullable=False, default=0)
    total_spent = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    loyalty_points = db.Column(db.Integer, nullable=False, default=0)
    notes = db.Column(db.Text, nullable=True)

    user = db.relationship("User", back_populates="customer_profile")

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "total_orders": self.total_orders,
            "total_spent": float(self.total_spent or 0),
            "loyalty_points": self.loyalty_points,
            "notes": self.notes,
        }


class AdminProfile(TimestampMixin, db.Model):
    __tablename__ = "admin_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    title = db.Column(db.String(100), nullable=False, default="Store Owner")
    store_name = db.Column(db.String(150), nullable=False, default="Deepak Kirana Store")
    notify_email = db.Column(db.String(255), nullable=True)
    notify_low_stock = db.Column(db.Boolean, nullable=False, default=True)

    user = db.relationship("User", back_populates="admin_profile")

    def to_dict(self):
        return {
            "user_id": self.user_id,
            "title": self.title,
            "store_name": self.store_name,
            "notify_email": self.notify_email,
            "notify_low_stock": self.notify_low_stock,
        }
