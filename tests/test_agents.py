"""Pruebas de edición de agentes de una sesión (Fase 10).

Usan una BD temporal aislada (WORKLOG_HOME); nunca tocan la BD real.
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cowork  # noqa: E402


class TextoTest(unittest.TestCase):

    def test_ida_y_vuelta(self):
        for agent, model in [
            (None, None),
            ("A", None),
            ("A", "[m1]"),
            ("A", "[m1, m2]"),
            ("A, B", None),
            ("A, B", "[m1], [m2, m3]"),
            ("A, B", "[], [m2]"),
        ]:
            with self.subTest(agent=agent, model=model):
                pairs = cowork.parse_participants(agent, model)[1]
                self.assertEqual(cowork.participants_to_text(pairs), (agent, model))


class AgentsTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        proyecto = Path(tmp.name) / "proyecto"
        proyecto.mkdir()
        for p in (
            mock.patch.dict(os.environ, {"WORKLOG_HOME": str(Path(tmp.name) / "datos")}),
            mock.patch.object(cowork, "current_path", lambda: str(proyecto)),
            mock.patch.object(cowork, "git_remote", lambda d: None),
            mock.patch.object(cowork, "find_marker", self._marker(proyecto)),
        ):
            p.start()
            self.addCleanup(p.stop)
        # `with conn` no cierra la conexión; en Windows eso impediría borrar la BD.
        abrir = cowork.open_db

        def abrir_y_cerrar_al_final(*args, **kwargs):
            conn = abrir(*args, **kwargs)
            self.addCleanup(conn.close)
            return conn

        p = mock.patch.object(cowork, "open_db", abrir_y_cerrar_al_final)
        p.start()
        self.addCleanup(p.stop)
        self.run_ok("init", "Prueba")

    @staticmethod
    def _marker(proyecto):
        # Solo el marcador del proyecto temporal, sin subir a carpetas reales.
        original = cowork.find_marker
        return lambda start: (
            original(str(proyecto)) if (proyecto / ".cowork").exists() else (None, None)
        )

    def run_cli(self, *argv):
        out = io.StringIO()
        code = 0
        args = cowork.build_parser().parse_args(argv)
        with contextlib.redirect_stdout(out):
            try:
                args.func(args)
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def run_ok(self, *argv):
        code, out = self.run_cli(*argv)
        self.assertEqual(code, 0, out)
        return out

    def run_error(self, *argv):
        antes = self.volcado()
        code, out = self.run_cli(*argv)
        self.assertEqual(code, 1, out)
        self.assertEqual(self.volcado(), antes, "un error no debe escribir")
        return out

    def query(self, sql, *params):
        conn = cowork.open_db()
        try:
            return [tuple(r) for r in conn.execute(sql, params)]
        finally:
            conn.close()

    def volcado(self):
        return (self.query("SELECT * FROM sessions"),
                self.query("SELECT * FROM session_agents"))

    def assertPairs(self, pairs, sid=1):
        """Los pares son los esperados y ambas tablas coinciden."""
        self.assertEqual(
            self.query("SELECT agent, model, position FROM session_agents "
                       "WHERE session_id = ? ORDER BY position, id", sid), pairs)
        agent, model = self.query("SELECT agent, model FROM sessions WHERE id = ?", sid)[0]
        self.assertEqual(cowork.parse_participants(agent, model)[1], pairs)

    # --- agent: sesión abierta ---------------------------------------------

    def test_add_a_individual(self):
        self.run_ok("start")
        self.run_ok("agent", "add", "Claude ai", "m1")
        self.assertPairs([("Claude ai", "m1", 1)])

    def test_add_modelo_a_agente_existente(self):
        self.run_ok("start", "Claude ai, B", "[m1], [x]")
        self.run_ok("agent", "add", "claude AI", "m2")
        self.assertPairs([("Claude ai", "m1", 1), ("Claude ai", "m2", 1), ("B", "x", 2)])

    def test_add_modelo_sustituye_sin_modelo(self):
        self.run_ok("start", "A")
        self.run_ok("agent", "add", "A", "m1")
        self.assertPairs([("A", "m1", 1)])

    def test_add_repetido_no_escribe(self):
        self.run_ok("start", "A", "m1")
        antes = self.volcado()
        self.assertIn("Ya estaba", self.run_ok("agent", "add", "A", "m1"))
        self.assertEqual(self.volcado(), antes)

    def test_edit(self):
        self.run_ok("start", "A, B", "[m1], [m2]")
        self.run_ok("agent", "edit", "1", "--model", "m8, m9")
        self.run_ok("agent", "edit", "2", "--name", "C")
        self.assertPairs([("A", "m8", 1), ("A", "m9", 1), ("C", "m2", 2)])
        self.run_ok("agent", "edit", "1", "--model", "")
        self.assertPairs([("A", None, 1), ("C", "m2", 2)])

    def test_edit_invalido(self):
        self.run_ok("start", "A, B", "[m1], [m2]")
        self.run_error("agent", "edit", "1")
        self.run_error("agent", "edit", "9", "--name", "X")
        self.run_error("agent", "edit", "1", "--name", "X, Y")
        self.run_error("agent", "edit", "1", "--name", "b")

    def test_remove_renumera(self):
        self.run_ok("start", "A, B", "[m1], [m2, m3]")
        self.run_ok("agent", "remove", "1")
        self.assertPairs([("B", "m2", 1), ("B", "m3", 1)])

    def test_remove_modelo(self):
        self.run_ok("start", "A", "[m1, m2]")
        self.run_ok("agent", "remove", "1", "--model", "m1")
        self.run_error("agent", "remove", "1", "--model", "m1")
        self.run_ok("agent", "remove", "1", "--model", "m2")
        self.assertPairs([("A", None, 1)])

    def test_remove_ultimo_deja_individual(self):
        self.run_ok("start", "A", "m1")
        self.assertIn("individual", self.run_ok("agent", "remove", "1"))
        self.assertPairs([])

    def test_set_y_clear(self):
        self.run_ok("start", "A", "m1")
        self.run_ok("agent", "set", "B, C", "[m2], [m3, m4]")
        self.assertPairs([("B", "m2", 1), ("C", "m3", 2), ("C", "m4", 2)])
        self.run_error("agent", "set", "B, C", "m2")
        self.run_error("agent", "set", "")
        self.run_ok("agent", "clear")
        self.assertPairs([])

    def test_conserva_added_at(self):
        self.run_ok("start", "A", "m1")
        with mock.patch.object(cowork, "now_iso", lambda: "2030-01-01T00:00:00-05:00"):
            self.run_ok("agent", "add", "B", "m2")
        fechas = dict(self.query("SELECT agent, added_at FROM session_agents"))
        self.assertNotEqual(fechas["A"], fechas["B"])
        self.assertEqual(fechas["B"], "2030-01-01T00:00:00-05:00")

    # --- agent: sesión cerrada y datos antiguos ----------------------------

    def test_cerrada_requiere_session(self):
        self.run_ok("start", "A", "m1")
        self.run_ok("end", "listo")
        self.assertIn("--session 1", self.run_error("agent", "clear"))
        self.run_error("agent", "clear", "--session", "99")
        self.run_ok("agent", "clear", "--session", "1")
        self.assertPairs([])
        self.assertEqual(self.query("SELECT summary FROM sessions"), [("listo",)])

    def _sql(self, sql):
        conn = cowork.open_db()
        conn.execute(sql)
        conn.commit()
        conn.close()

    def test_sin_filas_parte_del_texto(self):
        self.run_ok("start", "A", "m1")
        self._sql("DELETE FROM session_agents")
        self.run_ok("agent", "add", "B", "m2")
        self.assertPairs([("A", "m1", 1), ("B", "m2", 2)])

    def test_texto_ambiguo_solo_set_o_clear(self):
        self.run_ok("start", "A", "m1")
        self._sql("DELETE FROM session_agents")
        self._sql("UPDATE sessions SET agent = 'A, B', model = 'm1'")
        self.assertIn("ambiguo", self.run_ok("agent", "list"))
        self.run_error("agent", "add", "C")
        self.run_ok("agent", "set", "A, B", "[m1], []")
        self.assertPairs([("A", "m1", 1), ("B", None, 2)])

    def test_repara_tablas_que_difieren(self):
        self.run_ok("start", "A", "m1")
        self._sql("UPDATE sessions SET agent = '', model = ''")
        self.run_ok("agent", "set", "A", "m1")
        self.assertPairs([("A", "m1", 1)])

    # --- end ---------------------------------------------------------------

    def test_end_sin_opciones_no_cambia_agentes(self):
        self.run_ok("start", "A", "m1")
        self.assertIn("A (m1)", self.run_ok("end", "listo"))
        self.assertPairs([("A", "m1", 1)])

    def test_end_individual(self):
        self.run_ok("start", "Agente X", "m1")
        self.assertIn("individual", self.run_ok("end", "listo", "--individual"))
        self.assertPairs([])
        self.assertNotIn("Agente X", self.run_ok("list"))
        self.assertNotIn("m1", self.run_ok("report", "--model"))

    def test_end_reemplaza(self):
        self.run_ok("start")
        self.run_ok("end", "listo", "--agent", "A, B", "--model", "[m1], [m2]")
        self.assertPairs([("A", "m1", 1), ("B", "m2", 2)])

    def test_end_invalido_no_cierra(self):
        self.run_ok("start", "A", "m1")
        self.run_error("end", "x", "--individual", "--agent", "B")
        self.run_error("end", "x", "--model", "m2")
        self.run_error("end", "x", "--agent", "")
        self.run_error("end", "x", "--agent", "A, B", "--model", "m2")
        self.assertEqual(self.query("SELECT end_at FROM sessions"), [(None,)])


if __name__ == "__main__":
    unittest.main()
