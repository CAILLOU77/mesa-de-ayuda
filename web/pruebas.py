"""Pruebas del panel. Desde la raíz del proyecto: python -m web.pruebas"""
import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from reportes import ejemplo, generar


class Panel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        carpeta = Path(tmp.name) / "demo"
        generar(ejemplo(), carpeta)
        cls.url = (carpeta / "index.html").as_uri()
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page()
        self.addCleanup(self.page.close)
        self.page.goto(self.url)
        self.filas = self.page.locator("tbody tr")
        self.estado = self.page.get_by_role("status")

    def test_carga(self):
        expect(self.filas).to_have_count(12)
        expect(self.page.locator("#resumen b")).to_have_text(["4", "3", "5"])

    def test_filtros_combinados(self):
        self.page.get_by_label("Prioridad").select_option(label="Alta")
        self.page.get_by_label("Estado", exact=True).select_option(label="En curso")
        expect(self.filas).to_have_count(2)
        expect(self.page.locator("#resumen b")).to_have_text(["0", "2", "0"])

    def test_acentos(self):
        self.page.get_by_label("Buscar asunto").fill("CONEXION")
        expect(self.filas).to_have_count(1)
        expect(self.filas).to_contain_text("Impresora sin conexión")

    def test_reinicio(self):
        self.page.get_by_label("Buscar asunto").fill("inexistente")
        expect(self.estado).to_have_text("Sin resultados")
        expect(self.filas).to_have_count(0)
        self.page.get_by_role("button", name="Limpiar filtros").click()
        expect(self.filas).to_have_count(12)

    def descargar(self):
        with self.page.expect_download() as descarga:
            self.page.get_by_role("button", name="Descargar selección CSV").click()
        with descarga.value.path().open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def test_exporta_solo_seleccion(self):
        self.page.get_by_label("Prioridad").select_option(label="Alta")
        self.page.get_by_label("Estado", exact=True).select_option(label="En curso")
        filas = self.descargar()
        self.assertEqual([f["ID"] for f in filas], ["4", "10"])
        self.assertTrue(all(f["Estado"] == "En curso" for f in filas))
        self.page.get_by_role("button", name="Limpiar filtros").click()
        self.assertEqual(len(self.descargar()), 12)

    def test_exportacion_sin_resultados(self):
        self.page.get_by_label("Buscar asunto").fill("noexiste")
        expect(self.page.locator("#exportar")).to_be_disabled()
        expect(self.page.locator("#vacio")).to_be_visible()

    def test_exportacion_texto(self):
        with TemporaryDirectory() as tmp:
            carpeta = Path(tmp) / "ejemplo"
            filas = ejemplo()[:2]
            filas[0]["asunto"] = 'Aviso, "Sesión caducada"'
            filas[1]["asunto"] = "=2+2"
            generar(filas, carpeta)
            self.page.goto((carpeta / "index.html").as_uri())
            salida = self.descargar()
            self.assertEqual(salida[0]["Asunto"], filas[0]["asunto"])
            self.assertEqual(salida[1]["Asunto"], "'=2+2")
            self.assertEqual(salida[0]["Prioridad"], "alta")

    def test_movil(self):
        self.page.set_viewport_size({"width": 360, "height": 740})
        expect(self.filas).to_have_count(12)
        self.assertTrue(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
