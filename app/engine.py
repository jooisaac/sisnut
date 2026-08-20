"""Motor conversacional (multi-sitio).

Este módulo decide QUÉ dice el bot. Su filosofía:

* Cada mensaje llega con el `config` del sitio (tenant) que lo recibe.
* Detecta la intención del usuario por palabras clave de ese sitio.
* Recuerda el hilo (intención activa + datos ya conocidos) por usuario.
* Pide los datos que faltan UNO A LA VEZ, con preguntas en prosa.
* Nunca muestra menús, listas numeradas ni viñetas.
"""

import random
import re

import config

from app.tenants import normalizar

# Frases de relleno / transición natural (compartidas por todos los sitios).
PUENTES = [
    "Fantástico. ",
    "Genial, ya lo tengo. ",
    "De acuerdo. ",
]

# Intenciones "blandas": no cambian el tema en curso aunque coincidan
# palabras (p. ej. "hola, talla M" debe seguir rellenando la talla).
INTENCIONES_BLANDAS = {"saludo", "gracias", "despedida", "duda"}


# ---- Detección de intención ----

def _puntuacion(intent_, texto):
    """Cuenta coincidencias para decidir la intención.

    Las palabras "fuertes" (verbos o términos decisivos) valen doble:
    así "devolver una chaqueta" se entiende como devolución, no como
    búsqueda de producto."""
    normales = sum(1 for p in intent_["keywords"] if p in texto)
    fuertes = sum(2 for p in intent_.get("strong", []) if p in texto)
    return normales + fuertes


def detectar_intento(texto, config_tenant):
    """Devuelve el intent_ |None con más coincidencias en el texto."""
    t = normalizar(texto)
    mejor, mejor_puntos = None, 0
    for intent_ in config_tenant["intents"]:
        puntos = _puntuacion(intent_, t)
        if puntos > mejor_puntos:
            mejor, mejor_puntos = intent_, puntos
    return mejor


def extraer_slots(texto, config_tenant):
    """Saca de un mensaje los datos que los extractores del sitio conocen."""
    datos = {}
    for slot, extractor in config_tenant["extractores"].items():
        valor = extractor(texto)
        if valor:
            datos[slot] = valor
    return datos


def _pendientes(intent_, slots):
    """Lista de slots requeridos que todavía no se han rellenado."""
    return [s for s in intent_["slots"] if not slots.get(s)]


def _render(template, contexto):
    """Rellena {placeholders} con los valores conocidos. Los que falten
    se sustituyen por texto vacío en lugar de lanzar un error."""
    return re.sub(r"\{(\w+)\}", lambda m: str(contexto.get(m.group(1), "")), template)


def _contexto_completo(slots, config_tenant):
    """Construye el diccionario de valores disponible para renderizar."""
    base = dict(config_tenant["business"])
    base.update(slots)
    # El nombre del bot puede definirse por sitio (business["bot"]) o global.
    base["bot"] = base.get("bot") or config.BOT_NAME
    if slots.get("producto"):
        base["capital_prod"] = slots["producto"].capitalize()
    # Si algún dato conocido tiene precio en el catálogo, se expone como {precio}.
    catalogo = config_tenant.get("productos", {})
    for slot, valor in slots.items():
        if valor in catalogo:
            base["precio"] = f"{catalogo[valor]:.2f}"
            break
    return base


def _preambulo_anotado(intent_, slots):
    """Resumen natural de lo que ya hemos anotado mientras faltan datos."""
    anotado = []
    for slot, palabra in intent_.get("slot_words", {}).items():
        if slots.get(slot):
            anotado.append(f"{palabra} {slots[slot]}")
    return f"He anotado {', '.join(anotado)}. " if anotado else ""


def responder_a(texto, estado, config_tenant):
    """Corazón del bot: devuelve la respuesta escrita para este turno.

    `estado` es un dict que persistemos por usuario:
        {"active_intent": str|None, "slots": dict}
    """
    intento = detectar_intento(texto, config_tenant)
    slots = estado["slots"]
    activo = estado.get("active_intent")

    mapa = {i["name"]: i for i in config_tenant["intents"]}

    # --- Paso 1: si veníamos de un intent_ a medio rellenar,
    # el mensaje puede ser la respuesta a nuestra última pregunta.
    if activo and activo in mapa:
        intento_activo = mapa[activo]
        extraidos = extraer_slots(texto, config_tenant)
        nuevos = {k: v for k, v in extraidos.items() if v}

        # Seguimos el hilo si (a) capturamos algún dato nuevo y
        # (b) el mensaje no es claramente un cambio de tema.
        cambio_claro = (
            intento is not None
            and intento["name"] != activo
            and intento["name"] not in INTENCIONES_BLANDAS
        )
        if nuevos and not cambio_claro:
            slots.update(nuevos)
            return _responder_intento(intento_activo, slots, estado, config_tenant)

    # --- Paso 2: intent_ nuevo (o ninguno).
    if intento:
        estado["active_intent"] = intento["name"]
        slots.clear()
        slots.update(extraer_slots(texto, config_tenant))
        return _responder_intento(intento, slots, estado, config_tenant)

    # --- Paso 3: no reconocimos nada. Si había un hilo abierto le
    # rehacemos la pregunta pendiente; si no, usamos el texto genérico.
    if activo and activo in mapa:
        intento_activo = mapa[activo]
        pendientes = _pendientes(intento_activo, slots)
        if pendientes:
            slot = pendientes[0]
            pregunta = random.choice(intento_activo["slot_questions"][slot])
            return random.choice(PUENTES) + pregunta
        # Nunca deberíamos llegar aquí sin slots pendientes.
    fallbacks = config_tenant.get("fallbacks")
    if not fallbacks:
        fallbacks = ["Uy, no estoy segura de haber entendido eso 😅 ¿Me lo reformulas?"]
    return random.choice(fallbacks)


def _responder_intento(intento_, slots, estado, config_tenant):
    """Rellena las respuestas según queden datos por pedir o no."""
    pendientes = _pendientes(intento_, slots)

    # Si falta información, preguntamos por UN solo dato en lenguaje
    # natural. Avisamos de lo que ya tenemos para que el diálogo fluya.
    if pendientes:
        slot = pendientes[0]
        pregunta = random.choice(intento_["slot_questions"][slot])
        return _preambulo_anotado(intento_, slots) + pregunta

    # Todo listo: respondemos de forma concreta y damos la intención
    # por cerrada (el siguiente mensaje empieza de nuevo).
    estado["active_intent"] = None
    return _render(intento_["respond"], _contexto_completo(slots, config_tenant))