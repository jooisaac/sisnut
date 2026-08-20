"""Integración con WhatsApp usando Twilio.

Twilio es la vía más sencilla para usar WhatsApp: tu número manda los
mensajes entrantes a un webhook HTTPS y el bot responde con un XML
(TwiML) que Twilio entrega al usuario.

Modos de montarlo:
  * Desarrollo local: usa un túnel (ngrok) apuntando al webhook.
  * Producción: despliega en un servidor con HTTPS (Render, Railway,
    Fly.io, VPS con Caddy...) y registras esa URL en Twilio.
"""

import xml.sax.saxutils as sax

import config


def parsear_webhook(form):
    """Extrae número y texto del payload que Twilio envía por POST.

    Twilio manda el formulario con campos: From, To, Body, WaId...
    """
    numero = form.get("From", "")
    cuerpo = form.get("Body", "").strip()
    return numero, cuerpo


def twiml_respuesta(texto: str) -> str:
    """Genera el XML TwiML que hace que Twilio entregue nuestro mensaje."""
    texto_xml = sax.escape(texto)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f"<Response><Message>{texto_xml}</Message></Response>"
    )


def enviar_whatsapp(numero: str, texto: str) -> bool:
    """Envía un WhatsApp de forma proactiva (alerta/aviso). Requiere la
    librería twilio instalada y credenciales configuradas."""
    if not (config.TWILIO_ACCOUNT_SID and config.TWILIO_AUTH_TOKEN):
        return False
    try:
        from twilio.rest import Client

        if not numero.startswith("whatsapp:"):
            numero = "whatsapp:" + numero
        client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
        client.messages.create(
            from_=config.TWILIO_WHATSAPP_FROM,
            to=numero,
            body=texto,
        )
        return True
    except Exception:
        return False