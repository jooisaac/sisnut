"""Modo generativo opcional (LLM).

Si defines LLM_API_BASE/LLM_API_KEY/.env, el bot podrá redactar
respuestas con un modelo de lenguaje usando el historial reciente.
Funciona con cualquier API compatible con OpenAI (OpenAI, Azure,
Ollama, LM Studio, etc.). Se usa como refuerzo del motor de reglas.
La persona y los datos se toman de la configuración del sitio actual.
"""

import json

import requests

import config


SYSTEM_PROMPT = """Eres {bot}, {persona}
Escribes SIEMPRE en español, en párrafos cortos y naturales, como si hablaras
con un amigo por chat.

REGLAS ESTRICTAS DE ESTILO:
- NUNCA uses menús, botones, opciones numeradas, viñetas ni "presiona 1 para...".
- Nunca escribas "¿Qué deseas hacer?" ni listas de opciones.
- Guía al usuario con preguntas en prosa, una a la vez.
- Sé cálido, cercano y breve. No inventes datos técnicos. Si lo que te
  preguntan no lo sabes con certeza, invita a escribir al correo o a la web.

Datos del negocio: {datos}"""


def disponible() -> bool:
    """True si el usuario configuró una API generativa."""
    return bool(config.LLM_API_KEY and config.LLM_API_BASE)


def responder_llm(config_tenant: dict, historial: list[dict], instruccion: str | None = None) -> str | None:
    """Pide una respuesta al LLM con la persona de ese sitio. Devuelve
    None si falla (el motor de reglas tomará la palabra)."""
    if not disponible():
        return None

    business = config_tenant.get("business", {})
    datos = {k: v for k, v in business.items() if isinstance(v, str)}
    system = SYSTEM_PROMPT.format(
        bot=business.get("bot", config.BOT_NAME),
        persona=config_tenant.get("persona", "una asistente de atención al cliente"),
        datos=json.dumps(datos, ensure_ascii=False),
    )

    mensajes = [{"role": "system", "content": system}]
    if instruccion:
        mensajes.append({"role": "system", "content": instruccion})
    for turno in historial[-10:]:
        rol = "user" if turno["sender"] == "user" else "assistant"
        mensajes.append({"role": rol, "content": turno["text"]})
    try:
        resp = requests.post(
            f"{config.LLM_API_BASE.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
            json={
                "model": config.LLM_MODEL,
                "messages": mensajes,
                "temperature": 0.7,
                "max_tokens": 300,
            },
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None