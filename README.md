# 🤖 Chatbot conversacional en Python

Bot en español para **web y WhatsApp** con un motor propio que mantiene
diálogos naturales. **Nunca muestra menús, botones, listas numeradas ni
llamadas a la acción forzadas**: guía al usuario con preguntas en prosa,
como escribiría una amiga.

---

## 1. Estructura del proyecto

```
chatbot-natural/
├── app/
│   ├── main.py            # API FastAPI (web + webhook WhatsApp)
│   ├── bot.py             # Orquestador: motor + memoria + persistencia
│   ├── engine.py          # Cerebro: detecta intención, pide datos, responde
│   ├── tenants.py         # Multi-sitio: configuración de cada web (negocio)
│   ├── repo.py            # Capa de base de datos (conversaciones y turnos)
│   ├── models.py          # Tablas SQLAlchemy (una fila por sitio + usuario)
│   ├── database.py        # Motor de BD (SQLite local) + migración automática
│   ├── llm.py             # Modo generativo opcional (OpenAI-compatible)
│   └── integrations/
│       └── whatsapp.py    # Twilio: parsear webhook y enviar mensajes
├── examples/
│   ├── demo_dialog.py     # Conversa en la terminal (multi-sitio)
│   └── widget.html        # Widget de chat listo para pegar en tu web
├── config.py              # Lee variables de entorno (.env)
├── run.py                 # Lanza el servidor
├── requirements.txt
└── .env.example           # Plantilla de configuración
```

**Uno solo sirve a muchas webs.** Cada sitio (tenant) guarda su propio
"personaje" en `app/tenants.py`: datos del negocio, intenciones y
catálogo. El widget envía un campo `tenant` y el bot responde con la
personalidad de esa web. Las conversaciones se guardan por
`(sitio, usuario)`, así ningún visitante mezcla su estado entre webs.

**Cómo fluye cada mensaje** (ver `app/bot.py:procesar_mensaje`):

1. Se carga la conversación guardada de ese usuario **en ese sitio**.
2. `engine.py` usa el `tenant` (la configuración de esa web) para decidir la
   **intención** (saludo, pedido, envío, devolución, plan de nutrición…).
3. Si faltan datos (color, talla, número de pedido, objetivo…), pregunta **uno
   a la vez** y recuerda lo ya dicho, para que la conversación fluya.
4. Cuando tiene todo, responde con un párrafo concreto.
5. Todo queda persistido (slots, intención activa, historial) en SQLite.

---

## 2. Dependencias (y por qué)

| Paquete | Versión | Función |
|---|---|---|
| `fastapi` | 0.115.x | API HTTP moderna (endpoints web + webhook) |
| `uvicorn[standard]` | 0.34.x | Servidor ASGI que ejecuta la API |
| `python-dotenv` | 1.0.x | Carga `config.py` desde `.env` |
| `python-multipart` | 0.0.20+ | Necesario para recibir formularios en los endpoints |
| `SQLAlchemy` | 2.0.x | ORM para base de datos |
| `aiosqlite` | 0.20.x | Driver de SQLite (futuras consultas async) |
| `twilio` | 9.4.x | WhatsApp (solo necesaria si activas Twilio) |
| `requests` | 2.32.x | Llamadas al LLM y a APIs externas |
| `alembic` | 1.14.x | Migraciones de BD (opcional en desarrollo) |

`openai` no es obligatorio: el modo LLM usa cualquier API compatible
con OpenAI (OpenAI, Azure, Ollama, LM Studio…) vía `requests`.

---

## 3. Ejecución local

**Requisitos:** Python 3.10+ instalado.

```powershell
# 1) Entrar al proyecto y crear el entorno virtual
cd chatbot-natural
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2) Instalar dependencias
pip install -r requirements.txt

# 3) (Opcional) copiar la plantilla de configuración
Copy-Item .env.example .env

# 4) Probar el bot sin servidor (demo automática + modo libre)
python examples\demo_dialog.py

# 5) Lanzar el servidor
python run.py
```

Abre `http://127.0.0.1:8000` en el navegador. La base de datos
`data/chat.db` se crea sola la primera vez.

**Probar la API desde PowerShell** (tienda de ropa y nutrición):

```powershell
$body = "secret=cambia-esto-en-produccion&tenant=modaviva&user_key=prueba1&text=Hola, cuánto tarda un envío?"
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/web/message -ContentType "application/x-www-form-urlencoded" -Body $body

$body2 = "secret=cambia-esto-en-produccion&tenant=jorgetupayachi&user_key=prueba2&text=Quiero un plan para adelgazar"
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/web/message -ContentType "application/x-www-form-urlencoded" -Body $body2
```

---

## 4. Integraciones

### 4.1 En tu sitio web

Abre `examples/widget.html`, cambia:

- `TENANT` por el nombre de tu sitio (p. ej. `"jorgetupayachi"`), que debe
  existir en `app/tenants.py`;
- `API` y `SECRET` (la misma clave que en `.env` o la propia de tu sitio);

y pega el HTML en cualquier página, o súbelo a un CDN. El bot mantiene
el estado por visitante y por sitio con `tenant` + `user_key`.

También puedes llamar a la API desde JS directamente:

```js
const f = new URLSearchParams();
f.append("secret", "cambia-esto-en-produccion");
f.append("tenant", "jorgetupayachi");
f.append("user_key", "id-del-visitante");
f.append("text", "quiero un plan de nutrición");
const r = await fetch("https://tudominio/web/message", { method: "POST", body: f });
const { reply } = await r.json();
```

**¿Un sitio nuevo?** Añade una entrada en `app/tenants.py` (business,
intents, extractores) y dale su propia clave si quieres. El resto de la
app no cambia. `GET /sites` te lista los sitios configurados.

### 4.2 WhatsApp (Twilio)

1. Crea una cuenta gratuita en Twilio y activa el **WhatsApp Sandbox**
   (recibirás un número tipo `whatsapp:+14155238886`).
2. Lanza el servidor y expón el puerto 8000 con un túnel:
   `ngrok http 8000` (obtienes una URL `https://xxxxxxxx.ngrok.app`).
3. En el panel de Twilio, en *Messaging → WhatsApp → Sandbox*,
   configura el webhook *When a message comes in* como:
   `https://xxxxxxxx.ngrok.app/whatsapp/webhook` (método POST).
4. Escribe al número desde tu móvil. Twilio llamará a nuestro webhook,
   el bot responderá y Twilio entregará el mensaje (TwiML).

Para **mensajes proactivos** (avisos de envío, campañas) usa
`enviar_whatsapp(numero, texto)` en `app/integrations/whatsapp.py`,
que requiere `TWILIO_ACCOUNT_SID` y `TWILIO_AUTH_TOKEN` en `.env`.

### 4.3 Bases de datos (SQL o NoSQL)

Por defecto usa **SQLite** (cero configuración). Para producción cambia
la URL del motor en `app/database.py`:

```python
# PostgreSQL (pip install psycopg2-binary)
engine = create_engine("postgresql://usuario:clave@host:5432/bot")

# MySQL (pip install pymysql)
engine = create_engine("mysql+pymysql://usuario:clave@host:3306/bot")

# Redis como caché de contexto (pip install redis)
# import redis; r = redis.Redis(host="localhost")
# Guarda slots como JSON: r.set(f"bot:{user}", json.dumps(slots))
# r.expire(f"bot:{user}", 3600)  # olvidar tras 1h de inactividad
```

Todo el acceso pasa por `app/repo.py`, así que cambiar de base de datos
no toca la lógica del bot. Para migraciones de esquema en producción usa
Alembic (`alembic init alembic` y `alembic revision --autogenerate`).

### 4.4 APIs externas

Los datos del negocio viven en `app/tenants.py` (`business`), pero puedes
conectar datos reales desde una API. Ejemplo: sustituir el precio fijo del
catálogo por uno consultado en vivo en `app/engine.py`:

```python
import requests
resp = requests.get(f"https://api.tienda.com/productos/{producto}", timeout=3)
datos = resp.json()  # {"precio": 32.50, "stock": 7}
```

### 4.5 Modo LLM (opcional)

Para respuestas aún más naturales, configura en `.env`:

```dotenv
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=sk-...
LLM_MODEL=gpt-4o-mini
```

El motor de reglas sigue decidiendo la intención (rápido y sin coste),
y el LLM redacta el mensaje final con el historial como contexto. Si el
LLM falla o no está configurado, el bot usa sus propias frases: nunca se
queda mudo.

---

## 5. Ejemplos de diálogo reales

**Comprar con datos que faltan (pide uno a uno, sin menú):**

> 👤 Busco una camiseta
> 🤖 He anotado lo de camiseta. ¿Y de qué color lo prefieres? Hay opciones
> clásicas y también tonos más vivos.
> 👤 Algo en negro
> 🤖 He anotado lo de camiseta y el color negro. ¿Qué talla necesitas?
> Trabajamos desde la XS hasta la XXL. Si no estás segura, dime tu altura
> y te ayudo a elegir.
> 👤 Talla M
> 🤖 Camiseta también la tenemos en negro. Ahora mismo tengo camiseta en
> talla M y color negro por 29.95 €, con envío gratis a partir de 39.95 €.
> Puedes ver más detalles y fotos en nuestra web. Si te va, dime tu nombre
> y reviso cómo dejarlo apartado.

**Seguimiento de un pedido:**

> 👤 ¿Dónde está mi pedido?
> 🤖 Claro. ¿Me pasas el número de pedido? Lo encuentras en el correo de
> confirmación, empieza por las letras MV.
> 👤 MV45213
> 🤖 Ya lo tengo #MV45213. Tu pedido va según lo previsto: salió de nuestro
> almacén y está en camino a casa. Te avisamos por correo en cuanto el
> transportista lo entregue. Si quieres, te lo paso por WhatsApp a un
> agente para comprobar el seguimiento detallado.

**Cambio de tema en medio de una compra:**

> 👤 Quiero una chaqueta
> 🤖 He anotado lo de chaqueta. ¿En qué tono la tienes en mente? Me vienen
> en colores como negro, azul marino, beige o verde oliva.
> 👤 Hola, la quiero verde
> 🤖 He anotado lo de chaqueta y el color verde oliva. ¿Qué talla necesitas?…

**Respuesta a algo no reconocido:**

> 👤 qwkwq123
> 🤖 Uy, no estoy segura de haber entendido eso 😅 ¿Me lo reformulas de otra
> manera? También puedo ayudarte con pedidos, envíos, tallas o devoluciones,
> según lo que necesites.

**Nutrición (tenant `jorgetupayachi`): plan pedido paso a paso**

> 👤 Quiero un plan de nutrición
> 🤖 Perfecto, con eso te ayudo 🙂 ¿Qué es lo que buscas? ¿Perder peso de
> forma saludable, ganar masa muscular, mejorar tu salud en general o
> simplemente aprender a comer mejor?
> 👤 Quiero perder peso
> 🤖 He anotado tu objetivo de perder peso. ¿Y cuánto te gustaría lograr
> aproximadamente? No necesito el número exacto, con una idea me basta.
> 👤 Unos 8 kilos
> 🤖 Apuntado 🙂 Para perder peso, Dr. Jorge Tupayachi plantea un enfoque
> integral y sin dietas extremas… Lo primero es una evaluación médica
> inicial personalizada. Puedes pedir tu cita por WhatsApp al +51 975 810 680.

**Nutrición: recetas con preferencia**

> 👤 ¿Tienes recetas?
> 🤖 ¡Buena elección! ¿Tienes alguna preferencia? Por ejemplo, opciones
> veganas o vegetarianas, sin gluten o sin lactosa…
> 👤 Vegana
> 🤖 En el blog de jorgetupayachi.com comparto guías y menús saludables 🙂
> Si quieres algo más ajustado a ti (opciones veganas, tus gustos o tu
> ritmo de vida), lo mejor es una evaluación con el Dr. Jorge Tupayachi…

---

## 6. Personalizar el negocio

Cada sitio es un bloque de `app/tenants.py` (clave = nombre del tenant):

- `business`: nombre, horario, plazos, condiciones de tu negocio.
- `productos`: catálogo con precios (si tu intent_ los usa).
- `extractores`: funciones que sacan datos de un mensaje (color, talla,
  número de pedido, objetivo…).
- `intents` + `fallbacks`: añade intenciones nuevas con sus palabras clave,
  los datos que necesita (`slots`) y cómo pregunta por cada uno
  (`slot_questions`) y cómo responde cuando los tiene (`respond`).

Ejemplo de intent_ nuevo (descuentos) para la tienda de ropa:

```python
{
    "name": "descuento",
    "keywords": ["descuento", "oferta", "rebaja", "promo", "codigo"],
    "slots": [],
    "respond": "Ahora mismo tienes un 20 % de descuento en la sección de "
               "rebajas de la web, y con el código HOLA20 se aplica también "
               "en tu primera compra. ¡Aprovecha que acaba este domingo!",
}
```

El tenant `jorgetupayachi` es un ejemplo de nutrición (web jorgetupayachi.com):
planes personalizados, recetas y citas. Úsalo como plantilla para tu próximo
sitio. Sin recompilar, sin tocar el motor.

---

## 7. Preguntas frecuentes

- **¿Por qué no usa solo un LLM?** Porque las reglas son instantáneas,
  gratuitas y predecibles para el 90 % de las preguntas. El LLM (si se
  configura) solo mejora la redacción.
- **¿Pierde el contexto al reiniciar?** No: cada turno se guarda en SQLite
  con `user_key`. Puedes reiniciar a voluntad con `POST /web/reset`.
- **¿Escala?** Sí, cambiando la URL de BD a PostgreSQL. El estado se guarda
  por usuario, así que cualquier número de instancias del bot es seguro.
