import csv
import io
from datetime import datetime, timedelta, timezone
from app.models import Order
from app.tasks.celery_init import celery


@celery.task(
    name="app.tasks.report_tasks.generate_sales_csv_report_task",
    soft_time_limit=60,
    time_limit=120,
)
def generate_sales_csv_report_task(days: int = 30) -> str:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    orders = (
        Order.query.filter(Order.created_at >= since)
        .order_by(Order.created_at.desc())
        .all()
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Order Number",
            "Date (UTC)",
            "Customer Name",
            "Phone",
            "Status",
            "Payment Method",
            "Payment Status",
            "Subtotal",
            "Discount",
            "Delivery Charge",
            "Total Amount",
        ]
    )
    for o in orders:
        writer.writerow(
            [
                o.order_number,
                o.created_at.strftime("%Y-%m-%d %H:%M:%S") if o.created_at else "",
                o.customer_name,
                o.customer_phone,
                o.status,
                o.payment_method,
                o.payment_status,
                f"{float(o.subtotal):.2f}",
                f"{float(o.discount_amount):.2f}",
                f"{float(o.delivery_charge):.2f}",
                f"{float(o.total_amount):.2f}",
            ]
        )
    return output.getvalue()
