"""APScheduler bootstrap.

Only schedule triggers belong here; heavy jobs run through Dramatiq actors.
"""

from apscheduler.schedulers.background import BackgroundScheduler

scheduler = BackgroundScheduler(timezone="UTC")
