"""Crear una instantánea en Excel y HTML a partir de una base de tickets."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import xlsxwriter

from tickets import CAMBIOS, PRIORIDADES, cambiar, conectar, crear, listar

ESTADOS = dict(zip(CAMBIOS, ("Abierto", "En curso", "Resuelto")))


def ejemplo():
    asuntos = [
        "Error al exportar a Excel", "Acceso al portal", "Factura duplicada",
        "Actualizar datos del perfil", "Impresora sin conexión", "Informe sin fechas",
        "No se guardan los filtros", "Enlace de invitación", "Sincronización detenida",
        "Cambio de horario", "Pantalla en blanco", "Notificaciones repetidas",
    ]
    with closing(conectar(":memory:")) as db:
        for i, asunto in enumerate(asuntos):
            n = crear(db, asunto, PRIORIDADES[i % 3])
            if i not in (0, 1, 4, 11):
                cambiar(db, n, "en_curso", "En revisión")
            if i in (2, 5, 6, 7, 10):
                cambiar(db, n, "resuelto", "Validado")
        return [dict(t) for t in listar(db)]


def leer(ruta):
    with closing(sqlite3.connect(ruta.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        return [dict(t) for t in listar(db)]


def excel(filas, ruta):
    with xlsxwriter.Workbook(ruta, {"strings_to_formulas": False,
                                    "strings_to_urls": False}) as libro:
        resumen = libro.add_worksheet("Resumen")
        datos = libro.add_worksheet("Tickets")
        titulo = libro.add_format(dict(bg_color="#132D45", font_color="white",
                                       bold=True, font_size=16, valign="vcenter"))
        cab = libro.add_format(dict(bg_color="#12685E", font_color="white", bold=True))
        total = libro.add_format(dict(bg_color="#D7F2EB", bold=True))
        for hoja in (resumen, datos):
            hoja.hide_gridlines(2)
            hoja.set_landscape()
            hoja.fit_to_pages(1, 0)
        datos.set_column("A:A", 10)
        datos.set_column("B:B", 65)
        datos.set_column("C:D", 18)
        datos.freeze_panes(1, 1)
        datos.write_row(0, 0, ["ID", "Asunto", "Prioridad", "Estado"], cab)
        for i, t in enumerate(filas, 1):
            datos.write_row(i, 0, [t["id"], t["asunto"], t["prioridad"].capitalize(),
                                    ESTADOS[t["estado"]]])
        if filas:
            datos.autofilter(0, 0, len(filas), 3)
        resumen.set_column("A:E", 16)
        resumen.set_row(0, 36)
        resumen.merge_range("A1:E1", "  Mesa de ayuda   /   Distribución de tickets", titulo)
        resumen.write_row("A3", ["Prioridad", *ESTADOS.values(), "Total"], cab)
        for i, p in enumerate(PRIORIDADES, 3):
            grupo = [t for t in filas if t["prioridad"] == p]
            resumen.write_row(i, 0, [p.capitalize(), *[
                sum(t["estado"] == e for t in grupo) for e in ESTADOS], len(grupo)])
        resumen.write_row("A7", ["Total", *[
            sum(t["estado"] == e for t in filas) for e in ESTADOS], len(filas)], total)
        graf = libro.add_chart({"type": "bar", "subtype": "stacked"})
        for col, color in zip(range(1, 4), ["#DD8241", "#4268AB", "#12806F"]):
            graf.add_series({"name": ["Resumen", 2, col],
                             "categories": ["Resumen", 3, 0, 5, 0],
                             "values": ["Resumen", 3, col, 5, col],
                             "fill": {"color": color}})
        graf.set_legend({"position": "bottom"})
        graf.set_x_axis({"min": 0, "major_unit": max(1, len(filas) // 10)})
        resumen.insert_chart("A9", graf, {"x_scale": 1.15})


def generar(filas, destino):
    plantilla = Path(__file__).with_name("panel.html").read_text(encoding="utf8")
    contenido = json.dumps(filas, ensure_ascii=True).replace("<", r"\u003c")
    destino.mkdir(parents=True, exist_ok=False)
    excel(filas, destino / "tickets.xlsx")
    (destino / "index.html").write_text(plantilla.replace("__DATOS__", contenido),
                                         encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path, help="Carpeta nueva")
    parser.add_argument("--db", type=Path, help="Si se omite, usa 12 casos ficticios")
    args = parser.parse_args()
    try:
        generar(leer(args.db) if args.db else ejemplo(), args.destino)
    except (OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
