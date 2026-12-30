from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.helpers.now import now

from .base_model import BaseModel

if TYPE_CHECKING:
    from .card_share_model import CardShareModel
    from .user_model import UserModel


class CardModel(BaseModel):
    __tablename__ = "cards"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, nullable=False)
    code: Mapped[str] = mapped_column(String, nullable=False)
    code_type: Mapped[str] = mapped_column(String, nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[Text | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    brand_domain: Mapped[str | None] = mapped_column(String(200), nullable=True)
    logo_pending: Mapped[bool] = mapped_column(
        default=False, server_default="0", nullable=False
    )
    color: Mapped[str | None] = mapped_column(String, nullable=True)
    # File name only (never a path): the image lives in Config.LOGO_DIR.
    # Keeping it out of the database keeps dumps small and restores simple.
    logo_file: Mapped[str | None] = mapped_column(String, nullable=True)
    is_favorite: Mapped[bool] = mapped_column(
        Boolean, server_default=text("FALSE"), default=False, nullable=False
    )
    holder_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    used_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP"), default=now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=text("CURRENT_TIMESTAMP"),
        server_onupdate=text("CURRENT_TIMESTAMP"),
        onupdate=now,
        default=now,
        nullable=False,
    )

    user: Mapped["UserModel"] = relationship("UserModel", back_populates="cards")
    shares: Mapped[list["CardShareModel"]] = relationship(
        "CardShareModel", back_populates="card", cascade="all, delete-orphan"
    )
