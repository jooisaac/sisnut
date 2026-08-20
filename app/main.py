"""API HTTP: expone el bot a la web y a WhatsApp.

Endpoints:
  GET  /                 -> estado del servicio
  POST /web/message      -> chat para tu sitio web (JSON; campo `tenant` = sitio)
  POST /web/session      -> reinicia el estado de un usuario
  GET  /sites            -> lista de sitios configurados (sin secretos)
  POST /whatsapp/webhook -> webhook de Twilio (WhatsApp)
"""

from fastapi import FastAPI, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse

from app import bot, repo
from app.database import Base, engine
from app.integrations import whatsapp
from app.tenants import DEFAULT_TENANT, TENANTS, obtener_tenant, secret_tenant
from config import CORS_ORIGINS, WEBHOOK_SECRET

# Crea las tablas en la base de datos (SQLite) al arrancar.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Chatbot conversacional",
    description="Bot en español para web y WhatsApp, multi-sitio. Sin menús, con diálogo natural.",
    version="1.1.0",
)

# Permite que el widget (alojado en tu web/WordPress u otro dominio) pueda
# llamar a esta API desde el navegador. Configura CORS_ORIGINS en .env.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["POST"],
    allow_headers=["Content-Type"],
)


@app.get("/", response_class=HTMLResponse)
def health():
    return "<h1>Chatbot activo y escuchando.</h1><p>Usa POST /web/message o /whatsapp/webhook.</p>"


@app.get("/sites", response_class=JSONResponse)
def lista_sitios():
    """Nombres de los sitios configurados (no expone secretos)."""
    return {"sites": sorted(TENANTS)}


# ----------------------------------------------------------------------
# Chat para sitios web (viaja en JSON)
# ----------------------------------------------------------------------

def _validar_sitio(secret: str, tenant: str):
    """Comprueba que el sitio exista y que la clave sea la correcta."""
    config_tenant = obtener_tenant(tenant)
    if config_tenant is None:
        return {"error": "Sitio no configurado"}
    if secret != secret_tenant(tenant):
        return {"error": "Clave secreta incorrecta"}
    return None


@app.post("/web/message", response_class=JSONResponse)
def web_message(
    secret: str = Form(...),
    tenant: str = Form(DEFAULT_TENANT),
    user_key: str = Form(...),
    text: str = Form(...),
):
    """Recibe el mensaje de un visitante de la web y devuelve la respuesta.

    `tenant` identifica el sitio (p. ej. "modaviva" o "jorgetupayachi") y
    `secret` valida que quien llama es ese sitio, no un extraño.
    """
    error = _validar_sitio(secret, tenant)
    if error:
        return JSONResponse(error, status_code=403 if "Clave" in error["error"] else 404)
    reply = bot.procesar_mensaje(tenant, user_key, text)
    return {"reply": reply}


@app.post("/web/reset", response_class=JSONResponse)
def web_reset(
    secret: str = Form(...),
    tenant: str = Form(DEFAULT_TENANT),
    user_key: str = Form(...),
):
    """Borra el estado recordado de un usuario (empieza de cero)."""
    error = _validar_sitio(secret, tenant)
    if error:
        return JSONResponse(error, status_code=403 if "Clave" in error["error"] else 404)

    conv = repo.obtener_conversacion(tenant, user_key)
    repo.guardar_slots(conv, {})
    repo.guardar_intencion_activa(conv, None)
    return {"ok": True}


# ----------------------------------------------------------------------
# WhatsApp (webhook de Twilio)
# ----------------------------------------------------------------------

@app.post("/whatsapp/webhook", response_class=PlainTextResponse)
def whatsapp_webhook(
    From: str = Form(default=""),
    Body: str = Form(default=""),
):
    """Twilio llama aquí con (From, Body) cada vez que alguien escribe.

    Un número de WhatsApp corresponde a un solo sitio (el que se ponga
    como `DEFAULT_TENANT`); por ahora se usa ese sitio en todas las
    conversaciones de WhatsApp.
    """
    if not (From and Body):
        return whatsapp.twiml_respuesta("Hola 🙂 ¿Podrías decirme de qué quieres hablar?")
    try:
        reply = bot.procesar_mensaje(DEFAULT_TENANT, From, Body)
    except ValueError:
        reply = "Hola 🙂 ¿Podrías decirme de qué quieres hablar?"
    return whatsapp.twiml_respuesta(reply)