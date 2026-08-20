"""Capa de persistencia: guarda conversaciones y mensajes en la BD."""

import json

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Conversation, Message


def obtener_conversacion(tenant: str, user_key: str) -> Conversation:
    """Devuelve (creando si falta) la conversación de un usuario en un sitio."""
    with SessionLocal() as sesion:
        conv = sesion.scalar(
            select(Conversation).where(
                Conversation.tenant == tenant,
                Conversation.user_key == user_key,
            )
        )
        if conv is None:
            conv = Conversation(tenant=tenant, user_key=user_key)
            sesion.add(conv)
            sesion.commit()
            sesion.refresh(conv)
        return conv


def leer_slots(conv: Conversation) -> dict:
    """Lee el JSON de slots del registro o devuelve un dict vacío."""
    try:
        return json.loads(conv.slots or "{}")
    except json.JSONDecodeError:
        return {}


def guardar_slots(conv: Conversation, slots: dict) -> None:
    """Guarda los slots y la intención activa del usuario."""
    with SessionLocal() as sesion:
        fila = sesion.get(Conversation, conv.id)
        fila.slots = json.dumps(slots, ensure_ascii=False)
        sesion.commit()


def guardar_intencion_activa(conv: Conversation, intento: str | None) -> None:
    """Recuerda el intent_ en curso para interpretar la siguiente respuesta."""
    with SessionLocal() as sesion:
        fila = sesion.get(Conversation, conv.id)
        fila.active_intent = intento
        sesion.commit()


def guardar_mensaje(conv: Conversation, sender: str, texto: str, intento: str | None = None) -> Message:
    """Registra un turno en el historial."""
    with SessionLocal() as sesion:
        fila = Message(
            conversation_id=conv.id,
            sender=sender,
            text=texto,
            intent=intento,
        )
        sesion.add(fila)
        sesion.commit()
        return fila


def historial(conv: Conversation, limite: int = 30):
    """Últimos turnos de una conversación, ordenados de más antiguo a más nuevo."""
    with SessionLocal() as sesion:
        filas = sesion.scalars(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.id.desc())
            .limit(limite)
        ).all()
        return [{"sender": m.sender, "text": m.text, "intent": m.intent} for m in reversed(filas)]