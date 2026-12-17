from celery import Celery, Task
from celery.schedules import crontab


celery = Celery("deepak_kirana")


def init_celery(app) -> Celery:
    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = FlaskTask
    celery.conf.update(
        broker_url=app.config.get("CELERY_BROKER_URL"),
        result_backend=app.config.get("CELERY_RESULT_BACKEND"),
        task_always_eager=app.config.get("CELERY_TASK_ALWAYS_EAGER", False),
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="Asia/Kolkata",
        enable_utc=True,
        task_soft_time_limit=60,
        task_time_limit=120,
        worker_prefetch_multiplier=1,
        task_acks_late=True,
        broker_connection_retry_on_startup=True,
        imports=(
            "app.tasks.email_tasks",
            "app.tasks.admin_tasks",
            "app.tasks.report_tasks",
            "app.tasks.maintenance_tasks",
        ),
        beat_schedule={
            "relay-pending-outbox-emails-every-2-min": {
                "task": "app.tasks.email_tasks.dispatch_pending_outbox_emails_task",
                "schedule": crontab(minute="*/2"),
            },
            "check-low-stock-every-6-hours": {
                "task": "app.tasks.admin_tasks.check_low_stock_task",
                "schedule": crontab(minute=0, hour="*/6"),
            },
            "daily-sales-summary-9pm-ist": {
                "task": "app.tasks.admin_tasks.send_daily_sales_summary_task",
                "schedule": crontab(minute=0, hour=21),
            },
            "cleanup-expired-records-daily-2am-ist": {
                "task": "app.tasks.maintenance_tasks.cleanup_expired_records_task",
                "schedule": crontab(minute=0, hour=2),
            },
            "pending-order-reminders-every-hour": {
                "task": "app.tasks.maintenance_tasks.send_scheduled_reminders_task",
                "schedule": crontab(minute=30),
            },
        },
    )
    app.extensions["celery"] = celery
    return celery
