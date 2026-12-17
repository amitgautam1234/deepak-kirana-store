import os
from dotenv import load_dotenv

load_dotenv()

from app import create_app
from app.tasks.celery_init import celery

flask_app = create_app(os.environ.get("FLASK_ENV", "production"))
celery_app = celery
