from flask import Blueprint, request
from sqlalchemy import or_
from app.models import Category, Product
from app.utils.validators import error_response, success_response

products_bp = Blueprint("products", __name__, url_prefix="/api/products")


@products_bp.route("", methods=["GET"])
def list_products():
    q = (request.args.get("q") or request.args.get("search") or "").strip()
    category_slug = (request.args.get("category") or "").strip()
    category_id = request.args.get("category_id", type=int)
    sort_by = (request.args.get("sort") or "popular").strip()
    featured = request.args.get("featured")
    bestseller = request.args.get("bestseller")
    on_offer = request.args.get("on_offer")
    in_stock_only = request.args.get("in_stock")
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 16, type=int), 1), 100)

    query = Product.query.join(Category, Product.category_id == Category.id).filter(
        Category.is_active.is_(True),
        Product.is_available.is_(True),
    )

    if q:
        like_pattern = f"%{q}%"
        query = query.filter(
            or_(
                Product.name.ilike(like_pattern),
                Product.description.ilike(like_pattern),
                Product.brand.ilike(like_pattern),
                Category.name.ilike(like_pattern),
            )
        )

    if category_id:
        query = query.filter(Product.category_id == category_id)
    elif category_slug:
        query = query.filter(Category.slug == category_slug)

    if featured in ("1", "true", "yes"):
        query = query.filter(Product.is_featured.is_(True))
    if bestseller in ("1", "true", "yes"):
        query = query.filter(Product.is_bestseller.is_(True))
    if on_offer in ("1", "true", "yes"):
        query = query.filter(Product.selling_price < Product.original_price)
    if in_stock_only in ("1", "true", "yes"):
        query = query.filter(Product.stock_quantity > 0)

    if sort_by == "price_asc":
        query = query.order_by(Product.selling_price.asc(), Product.id.asc())
    elif sort_by == "price_desc":
        query = query.order_by(Product.selling_price.desc(), Product.id.asc())
    elif sort_by == "discount":
        query = query.order_by((Product.original_price - Product.selling_price).desc())
    elif sort_by == "newest":
        query = query.order_by(Product.created_at.desc())
    else:
        query = query.order_by(Product.is_bestseller.desc(), Product.is_featured.desc(), Product.id.asc())

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return success_response(
        data=[p.to_dict() for p in pagination.items],
        meta={
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev,
        },
    )


@products_bp.route("/<string:slug_or_id>", methods=["GET"])
def get_product(slug_or_id):
    if slug_or_id.isdigit():
        prod = Product.query.filter_by(id=int(slug_or_id)).first()
    else:
        prod = Product.query.filter_by(slug=slug_or_id).first()
    if not prod:
        return error_response("Product not found.", 404)

    related = (
        Product.query.filter(
            Product.category_id == prod.category_id,
            Product.id != prod.id,
            Product.is_available.is_(True),
        )
        .limit(4)
        .all()
    )
    data = prod.to_dict()
    data["related_products"] = [r.to_dict() for r in related]
    return success_response(data=data)
