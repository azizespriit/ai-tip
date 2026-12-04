"""Declarative metadata base for SQLAlchemy 2.0."""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

from .naming import NAMING_CONVENTION


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


# Import all slice models so Alembic autogenerate sees the full metadata graph.
from app.slices.architecture import models as architecture_models  # noqa: F401,E402
from app.slices.auth import models as auth_models  # noqa: F401,E402
from app.slices.chatbot import models as chatbot_models  # noqa: F401,E402
from app.slices.cti import models as cti_models  # noqa: F401,E402
from app.slices.ioc import models as ioc_models  # noqa: F401,E402
from app.slices.remediation.models import models as remediation_models  # noqa: F401,E402
from app.slices.scoring import models as scoring_models  # noqa: F401,E402
from app.slices.tickets import models as tickets_models  # noqa: F401,E402
from app.slices.shuffle import models as shuffle_models  # noqa: F401,E402
