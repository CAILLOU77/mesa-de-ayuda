import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from openpyxl import load_workbook

from reportes import ejemplo, generar, leer
from tickets import conectar, crear


class Reportes(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ruta = Path(tmp.name) / "salida"

    def exportar(self, filas):
        generar(filas, self.ruta)
        libro = load_workbook(self.ruta / "tickets.xlsx")
        self.addCleanup(libro.close)
        html = (self.ruta / "index.html").read_text(encoding="utf8")
        datos = json.JSONDecoder().raw_decode(html.split("const datos = ", 1)[1])[0]
        self.assertEqual(datos, filas)
        return libro

    def test_totales(self):
        filas = ejemplo()
        libro = self.exportar(filas)
        self.assertEqual(libro["Tickets"].max_row, 13)
        self.assertEqual(list(libro["Resumen"].values)[3:7], [
            ("Alta", 1, 2, 1, 4),
            ("Media", 2, 0, 2, 4),
            ("Baja", 1, 1, 2, 4),
            ("Total", 4, 3, 5, 12),
        ])
        pendientes = [n for n, _, p, e in list(libro["Tickets"].values)[1:]
                      if p == "Alta" and e == "En curso"]
        self.assertEqual(pendientes, [4, 10])

    def test_sin_datos(self):
        libro = self.exportar([])
        self.assertEqual(libro["Resumen"]["E7"].value, 0)

    def test_texto_literal(self):
        filas = ejemplo()
        filas[0]["asunto"] = "=2+2"
        filas[1]["asunto"] = "</script><b>hola</b>"
        filas[2]["asunto"] = "https://example.org/soporte"
        libro = self.exportar(filas)
        self.assertEqual(libro["Tickets"]["B2"].data_type, "s")
        self.assertEqual(libro["Tickets"]["B2"].value, "=2+2")
        self.assertIsNone(libro["Tickets"]["B4"].hyperlink)
        self.assertEqual(libro["Tickets"]["B4"].value, filas[2]["asunto"])
        self.assertNotIn("</script><b>", (self.ruta / "index.html").read_text(encoding="utf8"))

    def test_lectura(self):
        base = self.ruta.parent / "tickets.sqlite3"
        db = conectar(base)
        crear(db, "Sesión")
        db.close()
        original = base.read_bytes()
        self.assertEqual(leer(base)[0]["asunto"], "Sesión")
        self.assertEqual(base.read_bytes(), original)

    def test_no_reemplaza(self):
        self.ruta.mkdir()
        with self.assertRaises(FileExistsError):
            generar([], self.ruta)
