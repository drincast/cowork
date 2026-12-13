"""Pruebas de la BD: ubicación por capas, BD ausente y migración del esquema."""

import os
import sqlite3
import unittest

from helpers import CoworkTestCase, cowork


class UbicacionTest(CoworkTestCase):

    def test_orden_de_las_capas(self):
        # De menor a mayor prioridad; cada paso agrega una capa que gana.
        del os.environ["WORKLOG_HOME"]
        por_defecto = self.home / ".worklog" / "worklog.db"
        self.assertEqual(cowork.resolve_db(), (por_defecto, "default"))

        en_config = self.tmp / "disco" / "mi.db"
        self.run_ok("config", "set-db", str(en_config))
        self.assertEqual(cowork.resolve_db(), (en_config, "config.json"))

        os.environ["WORKLOG_HOME"] = str(self.tmp / "datos")
        self.assertEqual(cowork.resolve_db(),
                         (self.tmp / "datos" / "worklog.db", "WORKLOG_HOME"))

        explicita = self.tmp / "otra.db"
        cowork._DB_OVERRIDE = str(explicita)
        self.assertEqual(cowork.resolve_db(), (explicita, "--db"))

    def test_config_json_danado_usa_el_default(self):
        del os.environ["WORKLOG_HOME"]
        carpeta = self.home / ".worklog"
        carpeta.mkdir()
        (carpeta / "config.json").write_text("{roto", encoding="utf-8")
        self.assertEqual(cowork.resolve_db()[1], "default")

    def test_bd_ausente_avisa_y_no_la_crea(self):
        for comando in (["start"], ["end"], ["status"], ["list"], ["report"], ["export"]):
            with self.subTest(comando=comando):
                self.assertIn("no está disponible", self.run_error(*comando))
                self.assertFalse(self.db.exists())

    def test_init_db_path_crea_y_guarda_la_ruta(self):
        del os.environ["WORKLOG_HOME"]
        destino = self.tmp / "usb" / "worklog.db"
        self.run_ok("init", "Prueba", "--db-path", str(destino))
        self.assertTrue(destino.exists())
        self.assertEqual(cowork.resolve_db(), (destino, "config.json"))


class EsquemaTest(CoworkTestCase):

    def test_migra_una_bd_antigua_sin_perder_datos(self):
        # Esquema de la Fase 1: sin uid y con sessions.agent NOT NULL.
        self.db.parent.mkdir()
        conn = sqlite3.connect(self.db)
        conn.executescript("""
            CREATE TABLE projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL, created_at TEXT NOT NULL, description TEXT);
            CREATE TABLE sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL REFERENCES projects(id),
                author TEXT NOT NULL DEFAULT 'drincast', agent TEXT NOT NULL, model TEXT,
                start_at TEXT NOT NULL, end_at TEXT, summary TEXT);
        """)
        conn.execute("INSERT INTO projects VALUES (1, ?, 'Viejo', '2026-01-01', NULL)",
                     (str(self.cwd),))
        conn.execute("INSERT INTO sessions VALUES (7, 1, 'drincast', 'A', 'm1', "
                     "'2026-01-02T09:00:00-05:00', '2026-01-02T10:00:00-05:00', 'hecho')")
        conn.commit()
        conn.close()

        self.assertIn("A (m1)", self.run_ok("list"))
        self.assertTrue(self.query("SELECT uid FROM projects")[0][0])
        self.assertEqual(self.query("SELECT id, agent, summary FROM sessions"),
                         [(7, "A", "hecho")])
        self.assertEqual(self.query("PRAGMA user_version"), [(cowork.SCHEMA_VERSION,)])
        self.run_ok("start")                     # agent ya admite NULL

        antes = self.dump()
        self.run_ok("list")                      # abrir otra vez no cambia nada
        self.assertEqual(self.dump(), antes)

    def test_esquema_mas_nuevo_solo_permite_leer(self):
        self.run_ok("init", "Prueba")
        self.execute("PRAGMA user_version = 99")
        self.assertIn("esquema más nuevo", self.run_error("start"))
        self.assertIn("Aviso", self.run_ok("status"))


if __name__ == "__main__":
    unittest.main()
