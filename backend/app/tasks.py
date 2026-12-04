import structlog

from app.core.infrastructure.queue import dramatiq_broker  # noqa: F401
from app.heartbeat import heartbeat_task  # noqa: F401
from app.slices.architecture import workers as architecture_workers  # noqa: F401
from app.slices.cti import workers as cti_workers  # noqa: F401
from app.slices.scoring import workers as scoring_workers  # noqa: F401

logger = structlog.get_logger(__name__)

# Models lazy-load on first use via singleton patterns in each client.
# No eager warmup — prevents VRAM spike at worker startup.
