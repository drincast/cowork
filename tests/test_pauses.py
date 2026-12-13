"""Pruebas de pausas: pause, resume y duración neta (Fase 7)."""

import unittest

from helpers import CoworkTestCase


class PausesTest(CoworkTestCase):

    def setUp(self):
        super().setUp()
        self.run_ok("init", "Prueba")

    def test_varias_pausas_no_cuentan(self):
        self.run_ok("start")
        for _ in range(2):
            self.advance(30)
            self.run_ok("pause", "reunión")
            self.advance(15)
            self.run_ok("resume")
        out = self.run_ok("end")
        self.assertIn("(60.0 min)", out)         # 90 en total - 30 pausados
        self.assertIn("Pausado  : 30m", out)

    def test_end_cierra_la_pausa_activa(self):
        self.run_ok("start")
        self.advance(40)
        self.run_ok("pause")
        self.advance(20)
        out = self.run_ok("end")
        self.assertIn("(40.0 min)", out)
        self.assertIn("había una pausa activa", out)
        self.assertEqual(self.query("SELECT resume_at FROM session_pauses"),
                         [("2026-01-10T10:00:00-05:00",)])

    def test_force_cierra_la_pausa_activa(self):
        self.run_ok("start")
        self.advance(40)
        self.run_ok("pause")
        self.advance(20)
        self.assertIn("(40 min)", self.run_ok("start", "--force"))
        self.assertEqual(self.query("SELECT resume_at FROM session_pauses"),
                         [("2026-01-10T10:00:00-05:00",)])

    def test_status_en_pausa(self):
        self.run_ok("start")
        self.advance(40)
        self.run_ok("pause", "almuerzo")
        self.advance(20)
        out = self.run_ok("status")
        self.assertIn("EN PAUSA", out)
        self.assertIn("desde 09:40 — almuerzo", out)
        self.assertIn("neto: 40m", out)

    def test_usos_invalidos(self):
        self.run_error("pause")                  # sin sesión
        self.run_error("resume")
        self.run_ok("start")
        self.run_error("resume")                 # sin pausa
        self.run_ok("pause")
        self.run_error("pause")                  # ya pausada


if __name__ == "__main__":
    unittest.main()
