"""
Idempotent database seed script for Deepak Kirana Store.
Creates the initial admin account, 12 grocery categories, 54 clearly-marked
demonstration grocery products, and sample promotional coupons.
All sample prices are demonstration prices and can be edited or replaced in Admin.
"""
import os
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.extensions import db
from app.models import AdminProfile, Category, Coupon, CustomerProfile, Product, User
from app.utils.validators import slugify

CATEGORIES_DATA = [
    ("Fruits", "Fresh farm-picked seasonal fruits", "https://images.unsplash.com/photo-1619566636858-adf3ef46400b?auto=format&fit=crop&w=600&q=80"),
    ("Vegetables", "Crisp daily-harvested vegetables", "https://images.unsplash.com/photo-1540420773420-3366772f4999?auto=format&fit=crop&w=600&q=80"),
    ("Dairy and Bakery", "Fresh milk, paneer, curd, bread & eggs", "https://images.unsplash.com/photo-1550583724-b2692b85b150?auto=format&fit=crop&w=600&q=80"),
    ("Atta, Rice and Dal", "Everyday staples, whole wheat flour & pulses", "https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=600&q=80"),
    ("Oil and Ghee", "Pure cooking oils, mustard oil & desi ghee", "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?auto=format&fit=crop&w=600&q=80"),
    ("Spices and Masala", "Authentic Indian spices & aromatic blends", "https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=600&q=80"),
    ("Snacks and Biscuits", "Namkeen, chips, cookies & tea-time treats", "https://images.unsplash.com/photo-1599490659213-e2b9527bd087?auto=format&fit=crop&w=600&q=80"),
    ("Cold Drinks", "Chilled soft drinks, juices & hydration", "https://images.unsplash.com/photo-1581006852262-e4307cf6283a?auto=format&fit=crop&w=600&q=80"),
    ("Personal Care", "Soaps, shampoos, oral care & skincare", "https://images.unsplash.com/photo-1556228720-195a672e8a03?auto=format&fit=crop&w=600&q=80"),
    ("Household Cleaning", "Detergents, dishwash & floor cleaners", "https://images.unsplash.com/photo-1563453392212-326f5e854473?auto=format&fit=crop&w=600&q=80"),
    ("Packaged Food", "Noodles, pasta, sauces, jams & breakfast", "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?auto=format&fit=crop&w=600&q=80"),
    ("Daily Essentials", "Tea, coffee, sugar, salt & pooja essentials", "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?auto=format&fit=crop&w=600&q=80"),
]

# (category_name, name, brand, unit, orig_price, sell_price, stock, featured, bestseller, img_url)
PRODUCTS_DATA = [
    # Fruits (5)
    ("Fruits", "Fresh Shimla Apples", "Farm Fresh", "1 kg", 180, 149, 45, True, True, "https://images.unsplash.com/photo-1560806887-1e4cd0b6cbd6?auto=format&fit=crop&w=600&q=80"),
    ("Fruits", "Robusta Bananas", "Local Farm", "1 dozen", 65, 52, 60, False, True, "https://images.unsplash.com/photo-1571771894821-ce9b6c11b08e?auto=format&fit=crop&w=600&q=80"),
    ("Fruits", "Fresh Pomegranate (Anar)", "Farm Fresh", "1 kg", 210, 179, 30, True, False, "https://images.unsplash.com/photo-1541344999736-83eca272f6fc?auto=format&fit=crop&w=600&q=80"),
    ("Fruits", "Nagpur Juicy Oranges", "Farm Fresh", "1 kg", 110, 89, 40, False, False, "https://images.unsplash.com/photo-1547514701-42782101795e?auto=format&fit=crop&w=600&q=80"),
    ("Fruits", "Fresh Seedless Green Grapes", "Farm Fresh", "500 g", 95, 78, 25, False, False, "https://images.unsplash.com/photo-1537640538966-79f369143f8f?auto=format&fit=crop&w=600&q=80"),

    # Vegetables (5)
    ("Vegetables", "Fresh Red Onions", "Mandi Direct", "1 kg", 48, 38, 120, True, True, "https://images.unsplash.com/photo-1518977956812-cd3dbadaaf31?auto=format&fit=crop&w=600&q=80"),
    ("Vegetables", "Farm Fresh Potatoes (Aloo)", "Mandi Direct", "1 kg", 36, 28, 150, False, True, "https://images.unsplash.com/photo-1518977676601-b53f82aba655?auto=format&fit=crop&w=600&q=80"),
    ("Vegetables", "Desi Hybrid Tomatoes", "Mandi Direct", "1 kg", 52, 42, 85, True, True, "https://images.unsplash.com/photo-1546094096-0df4bcaaa337?auto=format&fit=crop&w=600&q=80"),
    ("Vegetables", "Fresh Green Capsicum", "Farm Fresh", "500 g", 55, 44, 35, False, False, "https://images.unsplash.com/photo-1563565375-f3fdfdbefa83?auto=format&fit=crop&w=600&q=80"),
    ("Vegetables", "Fresh Organic Carrots", "Farm Fresh", "500 g", 45, 36, 40, False, False, "https://images.unsplash.com/photo-1598170845058-32b9d6a5da37?auto=format&fit=crop&w=600&q=80"),

    # Dairy and Bakery (5)
    ("Dairy and Bakery", "Amul Taaza Toned Fresh Milk", "Amul", "1 L", 56, 54, 70, True, True, "https://images.unsplash.com/photo-1563636619-e9143da7973b?auto=format&fit=crop&w=600&q=80"),
    ("Dairy and Bakery", "Amul Pasteurised Butter", "Amul", "500 g", 285, 269, 32, True, True, "https://images.unsplash.com/photo-1589985270826-4b7bb135bc9d?auto=format&fit=crop&w=600&q=80"),
    ("Dairy and Bakery", "Fresh Malai Paneer", "Mother Dairy", "200 g", 95, 86, 28, False, True, "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?auto=format&fit=crop&w=600&q=80"),
    ("Dairy and Bakery", "Whole Wheat Brown Bread", "Britannia", "400 g", 55, 48, 45, False, False, "https://images.unsplash.com/photo-1509440159596-0249088772ff?auto=format&fit=crop&w=600&q=80"),
    ("Dairy and Bakery", "Farm Fresh White Eggs", "Local Dairy", "12 pcs", 96, 84, 50, False, False, "https://images.unsplash.com/photo-1582722872445-44dc5f7e3c8f?auto=format&fit=crop&w=600&q=80"),

    # Atta, Rice and Dal (5)
    ("Atta, Rice and Dal", "Aashirvaad Shudh Chakki Atta", "Aashirvaad", "5 kg", 265, 239, 40, True, True, "https://images.unsplash.com/photo-1574323347407-f5e1ad6d020b?auto=format&fit=crop&w=600&q=80"),
    ("Atta, Rice and Dal", "India Gate Basmati Rice Classic", "India Gate", "5 kg", 590, 529, 25, True, True, "https://images.unsplash.com/photo-1586201375761-83865001e31c?auto=format&fit=crop&w=600&q=80"),
    ("Atta, Rice and Dal", "Tata Sampann Unpolished Toor Dal", "Tata Sampann", "1 kg", 195, 169, 55, True, False, "https://images.unsplash.com/photo-1585996962815-990b1097d9c6?auto=format&fit=crop&w=600&q=80"),
    ("Atta, Rice and Dal", "Moong Dal Yellow Split", "Tata Sampann", "1 kg", 165, 145, 48, False, False, "https://images.unsplash.com/photo-1615485290382-441e4d049cb5?auto=format&fit=crop&w=600&q=80"),
    ("Atta, Rice and Dal", "Fortune Besan Chana Flour", "Fortune", "500 g", 72, 62, 60, False, False, "https://images.unsplash.com/photo-1627485937980-221c88ac04f9?auto=format&fit=crop&w=600&q=80"),

    # Oil and Ghee (4)
    ("Oil and Ghee", "Fortune Sunlite Refined Sunflower Oil", "Fortune", "1 L", 165, 142, 65, True, True, "https://images.unsplash.com/photo-1474979266404-7eaacbcd87c5?auto=format&fit=crop&w=600&q=80"),
    ("Oil and Ghee", "Fortune Kachi Ghani Mustard Oil", "Fortune", "1 L", 178, 155, 50, False, True, "https://images.unsplash.com/photo-1620706857370-e1b9770e8bb1?auto=format&fit=crop&w=600&q=80"),
    ("Oil and Ghee", "Amul Pure Cow Desi Ghee", "Amul", "1 L", 675, 619, 18, True, True, "https://images.unsplash.com/photo-1631452180775-7c5d27d7781d?auto=format&fit=crop&w=600&q=80"),
    ("Oil and Ghee", "Saffola Gold Blended Cooking Oil", "Saffola", "1 L", 199, 174, 30, False, False, "https://images.unsplash.com/photo-1596560548464-f010549b84d7?auto=format&fit=crop&w=600&q=80"),

    # Spices and Masala (5)
    ("Spices and Masala", "MDH Garam Masala Blend", "MDH", "100 g", 92, 82, 75, False, True, "https://images.unsplash.com/photo-1596040033229-a9821ebd058d?auto=format&fit=crop&w=600&q=80"),
    ("Spices and Masala", "Everest Kashmiri Lal Mirch Powder", "Everest", "100 g", 110, 96, 60, True, False, "https://images.unsplash.com/photo-1599909533681-74dc953d2911?auto=format&fit=crop&w=600&q=80"),
    ("Spices and Masala", "Tata Sampann Turmeric Powder (Haldi)", "Tata Sampann", "200 g", 78, 66, 80, False, True, "https://images.unsplash.com/photo-1615485500704-8e990f9900f7?auto=format&fit=crop&w=600&q=80"),
    ("Spices and Masala", "Whole Cumin Seeds (Jeera)", "Deepak Select", "200 g", 145, 125, 35, False, False, "https://images.unsplash.com/photo-1532336414038-cf19250c5757?auto=format&fit=crop&w=600&q=80"),
    ("Spices and Masala", "Everest Pav Bhaji Masala", "Everest", "100 g", 88, 79, 55, False, False, "https://images.unsplash.com/photo-1509358271058-acd22cc93898?auto=format&fit=crop&w=600&q=80"),

    # Snacks and Biscuits (5)
    ("Snacks and Biscuits", "Haldiram's Aloo Bhujia Namkeen", "Haldiram's", "400 g", 115, 99, 65, True, True, "https://images.unsplash.com/photo-1599490659213-e2b9527bd087?auto=format&fit=crop&w=600&q=80"),
    ("Snacks and Biscuits", "Parle-G Original Gluco Biscuits", "Parle", "800 g", 95, 85, 90, False, True, "https://images.unsplash.com/photo-1558961363-fa8fdf82db35?auto=format&fit=crop&w=600&q=80"),
    ("Snacks and Biscuits", "Britannia Good Day Cashew Cookies", "Britannia", "200 g", 45, 39, 75, False, False, "https://images.unsplash.com/photo-1499636136210-6f4ee915583e?auto=format&fit=crop&w=600&q=80"),
    ("Snacks and Biscuits", "Lay's India's Magic Masala Chips", "Lay's", "90 g", 40, 36, 80, False, True, "https://images.unsplash.com/photo-1566478989037-eec170784d0b?auto=format&fit=crop&w=600&q=80"),
    ("Snacks and Biscuits", "Roasted Salted Peanuts", "Haldiram's", "200 g", 65, 55, 45, False, False, "https://images.unsplash.com/photo-1567892737950-30c4db37cd89?auto=format&fit=crop&w=600&q=80"),

    # Cold Drinks (4)
    ("Cold Drinks", "Coca-Cola Original Taste", "Coca-Cola", "1.25 L", 75, 68, 60, False, True, "https://images.unsplash.com/photo-1554866585-cd94860890b7?auto=format&fit=crop&w=600&q=80"),
    ("Cold Drinks", "Real Fruit Power Mixed Fruit Juice", "Dabur Real", "1 L", 130, 112, 42, True, False, "https://images.unsplash.com/photo-1600271886742-f049cd451bba?auto=format&fit=crop&w=600&q=80"),
    ("Cold Drinks", "Sprite Lemon-Lime Refreshing Drink", "Sprite", "750 ml", 45, 40, 75, False, False, "https://images.unsplash.com/photo-1625772299848-391b6a87d7b3?auto=format&fit=crop&w=600&q=80"),
    ("Cold Drinks", "Maaza Mango Drink", "Maaza", "1.2 L", 75, 66, 55, False, True, "https://images.unsplash.com/photo-1546173159-315724a31696?auto=format&fit=crop&w=600&q=80"),

    # Personal Care (4)
    ("Personal Care", "Dettol Original Germ Protection Soap (Pack of 4)", "Dettol", "4 x 125 g", 240, 209, 38, True, False, "https://images.unsplash.com/photo-1600857062241-98e5dba7f214?auto=format&fit=crop&w=600&q=80"),
    ("Personal Care", "Colgate Strong Teeth Toothpaste", "Colgate", "200 g", 135, 118, 65, False, True, "https://images.unsplash.com/photo-1559591937-e68fb33015f4?auto=format&fit=crop&w=600&q=80"),
    ("Personal Care", "Dove Intense Repair Shampoo", "Dove", "340 ml", 349, 289, 22, False, False, "https://images.unsplash.com/photo-1535585209827-a15fcdbc4c2d?auto=format&fit=crop&w=600&q=80"),
    ("Personal Care", "Parachute Pure Coconut Hair Oil", "Parachute", "300 ml", 155, 138, 45, False, False, "https://images.unsplash.com/photo-1526947425960-945c6e72858f?auto=format&fit=crop&w=600&q=80"),

    # Household Cleaning (4)
    ("Household Cleaning", "Surf Excel Quick Wash Detergent Powder", "Surf Excel", "1 kg", 230, 199, 44, True, True, "https://images.unsplash.com/photo-1582735689369-4fe89db7114c?auto=format&fit=crop&w=600&q=80"),
    ("Household Cleaning", "Vim Dishwash Gel Lemon", "Vim", "750 ml", 195, 165, 50, False, True, "https://images.unsplash.com/photo-1585421514284-efb74c2b69ba?auto=format&fit=crop&w=600&q=80"),
    ("Household Cleaning", "Lizol Disinfectant Surface Cleaner Citrus", "Lizol", "1 L", 215, 185, 36, False, False, "https://images.unsplash.com/photo-1563453392212-326f5e854473?auto=format&fit=crop&w=600&q=80"),
    ("Household Cleaning", "Harpic Powerplus Toilet Cleaner", "Harpic", "1 L", 210, 182, 40, False, False, "https://images.unsplash.com/photo-1584820927498-cfe5211fd8bf?auto=format&fit=crop&w=600&q=80"),

    # Packaged Food (4)
    ("Packaged Food", "Maggi 2-Minute Masala Noodles (Pack of 6)", "Maggi", "420 g", 84, 78, 85, True, True, "https://images.unsplash.com/photo-1612929633738-8fe44f7ec841?auto=format&fit=crop&w=600&q=80"),
    ("Packaged Food", "Kissan Fresh Tomato Ketchup", "Kissan", "900 g", 145, 124, 48, False, False, "https://images.unsplash.com/photo-1472476443507-c7a5948772fc?auto=format&fit=crop&w=600&q=80"),
    ("Packaged Food", "Quaker Rolled Oats Breakfast Pack", "Quaker", "1 kg", 199, 169, 32, False, False, "https://images.unsplash.com/photo-1517673132405-a56a62b18caf?auto=format&fit=crop&w=600&q=80"),
    ("Packaged Food", "Dabur Pure Honey Squeezy Bottle", "Dabur", "500 g", 245, 215, 26, False, False, "https://images.unsplash.com/photo-1587049352846-4a222e784d38?auto=format&fit=crop&w=600&q=80"),

    # Daily Essentials (4)
    ("Daily Essentials", "Tata Tea Gold Leaf Tea", "Tata Tea", "500 g", 295, 265, 52, True, True, "https://images.unsplash.com/photo-1564890369478-c89ca6d9cde9?auto=format&fit=crop&w=600&q=80"),
    ("Daily Essentials", "Nescafe Classic Instant Coffee Jar", "Nescafe", "90 g", 340, 299, 28, False, False, "https://images.unsplash.com/photo-1514432324607-a09d9b4aefdd?auto=format&fit=crop&w=600&q=80"),
    ("Daily Essentials", "Tata Iodised Crystal Salt", "Tata Salt", "1 kg", 28, 26, 110, False, True, "https://images.unsplash.com/photo-1518110925495-5fe2fda0442c?auto=format&fit=crop&w=600&q=80"),
    ("Daily Essentials", "Madhur Pure Hygienic Sugar", "Madhur", "1 kg", 58, 52, 8, False, False, "https://images.unsplash.com/photo-1581441363689-1f3c3c414635?auto=format&fit=crop&w=600&q=80"),
]

COUPONS_DATA = [
    ("WELCOME10", "10% off on your first order (up to Rs. 100)", "percent", 10, 199, 100),
    ("FRESH50", "Flat Rs. 50 off on orders above Rs. 399", "flat", 50, 399, None),
    ("KIRANA100", "Flat Rs. 100 off on monthly grocery basket above Rs. 999", "flat", 100, 999, None),
]


def seed_all():
    app = create_app(os.environ.get("FLASK_ENV", "development"))
    with app.app_context():
        db.create_all()

        # 1. Admin user
        admin_email = os.environ.get("ADMIN_EMAIL", "admin@deepakkirana.store").strip().lower()
        admin_password = os.environ.get("ADMIN_PASSWORD", "DeepakAdmin@123")
        admin = User.query.filter_by(email=admin_email).first()
        if not admin:
            admin = User(
                name="Deepak Kumar",
                email=admin_email,
                phone="+91 98765 43210",
                role="admin",
                is_active=True,
            )
            admin.set_password(admin_password)
            db.session.add(admin)
            db.session.flush()
            db.session.add(
                AdminProfile(
                    user_id=admin.id,
                    title="Store Owner & Founder",
                    store_name="Deepak Kirana Store",
                    notify_email=admin_email,
                    notify_low_stock=True,
                )
            )

        # 2. Demo customer
        demo_cust_email = "customer@deepakkirana.store"
        if not User.query.filter_by(email=demo_cust_email).first():
            cust = User(
                name="Rahul Sharma",
                email=demo_cust_email,
                phone="9876543211",
                role="customer",
                is_active=True,
            )
            cust.set_password("Customer@123")
            db.session.add(cust)
            db.session.flush()
            db.session.add(CustomerProfile(user_id=cust.id))

        # 3. Categories
        cat_map = {}
        for idx, (name, desc, img_url) in enumerate(CATEGORIES_DATA, start=1):
            slug = slugify(name)
            cat = Category.query.filter_by(slug=slug).first()
            if not cat:
                cat = Category(
                    name=name,
                    slug=slug,
                    description=desc,
                    image_url=img_url,
                    is_active=True,
                    display_order=idx,
                )
                db.session.add(cat)
                db.session.flush()
            cat_map[name] = cat

        # 4. Products (54 realistic demo products)
        created_products = 0
        for idx, item in enumerate(PRODUCTS_DATA, start=1):
            cat_name, name, brand, unit, orig_p, sell_p, stock, featured, bestseller, img_url = item
            slug = slugify(f"{name}-{unit}")
            sku = f"DKS-{idx:04d}"
            if Product.query.filter_by(sku=sku).first():
                continue
            prod = Product(
                category_id=cat_map[cat_name].id,
                name=name,
                slug=slug,
                sku=sku,
                brand=brand,
                description=f"{name} ({unit}) by {brand}. Freshly stocked at Deepak Kirana Store. (Demo catalog item — sample price)",
                unit=unit,
                original_price=Decimal(str(orig_p)),
                selling_price=Decimal(str(sell_p)),
                stock_quantity=stock,
                low_stock_threshold=10,
                is_available=True,
                is_featured=featured,
                is_bestseller=bestseller,
                is_demo=True,
                image_url=img_url,
            )
            db.session.add(prod)
            created_products += 1

        # 5. Coupons
        for code, desc, dtype, dval, min_amt, max_disc in COUPONS_DATA:
            if not Coupon.query.filter_by(code=code).first():
                db.session.add(
                    Coupon(
                        code=code,
                        description=desc,
                        discount_type=dtype,
                        discount_value=Decimal(str(dval)),
                        min_order_amount=Decimal(str(min_amt)),
                        max_discount_amount=Decimal(str(max_disc)) if max_disc is not None else None,
                        is_active=True,
                    )
                )

        db.session.commit()
        print(
            f"Seed complete: {len(cat_map)} categories, {Product.query.count()} total products "
            f"({created_products} newly added), {Coupon.query.count()} coupons."
        )


if __name__ == "__main__":
    seed_all()
