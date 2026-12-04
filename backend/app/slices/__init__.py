"""Vertical slices package."""

from app.slices.architecture.router import router as architecture_router
from app.slices.auth.routers.router import router as auth_router
from app.slices.chatbot.router import router as chatbot_router
from app.slices.cti.router import router as cti_router
from app.slices.ioc.router import router as ioc_router
from app.slices.notification.router import router as notification_router
from app.slices.remediation.routers.router import router as remediation_router
from app.slices.scoring.router import router as scoring_router
from app.slices.shuffle.router import router as shuffle_router
from app.slices.tickets.router import router as tickets_router

SLICE_ROUTERS = [
    auth_router,
    architecture_router,
    chatbot_router,
    cti_router,
    ioc_router,
    notification_router,
    scoring_router,
    remediation_router,
    shuffle_router,
    tickets_router,
]
