"""Dramatiq broker setup.

Celery is intentionally not used in this project.
"""

import dramatiq
from dramatiq.brokers.redis import RedisBroker

from app.core.config import settings

broker = RedisBroker(host=settings.redis_host, port=settings.redis_port, db=settings.redis_db)
dramatiq.set_broker(broker)
