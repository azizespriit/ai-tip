"""Dramatiq actors for remediation slice.

No Celery usage allowed in this project.
"""

import dramatiq

@dramatiq.actor
def placeholder_actor() -> None:
    return None
