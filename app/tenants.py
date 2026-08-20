"""Configuración multi-sitio (tenants).

Cada sitio web (tenant) tiene su propio "personaje": nombre del negocio,
intenciones que entiende, catálogo y extractores de datos. El mismo
motor y la misma API sirven a todos los sitios; solo hay que registrar
un tenant nuevo aquí.

Estructura de cada tenant:
  - "secret":   clave propia de ese sitio (si está vacía usa WEBHOOK_SECRET).
  - "persona":  descripción para el modo LLM (cómo se presenta el bot).
  - "business": datos del negocio, con las claves que usen sus respuestas.
  - "productos": catálogo de cosas con precio (p. ej. para el slot producto).
  - "extractores": funciones slot -> valor, para sacar datos de un mensaje.
  - "intents":  qué entiende el bot y cómo pregunta/responde (ver más abajo).
  - "fallbacks": frases cuando no se entiende al usuario.
"""

import re

import config


def normalizar(texto):
    """Quita acentos y pasa a minúsculas para comparar patrones."""
    acentos = str.maketrans("áéíóúÁÉÍÓÚüÜ", "aeiouAEIOUuU")
    return re.sub(r"[^a-z0-9\s]", "", texto.lower().translate(acentos))


# ----------------------------------------------------------------------
# Ayudante para extraer un producto según el catálogo del tenant
# ----------------------------------------------------------------------

def _sacar_de_catalogo(catalogo):
    def sacar(texto):
        t = normalizar(texto)
        for item in catalogo:
            if item in t:
                return item
        return None
    return sacar


# ======================================================================
# TENANT: modaviva (tienda de ropa, el ejemplo original)
# ======================================================================

_MODAVIVA_PRODUCTOS = {
    "camiseta": 29.95, "pantalon": 39.95, "vestido": 44.95,
    "chaqueta": 59.95, "abrigo": 74.95, "falda": 34.95,
    "zapatillas": 52.95, "sueter": 49.95, "jersey": 49.95,
    "remera": 29.95, "chandal": 42.95, "pijama": 24.95,
}

_MODAVIVA_COLORES = {
    "negro": "negro", "negra": "negro", "color negro": "negro",
    "blanco": "blanco", "blanca": "blanco",
    "azul": "azul", "marino": "azul marino", "azul marino": "azul marino",
    "rojo": "rojo", "roja": "rojo",
    "verde": "verde", "verde oliva": "verde oliva",
    "gris": "gris",
    "beis": "beige", "beige": "beige",
}

_MODAVIVA_TALLAS = ["xs", "s", "m", "l", "xl", "xxl"]


def _sacar_color(texto):
    t = normalizar(texto)
    for clave, valor in _MODAVIVA_COLORES.items():
        if clave in t:
            return valor
    return None


def _sacar_talla(texto):
    t = normalizar(texto)
    letras = re.findall(r"\b(x{0,2}[sml]|xxl)\b", t)
    for p in letras:
        if p in _MODAVIVA_TALLAS:
            return p.upper()
    return None


def _sacar_pedido(texto):
    m = re.search(r"\b(mv[\s-]?)?(\d{4,6})\b", normalizar(texto))
    if m:
        return m.group(0).replace(" ", "")
    return None


_MODAVIVA_INTENTS = [
    {
        "name": "persona",
        "keywords": ["hablar con alguien", "persona real", "agente", "humano",
                     "operador", "atencion", "ejecutivo", "tecnico",
                     "quejarme", "reclamar", "reclamacion", "hablar con una"],
        "strong": ["persona real", "agente", "humano", "operador", "ejecutivo",
                   "hablar con alguien", "hablar con una"],
        "slots": [],
        "respond": "Claro, te lo pongo enseguida 🙂 Un agente de nuestro "
                   "equipo te atenderá en un momento. Mientras tanto, si me "
                   "cuentas el motivo en una línea, le paso el resumen y así "
                   "no tienes que repetirlo.",
    },
    {
        "name": "devolucion",
        "keywords": ["devolver", "devolucion", "cambio de talla", "cambiar",
                     "cambiar la talla", "reembolso", "reintegro", "mi dinero",
                     "arrepentido", "devolver lo que"],
        "strong": ["devolver", "devolucion", "cambiar", "reembolso",
                   "reintegro", "mi dinero", "arrepentido"],
        "slots": [],
        "respond": "Entiendo, tranquila 🙂 Tienes {devoluciones}. Solo tienes "
                   "que meter el artículo en su caja original con la etiqueta "
                   "que viene en el paquete y entregarlo en cualquier oficina "
                   "de correos. El reembolso se hace a la semana siguiente de "
                   "que nos llegue, y se abona en el mismo método de pago.",
    },
    {
        "name": "pago",
        "keywords": ["pagar", "pago", "tarjeta", "paypal", "contra reembolso",
                     "forma de pago", "como pago", "efectivo",
                     "metodos de pago", "meses", "financiado", "stripe"],
        "strong": ["pagar", "pago", "tarjeta", "paypal", "forma de pago",
                   "como pago", "efectivo", "bizum"],
        "slots": [],
        "respond": "Aceptamos tarjeta de crédito o débito, PayPal y pago con "
                   "Bizum. Todo el proceso va cifrado y con los datos "
                   "protegidos. Si es un pedido alto, también podemos "
                   "financiarlo en varios plazos sin interés, me comentas y "
                   "lo vemos juntas.",
    },
    {
        "name": "horario",
        "keywords": ["horario", "abierto", "cerrado", "cuando abris", "hasta "
                     "que hora", "horas", "abren", "abris", "a que hora",
                     "cuando abren"],
        "strong": ["horario", "abren", "abris", "a que hora", "abierto",
                   "hasta que hora", "cerrado"],
        "slots": [],
        "respond": "Nuestra tienda y atención al cliente están disponibles "
                   "{horario}. Además, en la web puedes hacer pedidos a "
                   "cualquier hora, que a por ellos nos encontramos al día "
                   "siguiente.",
    },
    {
        "name": "pedido",
        "keywords": ["mi pedido", "estado del pedido", "estado de mi pedido",
                     "donde esta mi pedido", "seguimiento", "pedido",
                     "numero de pedido", "rastrear"],
        "strong": ["mi pedido", "estado del pedido", "pedido", "seguimiento",
                   "numero de pedido", "rastrear", "donde esta mi pedido"],
        "slots": ["pedido"],
        "slot_words": {"pedido": "el pedido"},
        "slot_questions": {
            "pedido": [
                "Claro. ¿Me pasas el número de pedido? Lo encuentras en el "
                "correo de confirmación, empieza por las letras MV.",
                "Perfecto, para localizarlo necesito el número de pedido. "
                "Está en el correo de confirmación y empieza por MV.",
            ],
        },
        "respond": "Ya lo tengo #{pedido}. Tu pedido va según lo previsto: "
                   "salió de nuestro almacén y está en camino a casa. Te "
                   "avisamos por correo en cuanto el transportista lo "
                   "entregue. Si quieres, se lo paso a un agente por "
                   "WhatsApp para darte el seguimiento al detalle.",
    },
    {
        "name": "envio",
        "keywords": ["envio", "enviar", "llegada", "cuando llega", "cuando me "
                     "llega", "cuanto tarda", "gastos de envio", "envio "
                     "gratis", "recibir", "reparto", "correos"],
        "strong": ["envio", "enviar", "cuanto tarda", "tarda", "llegada",
                   "cuando llega", "gastos de envio", "envio gratis"],
        "slots": [],
        "respond": "Hacemos envíos {plazo_envio} y la entrega es "
                   "{envio_gratis}. En cuanto el pedido sale de nuestro "
                   "almacén, te llega un correo con el número de seguimiento "
                   "para ver el recorrido en tiempo real.",
    },
    {
        "name": "producto",
        "keywords": ["camiseta", "pantalon", "vestido", "chaqueta", "abrigo",
                     "falda", "zapatillas", "sueter", "jersey", "remera",
                     "buscar", "modelo", "coleccion", "chandal", "pijama"],
        "strong": ["camiseta", "pantalon", "vestido", "chaqueta", "abrigo",
                   "falda", "zapatillas", "sueter", "jersey", "remera",
                   "chandal", "pijama"],
        "slots": ["producto", "color", "talla"],
        "slot_words": {"producto": "lo de", "color": "el color", "talla": "la talla"},
        "slot_questions": {
            "producto": [
                "Perfecto, con eso te ayudo 🙂 ¿Qué prenda estás buscando? "
                "Camisetas, pantalones, vestidos o chaquetas son los más "
                "pedidos esta semana.",
            ],
            "color": [
                "¡Perfecto! ¿En qué tono lo tienes en mente? Me vienen en "
                "colores como negro, azul marino, beige o verde oliva.",
                "¿Y de qué color lo prefieres? Hay opciones clásicas y "
                "también tonos más vivos.",
            ],
            "talla": [
                "¿Qué talla necesitas? Trabajamos desde la XS hasta la XXL. "
                "Si no estás segura, dime tu altura y te ayudo a elegir.",
            ],
        },
        "respond": "{capital_prod} también lo tenemos en {color}. Ahora mismo "
                   "tengo {producto} en talla {talla} y color {color} por "
                   "{precio} €, con envío {envio_gratis}. Puedes ver más "
                   "detalles y fotos en nuestra web. Si te va, dime tu nombre "
                   "y reviso cómo dejarlo apartado.",
    },
    {
        "name": "duda",
        "keywords": ["tengo una duda", "una duda", "tengo una pregunta",
                     "una pregunta", "quiero saber", "informacion",
                     "necesito saber", "consultar", "duda"],
        "strong": ["duda", "pregunta", "informacion", "consultar"],
        "slots": [],
        "respond": "Claro, pregunta sin problema 🙂 Cuéntame con qué "
                   "necesitas ayuda y te lo aclaro al momento. También "
                   "puedo contarte sobre pedidos, envíos, tallas o "
                   "devoluciones.",
    },
    {
        "name": "saludo",
        "keywords": ["hola", "buenos dias", "buenas tardes", "buenas noches",
                     "hey", "buenas", "que tal"],
        "slots": [],
        "respond": "¡Hola! 🙂 Soy {bot}, la asistente de {tienda}. Estoy aquí "
                   "para ayudarte con pedidos, envíos, tallas o devoluciones. "
                   "Cuéntame con qué te ayudo y vamos paso a paso.",
    },
    {
        "name": "gracias",
        "keywords": ["gracias", "genial", "perfecto", "ok", "vale", "de "
                     "acuerdo", "super", "buenisimo", "muchas gracias"],
        "slots": [],
        "respond": "¡Un placer! Aquí sigo si te surge cualquier otra cosa 🙂 "
                   "Que tengas un día estupendo.",
    },
    {
        "name": "despedida",
        "keywords": ["adios", "chao", "hasta luego", "nos vemos", "bye", "hasta "
                     "pronto", "me voy"],
        "slots": [],
        "respond": "Ha sido un gusto ayudarte. Cualquier duda, aquí estoy. "
                   "¡Hasta pronto! 🙂",
    },
]


# ======================================================================
# TENANT: jorgetupayachi (nutrición, jorgetupayachi.com)
# ======================================================================

# Objetivos de nutrición que el bot reconoce (las claves más específicas
# van primero para que ganen a las genéricas).
_NUTRICION_OBJETIVOS = {
    "perder peso": "perder peso",
    "bajar de peso": "perder peso",
    "perder kilos": "perder peso",
    "perder grasa": "perder peso",
    "adelgazar": "perder peso",
    "reducir abdomen": "reducir abdomen",
    "barriga": "reducir abdomen",
    "abdomen": "reducir abdomen",
    "pancita": "reducir abdomen",
    "cintura": "reducir abdomen",
    "definicion": "definicion",
    "definir": "definicion",
    "tonificar": "definicion",
    "ganar masa muscular": "ganar masa muscular",
    "ganar musculo": "ganar masa muscular",
    "masa muscular": "ganar masa muscular",
    "musculo": "ganar masa muscular",
    "hipertrofia": "ganar masa muscular",
    "tener mas energia": "tener mas energia",
    "mas energia": "tener mas energia",
    "energia": "tener mas energia",
    "cansancio": "tener mas energia",
    "fatiga": "tener mas energia",
    "rendimiento deportivo": "rendimiento deportivo",
    "rendimiento": "rendimiento deportivo",
    "deporte": "rendimiento deportivo",
    "entrenamiento": "rendimiento deportivo",
    "comer mejor": "comer mejor",
    "alimentarme mejor": "comer mejor",
    "saludable": "comer mejor",
    "bajar": "perder peso",
    "habitos saludables": "mejorar habitos",
    "habitos": "mejorar habitos",
}


def _sacar_objetivo(texto):
    t = normalizar(texto)
    for clave, valor in _NUTRICION_OBJETIVOS.items():
        if clave in t:
            return valor
    return None


def _sacar_meta_kilos(texto):
    t = normalizar(texto)
    m = re.search(r"\b(\d{1,3})\s*(?:kg|kilos|kilo)\b", t)
    if not m:
        m = re.search(r"(?:perder|bajar|perdi)\s+(\d{1,3})", t)
    return m.group(1) if m else None


_NUTRICION_RESTRICCIONES = {
    "sin gluten": "sin gluten",
    "celiaco": "sin gluten",
    "gluten": "sin gluten",
    "sin lactosa": "sin lactosa",
    "lactosa": "sin lactosa",
    "vegana": "veganas",
    "vegano": "veganas",
    "veganismo": "veganas",
    "vegetariana": "vegetarianas",
    "vegetariano": "vegetarianas",
    "pescetariana": "pescetariana",
    "pescado": "pescetariana",
}


def _sacar_restriccion(texto):
    t = normalizar(texto)
    for clave, valor in _NUTRICION_RESTRICCIONES.items():
        if clave in t:
            return valor
    return None


_NUTRICION_INTENTS = [
    {
        "name": "persona",
        "keywords": ["hablar con jorge", "con jorge", "persona real", "agente",
                     "humano", "atencion", "especialista", "hablar con alguien",
                     "quejarme", "reclamar", "quien es el doctor"],
        "strong": ["hablar con jorge", "persona real", "agente", "humano",
                   "especialista"],
        "slots": [],
        "respond": "Claro, te lo pongo enseguida 🙂 Te comunico con el equipo "
                   "de {especialista}. Cuéntame tu caso en una línea y así no "
                   "tienes que repetirlo. Si prefieres, escríbeles por "
                   "WhatsApp al {telefono}.",
    },
    {
        "name": "plan",
        "keywords": ["plan de nutricion", "plan de alimentacion", "plan",
                     "asesoramiento", "dieta", "dietas", "alimentacion",
                     "personalizado", "quiero bajar", "perder peso",
                     "adelgazar", "ganar musculo", "comer mejor",
                     "reduccion de peso", "grasa corporal"],
        "strong": ["plan", "dieta", "asesoramiento", "perder peso",
                   "adelgazar", "personalizado", "reduccion de peso"],
        "slots": ["objetivo", "kilos"],
        "slot_words": {"objetivo": "tu objetivo de", "kilos": "la meta de"},
        "slot_questions": {
            "objetivo": [
                "Perfecto, con eso te ayudo 🙂 ¿Qué es lo que buscas? ¿Perder "
                "peso de forma saludable, ganar masa muscular, mejorar tu "
                "salud en general o simplemente aprender a comer mejor?",
                "Me encanta. Cuéntame, ¿cuál es tu objetivo principal? Puede "
                "ser bajar de peso, ganar masa muscular o mejorar tu energía "
                "día a día.",
            ],
            "kilos": [
                "Genial. ¿Y cuánto te gustaría lograr aproximadamente? No "
                "necesito el número exacto, con una idea me basta para "
                "orientarte.",
                "¿Tienes una meta de kilos en mente? Dímela con tu idea "
                "aproximada.",
            ],
        },
        "respond": "Apuntado 🙂 Para {objetivo}, {especialista} plantea un "
                   "enfoque integral y sin dietas extremas: revisa tu "
                   "historial, tus hábitos y tu actividad física, y arma un "
                   "plan realista adaptado a ti. Lo primero es {evaluacion}. "
                   "Puedes pedir tu cita por WhatsApp al {telefono} y te "
                   "orientan sin compromiso.",
    },
    {
        "name": "recetas",
        "keywords": ["recetas", "receta", "menu semanal", "menu", "menus",
                     "ideas de comida", "que comer", "comer hoy", "desayuno",
                     "cena", "comida"],
        "strong": ["recetas", "receta", "menu semanal", "menu", "que comer"],
        "slots": ["restriccion"],
        "slot_words": {"restriccion": "lo de"},
        "slot_questions": {
            "restriccion": [
                "¡Buena elección! ¿Tienes alguna preferencia? Por ejemplo, "
                "opciones {opciones_veganas}, sin gluten o sin lactosa. Si "
                "no tienes ninguna, también te doy ideas variadas y fáciles.",
            ],
        },
        "respond": "En el blog de {web} comparto guías y menús saludables 🙂 "
                   "Si quieres algo más ajustado a ti (opciones {restriccion}, "
                   "tus gustos o tu ritmo de vida), lo mejor es una "
                   "evaluación con {especialista}. ¿Te ayudo a agendar tu "
                   "cita?",
    },
    {
        "name": "consulta",
        "keywords": ["consulta", "cita", "reservar", "agendar", "apuntarme",
                     "sesion", "seguimiento", "quiero empezar", "empezar",
                     "asesoria", "evaluacion", "separar"],
        "strong": ["cita", "reservar", "agendar", "evaluacion", "separar",
                   "empezar"],
        "slots": [],
        "respond": "Perfecto 🙂 Puedes agendar tu cita directo por WhatsApp "
                   "al {telefono} (o al {telefono2}). Atendemos en "
                   "{ubicacion}, con cita previa. Si prefieres, escríbeme "
                   "también a {email} y te ayudo a encajarla.",
    },
    {
        "name": "estetica",
        "keywords": ["estetica", "medicina estetica", "estrias", "celulitis",
                     "flacidez", "radiofrecuencia", "tono muscular",
                     "tonicidad", "arrugas", "rejuvenecer", "tratamiento "
                     "corporal", "apariencia", "masa muscular"],
        "strong": ["estetica", "estrias", "celulitis", "flacidez",
                   "radiofrecuencia", "tratamiento corporal"],
        "slots": [],
        "respond": "El centro de {especialista} también ofrece medicina "
                   "estética para tono y masa muscular, estrías, celulitis y "
                   "flacidez 🙂 Como no realizan cirugías, primero te hacen "
                   "una evaluación para ver qué tratamiento se ajusta a tu "
                   "caso. ¿Te ayudo a pedir tu cita de evaluación?",
    },
    {
        "name": "precio",
        "keywords": ["precio", "cuanto cuesta", "tarifa", "tarifas", "costo",
                     "coste", "cuanto vale", "costaria", "cuanto sale"],
        "strong": ["precio", "cuanto cuesta", "tarifa", "costo", "coste",
                   "cuanto vale"],
        "slots": [],
        "respond": "El costo se define en la evaluación inicial, porque "
                   "depende de tu caso y del plan que necesites 🙂 Aquí no "
                   "hay fórmulas mágicas: primero te evalúan y te plantean "
                   "un tratamiento realista. Para saber el tuyo, agenda tu "
                   "cita por WhatsApp al {telefono}.",
    },
    {
        "name": "horario",
        "keywords": ["horario", "abierto", "cerrado", "cuando atienden",
                     "hasta que hora", "horas", "a que hora", "disponibilidad",
                     "donde quedan", "ubicacion", "direccion"],
        "strong": ["horario", "a que hora", "cuando atienden",
                   "disponibilidad", "ubicacion", "direccion"],
        "slots": [],
        "respond": "Atendemos en {ubicacion}, siempre con cita previa 🙂 "
                   "Escríbenos al WhatsApp {telefono} y te confirman el "
                   "horario que más te acomode. ¿Te ayudo a reservar?",
    },
    {
        "name": "duda",
        "keywords": ["tengo una duda", "una duda", "tengo una pregunta",
                     "una pregunta", "quiero saber", "informacion",
                     "necesito saber", "consultar", "duda"],
        "strong": ["duda", "pregunta", "informacion", "consultar"],
        "slots": [],
        "respond": "Claro, pregunta sin problema 🙂 Cuéntame qué necesitas "
                   "saber y te lo aclaro al momento. Puedo ayudarte con "
                   "planes de alimentación, pérdida de peso, citas o "
                   "tratamientos de medicina estética.",
    },
    {
        "name": "saludo",
        "keywords": ["hola", "buenos dias", "buenas tardes", "buenas noches",
                     "hey", "buenas", "que tal"],
        "slots": [],
        "respond": "¡Hola! 🙂 Soy {bot}, la asistente de {especialista} en "
                   "{web}. Estoy aquí para ayudarte con pérdida de peso, "
                   "alimentación saludable, citas o tratamientos de medicina "
                   "estética. Cuéntame con qué te ayudo y vamos paso a paso.",
    },
    {
        "name": "gracias",
        "keywords": ["gracias", "genial", "perfecto", "ok", "vale", "de "
                     "acuerdo", "super", "buenisimo", "muchas gracias"],
        "slots": [],
        "respond": "¡Un placer! Aquí sigo si te surge cualquier otra cosa 🙂 "
                   "Que tengas un buen día.",
    },
    {
        "name": "despedida",
        "keywords": ["adios", "chao", "hasta luego", "nos vemos", "bye", "hasta "
                     "pronto", "me voy"],
        "slots": [],
        "respond": "Ha sido un gusto ayudarte. Cualquier duda, aquí estoy. "
                   "¡Hasta pronto! 🙂",
    },
]


# ----------------------------------------------------------------------
# Registro de tenants
# ----------------------------------------------------------------------

TENANTS = {
    "modaviva": {
        "secret": "",  # vacío -> usa config.WEBHOOK_SECRET
        "persona": "la encargada de atención de ModaViva, una tienda de "
                   "ropa online en español.",
        "business": {
            "tienda": "ModaViva",
            "horario": "de lunes a sábado de 9:00 a 21:00 y los domingos de 11:00 a 14:00",
            "email": "hola@modaviva.com",
            "telefono": "900 123 456",
            "plazo_envio": "entre 2 y 4 días hábiles en península",
            "envio_gratis": "gratis a partir de 39,95 €",
            "devoluciones": "30 días naturales desde la entrega para cambiarlo o devolverlo",
        },
        "productos": _MODAVIVA_PRODUCTOS,
        "extractores": {
            "producto": _sacar_de_catalogo(_MODAVIVA_PRODUCTOS),
            "color": _sacar_color,
            "talla": _sacar_talla,
            "pedido": _sacar_pedido,
        },
        "intents": _MODAVIVA_INTENTS,
        "fallbacks": [
            "Uy, no estoy segura de haber entendido eso 😅 ¿Me lo reformulas de "
            "otra manera? También puedo ayudarte con pedidos, envíos, tallas o "
            "devoluciones, según lo que necesites.",
            "Perdón, creo que se me escapó esa parte. ¿Me lo cuentas con otras "
            "palabras? Si me dices el tema te atiendo enseguida.",
        ],
    },
    "jorgetupayachi": {
        "secret": "",
        "persona": "Clara, la asistente virtual del Dr. Jorge Tupayachi "
                   "(jorgetupayachi.com), centro de medicina, nutrición y "
                   "estética en Lima (Surco y San Isidro). Orienta sobre "
                   "pérdida de peso, planes de alimentación, citas y "
                   "tratamientos, sin dietas extremas ni preparados "
                   "milagrosos.",
        "business": {
            "bot": "Clara",
            "especialista": "Dr. Jorge Tupayachi",
            "centro": "Dr. Jorge Tupayachi Cruz, Centro de Medicina, Nutrición y Estética",
            "web": "jorgetupayachi.com",
            "email": "jtcdata@gmail.com",
            "telefono": "+51 975 810 680",
            "telefono2": "+51 920 707 536",
            "ubicacion": "Lima, en Surco y San Isidro",
            "evaluacion": "una evaluación médica inicial personalizada",
            "opciones_veganas": "veganas o vegetarianas",
        },
        "productos": {},
        "extractores": {
            "objetivo": _sacar_objetivo,
            "kilos": _sacar_meta_kilos,
            "restriccion": _sacar_restriccion,
        },
        "intents": _NUTRICION_INTENTS,
        "fallbacks": [
            "Uy, no estoy segura de haber entendido eso 😅 ¿Me lo reformulas "
            "de otra manera? También puedo ayudarte con planes de "
            "alimentación, pérdida de peso o agendar una cita.",
            "Perdón, creo que se me escapó esa parte. ¿Me lo cuentas con "
            "otras palabras? Si me dices el tema te atiendo enseguida.",
        ],
    },
}

# Sitio que se usa por defecto cuando la petición no indica tenant
# (p. ej. WhatsApp, o widgets antiguos).
DEFAULT_TENANT = getattr(config, "DEFAULT_TENANT", "modaviva")


def obtener_tenant(nombre):
    """Devuelve el config de un tenant o None si no existe."""
    return TENANTS.get(nombre)


def secret_tenant(nombre):
    """Clave secreta efectiva de un sitio (propia o global)."""
    cfg = obtener_tenant(nombre)
    if cfg is None:
        return None
    return cfg.get("secret") or config.WEBHOOK_SECRET