# Author: nauseatt
"""
SQLAlchemy ORM models for Hidden Chat Bot.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for all ORM models."""


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    last_name: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    lang: Mapped[str] = mapped_column(String(4), default="fa")

    share_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)

    is_admin: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_owner: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    ban_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    welcome_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    referred_by: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True, index=True)
    referral_points: Mapped[int] = mapped_column(Integer, default=0)

    messages_received: Mapped[int] = mapped_column(Integer, default=0)
    messages_sent: Mapped[int] = mapped_column(Integer, default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    last_active: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    messages_to: Mapped[list["AnonMessage"]] = relationship(
        "AnonMessage", foreign_keys="AnonMessage.recipient_id", back_populates="recipient"
    )
    messages_from: Mapped[list["AnonMessage"]] = relationship(
        "AnonMessage", foreign_keys="AnonMessage.sender_id", back_populates="sender"
    )


class AnonMessage(Base):
    """A single anonymous message routed through the bot."""

    __tablename__ = "anon_messages"
    __table_args__ = (
        Index(
            "ix_anon_messages_recipient_lookup",
            "recipient_id",
            "recipient_chat_message_id",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    recipient_id: Mapped[int] = mapped_column(ForeignKey("users.tg_id"), index=True)
    recipient_chat_message_id: Mapped[int] = mapped_column(BigInteger)
    reply_to_id: Mapped[Optional[int]] = mapped_column(ForeignKey("anon_messages.id"), nullable=True)

    is_flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    seen_notified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    sender: Mapped["User"] = relationship(
        "User", foreign_keys=[sender_id], back_populates="messages_from"
    )
    recipient: Mapped["User"] = relationship(
        "User", foreign_keys=[recipient_id], back_populates="messages_to"
    )


class BlockedUser(Base):
    __tablename__ = "blocked_users"
    __table_args__ = (
        UniqueConstraint("owner_id", "blocked_id", name="uq_block"),
        Index("ix_blocked_owner_lookup", "owner_id", "blocked_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(BigInteger, index=True)
    blocked_id: Mapped[int] = mapped_column(BigInteger, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class SponsorChannel(Base):
    """Channels / groups the user MUST join before using the bot."""

    __tablename__ = "sponsor_channels"
    __table_args__ = (Index("ix_sponsor_channels_active", "is_active"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_identifier: Mapped[str] = mapped_column(String(128), unique=True)
    title: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    invite_link: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    promo_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class BotSetting(Base):
    __tablename__ = "bot_settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(Text)
