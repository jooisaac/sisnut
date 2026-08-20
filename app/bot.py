"""Facade del bot: une motor conversacional + memoria + persistencia."""

from app import repo
from app.engine import detectar_intento, responder_a
from app.llm import responder_llm
from app.tenants import DEFAULT_TENANT, obtener_tenant


def procesar_mensaje(tenant: str, user_key: str, texto: str, usar_llm: bool = True) -> str:
    """Recibe lo que escribió una persona en un sitio y devuelve la respuesta.

    `tenant` es el sitio que recibe el mensaje (su configuración vive en
    `app/tenants.py`). Cada sitio guarda sus conversaciones por separado.

    Flujo:
      1. Carga la conversación persistida de ese usuario en ese sitio.
      2. El motor de reglas decide qué responder (y qué pregunta hacer).
      3. (Opcional) Si hay un LLM configurado, redacta una versión más
         natural usando el historial reciente.
      4. Guarda el nuevo estado y los turnos en la base de datos.
    """
    config_tenant = obtener_tenant(tenant)
    if config_tenant is None:
        raise ValueError(f"Sitio '{tenant}' no está configurado")

    texto = (texto or "").strip()
    if not texto:
        return "Cuéntame, estoy aquí para ayudarte 🙂"

    conv = repo.obtener_conversacion(tenant, user_key)
    estado = {
        "slots": repo.leer_slots(conv),
        "active_intent": conv.active_intent,
    }

    resp = responder_a(texto, estado, config_tenant)

    # Modo generativo opt-in: el LLM reescribe con el historial.
    if usar_llm:
        ancla = resp
        llm = responder_llm(config_tenant, repo.historial(conv), "Así veo yo este mensaje: " + ancla)
        if llm:
            resp = llm

    intento = detectar_intento(texto, config_tenant)
    repo.guardar_mensaje(conv, "user", texto, intento=intento["name"] if intento else None)
    repo.guardar_mensaje(conv, "bot", resp)
    repo.guardar_slots(conv, estado["slots"])
    repo.guardar_intencion_activa(conv, estado["active_intent"])
    return resp