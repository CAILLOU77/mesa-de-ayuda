"""Mesa de ayuda local. Python 3.10+ y SQLite."""
import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

PRIORIDADES = ("alta", "media", "baja")
CAMBIOS = {"abierto": ("en_curso",), "en_curso": ("resuelto",), "resuelto": ("abierto",)}


def conectar(ruta):
    db = sqlite3.connect(ruta)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY,
            asunto TEXT NOT NULL CHECK(length(asunto) BETWEEN 1 AND 120),
            prioridad TEXT NOT NULL CHECK(prioridad IN ('alta','media','baja')),
            estado TEXT NOT NULL DEFAULT 'abierto'
                CHECK(estado IN ('abierto','en_curso','resuelto'))
        );
        CREATE TABLE IF NOT EXISTS eventos (
            id INTEGER PRIMARY KEY,
            ticket INTEGER NOT NULL REFERENCES tickets(id),
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            estado TEXT NOT NULL,
            nota TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS por_ticket ON eventos(ticket, id);
    """)
    return db


def registrar(db, numero, estado, nota):
    db.execute("INSERT INTO eventos(ticket, estado, nota) VALUES (?,?,?)",
               (numero, estado, nota))


def crear(db, asunto, prioridad="media"):
    asunto = " ".join(asunto.split())
    if not 1 <= len(asunto) <= 120:
        raise ValueError("El asunto debe tener de 1 a 120 caracteres.")
    if prioridad not in PRIORIDADES:
        raise ValueError("Prioridad inválida.")
    with db:
        numero = db.execute("INSERT INTO tickets(asunto, prioridad) VALUES (?,?)",
                            (asunto, prioridad)).lastrowid
        registrar(db, numero, "abierto", "Ticket creado")
    return numero


def obtener(db, numero):
    fila = db.execute("SELECT * FROM tickets WHERE id=?", (numero,)).fetchone()
    if fila is None:
        raise ValueError(f"No existe el ticket #{numero}.")
    return fila


def cambiar(db, numero, estado, nota):
    nota = " ".join(nota.split())
    if not nota:
        raise ValueError("Explica el motivo del cambio.")
    with db:
        db.execute("BEGIN IMMEDIATE")
        origen = obtener(db, numero)["estado"]
        if estado not in CAMBIOS[origen]:
            raise ValueError(f"Desde {origen} se permite pasar a {CAMBIOS[origen][0]}.")
        db.execute("UPDATE tickets SET estado=? WHERE id=?", (estado, numero))
        registrar(db, numero, estado, nota)


def listar(db, estado=None):
    return db.execute("""
        SELECT * FROM tickets WHERE (? IS NULL OR estado = ?)
        ORDER BY CASE prioridad WHEN 'alta' THEN 1 WHEN 'media' THEN 2 ELSE 3 END, id
    """, (estado, estado)).fetchall()


def historial(db, numero):
    obtener(db, numero)
    return db.execute("SELECT * FROM eventos WHERE ticket=? ORDER BY id", (numero,)).fetchall()


def mostrar(fila):
    print(f"#{fila['id']} | {fila['prioridad']} | {fila['estado']} | {fila['asunto']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("soporte.sqlite3"))
    acciones = parser.add_subparsers(dest="accion", required=True)
    alta = acciones.add_parser("crear", help="Registrar un ticket")
    alta.add_argument("asunto")
    alta.add_argument("--prioridad", choices=PRIORIDADES, default="media")
    lista = acciones.add_parser("listar", help="Ordenar por prioridad y antigüedad")
    lista.add_argument("--estado", choices=CAMBIOS)
    cambio = acciones.add_parser("cambiar", help="Cambiar el estado con una nota")
    cambio.add_argument("numero", type=int)
    cambio.add_argument("estado", choices=CAMBIOS)
    cambio.add_argument("nota")
    consulta = acciones.add_parser("historial", help="Consultar la bitácora en UTC")
    consulta.add_argument("numero", type=int)
    args = parser.parse_args()
    try:
        with closing(conectar(args.db)) as db:
            if args.accion == "crear":
                mostrar(obtener(db, crear(db, args.asunto, args.prioridad)))
            elif args.accion == "listar":
                filas = listar(db, args.estado)
                if not filas:
                    print("Sin tickets para mostrar.")
                for fila in filas:
                    mostrar(fila)
            elif args.accion == "cambiar":
                cambiar(db, args.numero, args.estado, args.nota)
                mostrar(obtener(db, args.numero))
            else:
                mostrar(obtener(db, args.numero))
                for e in historial(db, args.numero):
                    print(f"{e['fecha']} UTC | {e['estado']} | {e['nota']}")
    except (ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
