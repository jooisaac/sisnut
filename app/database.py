"""Configuración de la base de datos (SQLite con SQLAlchemy)."""

import config
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Ruta absoluta de la BD dentro del proyecto (así funciona igual aunque
# el proceso arranque desde otro directorio, como pasa en cPanel Passenger).
_DIR_DATOS = config.BASE_DIR / "data"
_DIR_DATOS.mkdir(parents=True, exist_ok=True)
_BD = (_DIR_DATOS / "chat.db").as_posix()

# Motor de conexión. Para producción se recomienda PostgreSQL/MySQL:
#   engine = create_engine("postgresql://usuario:clave@host:5432/basededatos")
engine = create_engine(
    f"sqlite:///{_BD}",
    echo=False,
    connect_args={"check_same_thread": False},
)

# Fábrica de sesiones ORM. Cada petición HTTP crea una sesión y la cierra al terminar.
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# Clase base que todos los modelos de datos deben heredar.
Base = declarative_base()


def crear_tablas() -> None:
    """Crea las tablas si no existen. Idempotente: se puede llamar
    tantas veces como se quiera (útil para demo y tests)."""
    from app import models  # importa los modelos para registrarlos en Base
    Base.metadata.create_all(bind=engine)
    _migrar_multitena()


def _migrar_multitena() -> None:
    """SQLite no altera tablas con create_all: si la base viene de una
    versión antigua (sin la columna de sitio), la añadimos y creamos el
    índice único (tenant, user_key) en lugar del antiguo user_key único."""
    from sqlalchemy import inspect, text

    insp = inspect(engine)
    if "conversations" not in insp.get_table_names():
        return
    columnas = {c["name"] for c in insp.get_columns("conversations")}
    if "tenant" not in columnas:
        with engine.begin() as conn:
            conn.execute(text(
                "ALTER TABLE conversations "
                "ADD COLUMN tenant VARCHAR(64) NOT NULL DEFAULT 'modaviva'"
            ))
            conn.execute(text(
                "CREATE UNIQUE INDEX IF NOT EXISTS uq_tenant_user "
                "ON conversations (tenant, user_key)"
            ))


crear_tablas()