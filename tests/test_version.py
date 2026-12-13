"""Pruebas de la versión visible (Fase 8) y del programa como proceso real."""

import os
import subprocess
import sys
import unittest

from helpers import ROOT, CoworkTestCase, cowork

LINEA = f"cowork version {cowork.__version__}"


class VersionTest(CoworkTestCase):

    def test_version_y_ayuda(self):
        self.assertEqual(self.run_ok("--version").strip(), LINEA)
        self.assertEqual(self.run_ok("-h").splitlines()[0], LINEA)

    def test_status_la_muestra_en_cualquier_estado(self):
        self.run_ok("init", "Prueba")
        pasos = ([], ["start"], ["pause"], ["end"])
        for paso in pasos:
            with self.subTest(paso=paso):
                if paso:
                    self.run_ok(*paso)
                self.assertEqual(self.run_ok("status").splitlines()[0], LINEA)

    def test_programa_como_proceso(self):
        # El resto de pruebas llama a las funciones; esta ejecuta cowork.py de
        # verdad (main, códigos de salida y acentos en la consola).
        def cowork_py(*args):
            return subprocess.run(
                [sys.executable, str(ROOT / "cowork.py"), *args], cwd=self.cwd,
                env={**os.environ, "GIT_CEILING_DIRECTORIES": str(self.tmp),
                     "PYTHONIOENCODING": "utf-8"},
                capture_output=True, encoding="utf-8")

        self.assertEqual(cowork_py("init", "Programación").returncode, 0)
        self.assertEqual(cowork_py("start", "Claude Code").returncode, 0)
        self.assertIn("Programación", cowork_py("status").stdout)
        self.assertEqual(cowork_py("end").returncode, 0)
        self.assertEqual(cowork_py("end").returncode, 1)


if __name__ == "__main__":
    unittest.main()
