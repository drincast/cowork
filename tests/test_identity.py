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


class CarpetaPersonalTest(CoworkTestCase):
    """Fase 11.5: la carpeta personal no es un proyecto."""

    ESCRITURA = (["init"], ["init", "X"], ["start"], ["start", "--force"])
    CONSULTA = (["status"], ["list"], ["report", "--this"], ["export"])

    def marcar_personal(self):
        """Deja la carpeta personal como la dejaba una versión anterior: con
        marcador y proyecto registrado."""
        self.run_ok("init", "Otro")              # crea la BD
        self.execute("INSERT INTO projects (path, name, created_at, uid) VALUES (?, ?, ?, ?)",
                     str(self.home), "Personal", "2026-01-01T09:00:00-05:00", "uid-personal")
        self.marcador = cowork.write_marker(str(self.home), "uid-personal", "Personal")

    def test_en_la_carpeta_personal_sin_marcador(self):
        self.go_to("home")
        for c in self.ESCRITURA:
            with self.subTest(c=c):
                self.assertIn("no es un proyecto", self.run_error(*c))
        self.assertFalse((self.home / ".cowork").exists())
        self.assertFalse(self.db.exists())

    def test_marcador_personal_para_al_escribir(self):
        self.marcar_personal()
        uid = self.query("SELECT uid FROM projects WHERE name = 'Otro'")[0][0]
        for carpeta in ("home", "home/repos/nuevo"):
            self.go_to(carpeta)
            for c in (*self.ESCRITURA, ["init", "--link", uid]):
                with self.subTest(carpeta=carpeta, c=c):
                    self.assertIn(str(self.marcador), self.run_error(*c))
        self.assertFalse((self.cwd / ".cowork").exists())

    def test_consultas_avisan_y_siguen(self):
        self.marcar_personal()
        self.go_to("home/repos/nuevo")
        for c in self.CONSULTA:
            with self.subTest(c=c):
                out = self.run_ok(*c)
                self.assertIn(f"{self.marcador}", out)
        self.assertNotIn("Aviso", self.run_ok("report"))     # global: no usa el proyecto

    def test_proyecto_con_su_marcador_no_se_ve_afectado(self):
        self.marcar_personal()
        self.go_to("home/repos/propio")
        cowork.write_marker(str(self.cwd), "uid-propio", "Propio")
        self.go_to("home/repos/propio/src")
        self.run_ok("start")
        self.assertNotIn("Aviso", self.run_ok("status"))
        self.assertEqual(self.query(
            "SELECT p.uid FROM sessions s JOIN projects p ON p.id = s.project_id"),
            [("uid-propio",)])

    def test_al_borrar_el_marcador_funciona(self):
        self.marcar_personal()
        self.go_to("home/repos/nuevo")
        self.marcador.unlink()
        self.run_ok("start")
        self.assertIn("Proyecto  : nuevo", self.run_ok("status"))

    def test_db_path_no_guarda_nada(self):
        self.go_to("home")
        nueva = self.tmp / "nueva.db"
        self.run_error("init", "--db-path", str(nueva))
        self.assertFalse(nueva.exists())
        self.assertFalse(cowork.get_config_path().exists())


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
