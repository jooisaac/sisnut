"""Modelos de datos: conversaciones y mensajes persistentes."""

from datetime import datetime, timezone

from sqlalchemy import (
    Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint,
)

from app.database import Base


def _now() -> datetime:
    """Marca de tiempo UTC actual para todos los registros."""
    return datetime.now(timezone.utc)


class Conversation(Base):
    """Representa a un usuario y su hilo de conversación en un sitio.

    Cada persona (cliente de web o de WhatsApp) tiene una fila aquí,
    identificada por el sitio (`tenant`) y la clave del usuario
    (`user_key`). Así un mismo visitante puede hablar en varias webs sin
    mezclar sus datos.

    `slots` es un JSON en texto con los datos que el bot ya conoce
    de esa persona (color elegido, talla, número de pedido, objetivo…).
    `active_intent` recuerda la última intención detectada para que
    las respuestas cortas de seguimiento tengan sentido.
    """

    __tablename__ = "conversations"
    __table_args__ = (
        UniqueConstraint("tenant", "user_key", name="uq_tenant_user"),
    )

    id = Column(Integer, primary_key=True)
    tenant = Column(String(64), nullable=False, default="modaviva", index=True)
    user_key = Column(String(120), nullable=False, index=True)
    active_intent = Column(String(64), nullable=True)
    slots = Column(Text, default="{}")
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)


class Message(Base):
    """Cada turno de la conversación (lo que escribe el usuario o el bot)."""

    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    sender = Column(String(16), nullable=False)  # "user" | "bot"
    text = Column(Text, nullable=False)
    intent = Column(String(64), nullable=True)   # intención detectada en ese turno
    created_at = Column(DateTime, default=_now)