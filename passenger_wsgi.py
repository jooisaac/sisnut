"""Entrada WSGI para cPanel Passenger (Setup Python App).

Passenger espera una variable `application`. Nuestra app es ASGI
(FastAPI), así que la envolvemos con a2wsgi para que Passenger la sirva.

El archivo de dependencias (campo "DEPENDENCY" de la Python App) debe
ser `requirements.txt` de este directorio raíz.
"""

from a2wsgi import WSGIMiddleware

from app.main import app

application = WSGIMiddleware(app)