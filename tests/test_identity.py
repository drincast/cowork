"""Pruebas de identidad del proyecto: marcador .cowork, remoto git y ruta."""

import json
import shutil
import subprocess
import unittest

from helpers import REAL_GIT_REMOTE, CoworkTestCase, cowork


class IdentidadTest(CoworkTestCase):

    def proyectos(self):
        return self.query("SELECT name FROM projects ORDER BY id")

    def test_marcador_identifica_al_mover_la_carpeta(self):
        self.run_ok("init", "Prueba")
        marcador = self.cwd / ".cowork"
        self.assertEqual(json.loads(marcador.read_text(encoding="utf-8"))["name"], "Prueba")
        shutil.copy(marcador, self.go_to("otro-disco"))
        self.assertIn("identidad por marcador", self.run_ok("init"))
        self.assertEqual(self.proyectos(), [("Prueba",)])

    def test_marcador_vale_en_subcarpetas(self):
        self.run_ok("init", "Prueba")
        self.run_ok("start")
        self.go_to("proyecto/src/api")
        self.assertIn("ABIERTA", self.run_ok("status"))

    def test_remoto_identifica_sin_marcador(self):
        self.remote = "https://github.com/a/b"
        self.run_ok("init", "Prueba")
        self.go_to("otro-clon")
        self.assertIn("identidad por remoto git", self.run_ok("init"))
        self.assertEqual(self.proyectos(), [("Prueba",)])

    def test_ruta_es_el_ultimo_recurso(self):
        self.run_ok("init", "Prueba")
        (self.cwd / ".cowork").unlink()
        self.assertIn("identidad por ruta", self.run_ok("init"))
        self.assertEqual(self.proyectos(), [("Prueba",)])

    def test_marcador_danado_no_rompe(self):
        self.run_ok("init", "Prueba")
        (self.cwd / ".cowork").write_text("{roto", encoding="utf-8")
        self.run_ok("status")

    def test_link_con_uid_corto(self):
        self.run_ok("init", "Prueba")
        uid = self.query("SELECT uid FROM projects")[0][0]
        self.go_to("copia")
        self.run_error("init", "--link", "no-existe")
        self.run_ok("init", "--link", uid[:8])
        self.run_ok("start")
        self.assertEqual(self.proyectos(), [("Prueba",)])

    def test_nombre_repetido_avisa(self):
        self.run_ok("init", "Prueba")
        self.go_to("otro")
        self.assertIn("ya existe otro proyecto", self.run_ok("init", "Prueba"))
        self.assertEqual(len(self.proyectos()), 2)


class RemotoGitTest(CoworkTestCase):

    def test_https_y_ssh_son_el_mismo_repo(self):
        for url in ("https://github.com/User/Repo.git", "git@github.com:User/Repo.git",
                    "https://github.com/user/repo/"):
            with self.subTest(url=url):
                self.assertEqual(cowork.normalize_remote(url), "https://github.com/user/repo")

    @unittest.skipUnless(shutil.which("git"), "requiere git")
    def test_lee_el_remoto_real(self):
        subprocess.run(["git", "init", "-q", str(self.cwd)], check=True)
        self.assertIsNone(REAL_GIT_REMOTE(str(self.cwd)))
        subprocess.run(["git", "-C", str(self.cwd), "remote", "add", "origin",
                        "git@github.com:User/Repo.git"], check=True)
        self.assertEqual(REAL_GIT_REMOTE(str(self.cwd)), "https://github.com/user/repo")


if __name__ == "__main__":
    unittest.main()
