import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tickets import cambiar, conectar, crear, historial, listar, obtener


class MesaTest(unittest.TestCase):
    def setUp(self):
        self.db = conectar(":memory:")
        self.addCleanup(self.db.close)
        self.n = crear(self.db, "  Falló  la conexión  ")

    def test_alta(self):
        t = obtener(self.db, self.n)
        self.assertEqual((t["asunto"], t["prioridad"], t["estado"]),
                         ("Falló la conexión", "media", "abierto"))

    def test_limites(self):
        crear(self.db, "x" * 120)
        for asunto in [" ", "x" * 121]:
            with self.assertRaises(ValueError):
                crear(self.db, asunto)
        self.assertEqual(len(listar(self.db)), 2)

    def test_prioridad_invalida(self):
        with self.assertRaises(ValueError):
            crear(self.db, "Error", "urgente")

    def test_orden(self):
        for p in ["baja", "alta", "alta"]:
            crear(self.db, "Consulta", p)
        self.assertEqual([t["id"] for t in listar(self.db)], [3, 4, 1, 2])

    def test_filtro(self):
        cambiar(self.db, self.n, "en_curso", "Revisión")
        self.assertEqual(listar(self.db, "abierto"), [])
        self.assertEqual(len(listar(self.db, "en_curso")), 1)

    def test_reapertura(self):
        for estado in ["en_curso", "resuelto", "abierto"]:
            cambiar(self.db, self.n, estado, "Nota")
        self.assertEqual([e["estado"] for e in historial(self.db, self.n)],
                         ["abierto", "en_curso", "resuelto", "abierto"])

    def test_salto_rechazado(self):
        with self.assertRaises(ValueError):
            cambiar(self.db, self.n, "resuelto", "Sin revisar")
        self.assertEqual(len(historial(self.db, self.n)), 1)
        self.assertEqual(obtener(self.db, self.n)["estado"], "abierto")

    def test_nota_vacia(self):
        with self.assertRaises(ValueError):
            cambiar(self.db, self.n, "en_curso", "  ")

    def test_nota_se_normaliza_en_historial(self):
        cambiar(self.db, self.n, "en_curso", "  Revisé   el archivo  ")
        self.assertEqual(historial(self.db, self.n)[-1]["nota"], "Revisé el archivo")

    def test_inexistente(self):
        with self.assertRaises(ValueError):
            historial(self.db, 99)

    def test_rollback(self):
        with patch("tickets.registrar", side_effect=sqlite3.OperationalError):
            with self.assertRaises(sqlite3.OperationalError):
                cambiar(self.db, self.n, "en_curso", "Revisión")
        self.assertEqual(obtener(self.db, self.n)["estado"], "abierto")
        self.assertEqual(len(historial(self.db, self.n)), 1)

    def test_persistencia(self):
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "test.sqlite3"
            db = conectar(ruta)
            n = crear(db, "Error en 'Mi cuenta'")
            db.close()
            db = conectar(ruta)
            self.addCleanup(db.close)
            self.assertEqual(obtener(db, n)["asunto"], "Error en 'Mi cuenta'")
            self.assertEqual(len(historial(db, n)), 1)
