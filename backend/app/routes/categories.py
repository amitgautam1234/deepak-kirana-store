from flask import Blueprint
from app.models import Category
from app.utils.validators import error_response, success_response

categories_bp = Blueprint("categories", __name__, url_prefix="/api/categories")


@categories_bp.route("", methods=["GET"])
def list_categories():
    categories = (
        Category.query.filter_by(is_active=True)
        .order_by(Category.display_order.asc(), Category.name.asc())
        .all()
    )
    return success_response(data=[c.to_dict(include_count=True) for c in categories])


@categories_bp.route("/<string:slug_or_id>", methods=["GET"])
def get_category(slug_or_id):
    if slug_or_id.isdigit():
        cat = Category.query.filter_by(id=int(slug_or_id), is_active=True).first()
    else:
        cat = Category.query.filter_by(slug=slug_or_id, is_active=True).first()
    if not cat:
        return error_response("Category not found.", 404)
    return success_response(data=cat.to_dict(include_count=True))
