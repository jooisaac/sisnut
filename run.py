"""Lanzador del servidor API (uvicorn).

Uso:
    python run.py                 # sube en http://127.0.0.1:8000
    python run.py 9000            # sube en el puerto 9000
"""

import sys

import uvicorn

if __name__ == "__main__":
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    uvicorn.run("app.main:app", host="127.0.0.1", port=puerto, reload=True)