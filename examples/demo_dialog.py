"""Demo en terminal: conversa con el bot sin levantar el servidor.

Uso:
    python examples/demo_dialog.py

Recorre automáticamente varios diálogos de ejemplo (de dos sitios
distintos) para que veas cómo el bot guía al usuario sin menús, y luego
entra en modo libre (escribe lo que quieras, 'salir' para terminar).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Fuerza UTF-8 en la consola (evita errores con emojis en Windows).
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from app.bot import procesar_mensaje

# Cada diálogo es (sitio, usuario, mensajes).
DIALOGOS = [
    ("modaviva", "ana-01", [
        "Hola, buenas",
        "¿Cuánto tarda un envío?",
        "perfecto",
    ]),
    ("modaviva", "maria-02", [
        "Busco una camiseta",
        "Quiero algo en negro",
        "hola, talla M",
    ]),
    ("modaviva", "laura-03", [
        "¿Dónde está mi pedido?",
        "es el número MV45213",
        "eso es, gracias",
    ]),
    ("modaviva", "vale-04", [
        "tengo una duda",
        "Quiero devolver una chaqueta",
        "genial",
    ]),
    ("jorgetupayachi", "carlos-01", [
        "Hola, buenas",
        "Quiero un plan de nutrición",
        "quiero perder peso",
        "unos 8 kilos",
    ]),
    ("jorgetupayachi", "lucia-02", [
        "Tengo una duda",
        "¿Tienes recetas veganas?",
        "genial",
    ]),
    ("jorgetupayachi", "pedro-03", [
        "¿Cuánto cuesta el seguimiento?",
        "quiero reservar una consulta",
        "perfecto",
    ]),
]


def main():
    for sitio, usuario, mensajes in DIALOGOS:
        print("=" * 68)
        print(f"Sitio: {sitio}   Usuario: {usuario}")
        print("-" * 68)
        for msg in mensajes:
            resp = procesar_mensaje(sitio, usuario, msg)
            print(f"  Tu:  {msg}")
            print(f"  Bot: {resp}\n")

    print("=" * 68)
    print("Modo libre: escribe lo que quieras (o 'salir').")
    print("-" * 68)
    while True:
        try:
            sitio = input("  Sitio (modaviva/jorgetupayachi): ").strip().lower() or "modaviva"
            if sitio not in ("modaviva", "jorgetupayachi"):
                print("  Sitio no configurado, usa modaviva o jorgetupayachi.\n")
                continue
            u = input("  Tu:  ")
        except (EOFError, KeyboardInterrupt):
            break
        if u.lower().strip() in ("salir", "exit", "quit"):
            break
        print(f"  Bot: {procesar_mensaje(sitio, 'demo-libre', u)}\n")


if __name__ == "__main__":
    main()