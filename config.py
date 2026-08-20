"""Configuración global de la aplicación (variables de entorno)."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Carga las variables desde el archivo .env (si existe) al inicio del programa.
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent

# Nombre del negocio/bot. Aparece en respuestas y logs.
BOT_NAME = os.getenv("BOT_NAME", "Atena")

# Clave secreta para validar que las llamadas al webhook provienen de nuestro front.
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "cambia-esto-en-produccion")

# Sitio usado por defecto cuando una petición no indica `tenant`
# (WhatsApp o widgets antiguos). Debe existir en app/tenants.py.
DEFAULT_TENANT = os.getenv("DEFAULT_TENANT", "modaviva")

# Dominios que pueden llamar a la API desde el navegador (CORS).
# Sepáralos con comas, p. ej. "https://jorgetupayachi.com,https://www.jorgetupayachi.com"
# "*" permite todos (práctico en desarrollo, menos seguro en producción).
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "*").split(",")
    if o.strip()
]

# Credenciales Twilio (WhatsApp).
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")

# Prefijos que Twilio antepone a los teléfonos al usar la sandbox.
TWILIO_SANDBOX_PREFIX = os.getenv("TWILIO_SANDBOX_PREFIX", "whatsapp:+14155238886")

# Modo generativo (opcional): si configuras una API compatible con OpenAI,
# el bot usará un LLM para redactar respuestas y el motor de reglas como plan B.
LLM_API_BASE = os.getenv("LLM_API_BASE", "")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")