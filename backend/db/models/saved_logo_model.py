from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .base_model import BaseModel


class SavedLogoModel(BaseModel):
    """The logo chosen by hand for a shop: applies to every card of it."""

    __tablename__ = "saved_logos"
    __table_args__ = (UniqueConstraint("user_id", "shop"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    shop: Mapped[str] = mapped_column(String(200), nullable=False)
    logo_file: Mapped[str | None] = mapped_column(String(64), nullable=True)
    brand_domain: Mapped[str | None] = mapped_column(String(200), nullable=True)
    color: Mapped[str | None] = mapped_column(String(9), nullable=True)
