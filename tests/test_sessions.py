"""Pruebas del ciclo de una sesión: start, end, status y list."""

import unittest

from helpers import CoworkTestCase


class SessionsTest(CoworkTestCase):

    def setUp(self):
        super().setUp()
        self.run_ok("init", "Prueba")

    def test_ciclo_completo(self):
        self.run_ok("start", "Claude Code", "m1")
        self.advance(90)
        out = self.run_ok("end", "login terminado")
        self.assertIn("1h 30m (90.0 min)", out)
        self.assertEqual(
            self.query("SELECT agent, model, start_at, end_at, summary, author FROM sessions"),
            [("Claude Code", "m1", "2026-01-10T09:00:00-05:00",
              "2026-01-10T10:30:00-05:00", "login terminado", "drincast")])

    def test_start_sin_agente_es_individual(self):
        self.assertIn("individual", self.run_ok("start"))
        self.assertEqual(self.query("SELECT agent, model FROM sessions"), [(None, None)])
        self.assertEqual(self.query("SELECT * FROM session_agents"), [])
        self.run_ok("end")
        for comando in (["status"], ["list"], ["report", "--model"]):
            self.assertNotIn("None", self.run_ok(*comando))

    def test_start_con_varios_agentes(self):
        self.run_ok("start", "A, B", "[m1], [m2, m3]")
        self.assertEqual(
            self.query("SELECT agent, model, position FROM session_agents ORDER BY id"),
            [("A", "m1", 1), ("B", "m2", 2), ("B", "m3", 2)])

    def test_start_ambiguo_no_abre_sesion(self):
        self.run_error("start", "A, B", "m1")

    def test_una_sola_sesion_abierta(self):
        self.run_ok("start", "A")
        self.assertIn("Ya hay una sesión abierta", self.run_error("start", "B"))

    def test_force_cierra_la_anterior(self):
        self.run_ok("start", "A")
        self.advance(20)
        self.run_ok("start", "B", "--force")
        self.assertEqual(
            self.query("SELECT agent, end_at FROM sessions ORDER BY id"),
            [("A", "2026-01-10T09:20:00-05:00"), ("B", None)])

    def test_force_ambiguo_no_cierra_la_anterior(self):
        self.run_ok("start", "A")
        self.run_error("start", "A, B", "m1", "--force")

    def test_end_sin_sesion_abierta(self):
        self.assertIn("No hay sesión abierta", self.run_error("end"))

    def test_start_sin_init_crea_el_proyecto(self):
        self.go_to("otro")
        self.run_ok("start")
        self.assertEqual(self.query("SELECT name FROM projects ORDER BY id"),
                         [("Prueba",), ("otro",)])

    def test_dos_proyectos_no_se_mezclan(self):
        self.run_ok("start", "Agente uno")
        self.go_to("otro")
        self.run_ok("start", "Agente dos")
        self.assertNotIn("Agente uno", self.run_ok("list"))
        self.run_ok("end")
        self.go_to("proyecto")
        status = self.run_ok("status")
        self.assertIn("ABIERTA", status)
        self.assertIn("Agente uno", status)

    def test_status_sin_proyecto_ni_sesion(self):
        self.assertIn("No hay sesión abierta", self.run_ok("status"))
        self.go_to("otro")
        self.assertIn("No hay proyecto registrado", self.run_ok("status"))

    def test_status_muestra_la_ultima_sesion(self):
        self.session("A", minutes=45)
        self.assertIn("Última sesión: 2026-01-10 09:00 (45.0 min)", self.run_ok("status"))

    def test_list_mas_recientes_primero_y_limite(self):
        for agente in ("Uno", "Dos", "Tres"):
            self.session(agente, minutes=10)
        out = self.run_ok("list", "-n", "2")
        self.assertNotIn("Uno", out)
        self.assertLess(out.index("Tres"), out.index("Dos"))

    def test_duracion_entre_offsets_distintos(self):
        self.run_ok("start")
        self.execute("UPDATE sessions SET start_at = '2026-01-10T13:30:00+00:00'")
        self.assertIn("30.0 min", self.run_ok("end"))   # 08:30-05:00 → 09:00-05:00


if __name__ == "__main__":
    unittest.main()
