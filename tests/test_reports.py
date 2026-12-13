"""Pruebas de report, export y migrate agents."""

import unittest
from unittest import mock

from helpers import CoworkTestCase, cowork


class ReportTest(CoworkTestCase):

    def setUp(self):
        super().setUp()
        self.run_ok("init", "Prueba")

    def test_sin_sesiones(self):
        self.assertIn("No hay sesiones cerradas", self.run_ok("report"))

    def test_global_usa_tiempo_neto_y_solo_cerradas(self):
        self.run_ok("start")
        self.advance(50)
        self.run_ok("pause")
        self.advance(10)
        self.run_ok("end")
        self.run_ok("start")                     # abierta: no cuenta
        self.advance(500)
        out = self.run_ok("report")
        self.assertRegex(out, r"Sesiones : 1\b")
        self.assertRegex(out, r"Minutos  : 50\.0")

    def test_model_reparte_en_partes_iguales(self):
        self.session("A, B", "[m1], [m2, m3]", minutes=60)
        self.session("A", "m1", minutes=30)
        self.session(minutes=10)
        self.assertEqual(self.report_rows("--model"), {
            "m1": (2, 50.0), "m2": (1, 20.0), "m3": (1, 20.0), "—": (1, 10.0),
            "TOTAL": (3, 100.0)})

    def test_model_full_da_el_tiempo_completo(self):
        self.session("A", "[m1, m2]", minutes=60)
        self.assertEqual(self.report_rows("--model", "--full"), {
            "m1": (1, 60.0), "m2": (1, 60.0), "TOTAL": (1, 60.0)})

    def test_por_proyecto_y_mes(self):
        self.session(minutes=60)
        self.go_to("otro")
        self.advance(60 * 24 * 31)
        self.session(minutes=30)
        self.assertEqual(self.report_rows("--project", "--month"), {
            "Prueba | 2026-01": (1, 60.0), "otro | 2026-02": (1, 30.0),
            "TOTAL": (2, 90.0)})

    def test_this_solo_el_proyecto_actual(self):
        self.session(minutes=60)
        self.go_to("otro")
        self.session("B", "m2", minutes=30)
        out = self.run_ok("report", "--this")
        self.assertIn("Minutos totales  : 30.0", out)
        self.assertIn("B (m2) (30m)", out)


class ExportTest(CoworkTestCase):

    def test_genera_worklog(self):
        self.run_ok("init", "Prueba")
        self.session("A, B", "[m1], [m2]", minutes=60)
        self.run_ok("start")                     # abierta: no se exporta
        self.run_ok("export")
        texto = (self.cwd / "WORKLOG.md").read_text(encoding="utf-8")
        self.assertIn("# WORKLOG — Prueba", texto)
        self.assertIn("- Sesiones: 1\n- Minutos: 60.0", texto)
        self.assertIn("- Agentes: A (m1) · B (m2)", texto)
        self.assertIn("- Resumen: listo", texto)

    def test_path(self):
        self.run_ok("init", "Prueba")
        self.run_ok("export", "--path", str(self.tmp / "salida.md"))
        self.assertTrue((self.tmp / "salida.md").exists())
        self.assertFalse((self.cwd / "WORKLOG.md").exists())


class ExportProtegidoTest(CoworkTestCase):
    """Fase 11.5: export no borra un historial que no generó."""

    AJENO = "# WORKLOG\n\nHistorial escrito a mano con `cowork export` en el texto.\n"

    def setUp(self):
        super().setUp()
        self.run_ok("init", "Prueba")
        self.worklog = self.cwd / "WORKLOG.md"

    def texto(self):
        return self.worklog.read_text(encoding="utf-8")

    def copias(self):
        return list(self.cwd.glob("*.bak-*"))

    def escribir_ajeno(self):
        self.worklog.write_text(self.AJENO, encoding="utf-8")

    def test_no_existe_se_crea_aunque_no_haya_sesiones(self):
        self.run_ok("export")
        self.assertIn("- Sesiones: 0", self.texto())

    def test_propio_con_sesiones_se_actualiza_sin_copia(self):
        self.session()
        self.run_ok("export")
        self.session()
        for flags in ([], ["--force"]):
            with self.subTest(flags=flags):
                self.run_ok("export", *flags)
                self.assertIn("- Sesiones: 2", self.texto())
                self.assertEqual(self.copias(), [])

    def test_propio_sin_sesiones_para(self):
        self.session()
        self.run_ok("export")
        self.execute("DELETE FROM session_agents")
        self.execute("DELETE FROM sessions")
        antes = self.texto()
        self.assertIn("quedaría vacío", self.run_error("export"))
        self.assertEqual(self.texto(), antes)
        self.run_ok("export", "--force")
        self.assertEqual(self.copias()[0].read_text(encoding="utf-8"), antes)

    def test_ajeno_para_con_y_sin_sesiones(self):
        self.escribir_ajeno()
        for _ in range(2):
            out = self.run_error("export")
            self.assertIn("no lo generó cowork", out)
            self.assertIn("--force", out)
            self.assertEqual(self.texto(), self.AJENO)
            self.session()
        self.assertEqual(self.copias(), [])

    def test_ajeno_en_otra_codificacion_para(self):
        contenido = "Sesión\n".encode("utf-16")
        self.worklog.write_bytes(contenido)
        self.run_error("export")
        self.assertEqual(self.worklog.read_bytes(), contenido)

    def test_path_tambien_esta_protegido(self):
        destino = self.tmp / "notas.md"
        destino.write_text(self.AJENO, encoding="utf-8")
        self.session()
        self.run_error("export", "--path", str(destino))
        self.assertEqual(destino.read_text(encoding="utf-8"), self.AJENO)
        self.assertIn("es una carpeta", self.run_error("export", "--path", str(self.tmp)))

    def test_force_guarda_copia_y_reemplaza(self):
        self.escribir_ajeno()
        self.session()
        self.run_ok("export", "--force")
        self.assertIn("- Sesiones: 1", self.texto())
        copia, = self.copias()
        self.assertRegex(copia.name, r"^WORKLOG\.md\.bak-\d{8}-\d{6}$")
        self.assertEqual(copia.read_text(encoding="utf-8"), self.AJENO)

    def test_sin_copia_no_reemplaza(self):
        self.escribir_ajeno()
        with mock.patch.object(cowork, "backup_file", side_effect=FileExistsError("x")):
            self.assertIn("no se pudo guardar la copia", self.run_error("export", "--force"))
        self.assertEqual(self.texto(), self.AJENO)

    def test_status_y_report_avisan_de_historial_ajeno(self):
        aviso = "su historial no está en la BD"
        comandos = (["status"], ["report", "--this"])
        for c in comandos:                       # sin WORKLOG.md
            self.assertNotIn(aviso, self.run_ok(*c))
        self.escribir_ajeno()
        for c in comandos:
            self.assertIn(aviso, self.run_ok(*c))
        self.run_ok("start")                     # abierta: aún sin cerradas
        self.assertIn(aviso, self.run_ok("status"))
        self.run_ok("end")
        for c in comandos:                       # ya hay sesiones cerradas
            self.assertNotIn(aviso, self.run_ok(*c))

    def test_status_no_avisa_de_un_export_propio(self):
        self.run_ok("export")
        self.assertNotIn("Aviso", self.run_ok("status"))


class MigrateTest(CoworkTestCase):

    def setUp(self):
        super().setUp()
        self.run_ok("init", "Prueba")
        # Sesiones como las guardaba una versión anterior a la 0.3.0: solo texto.
        for agent, model in (("A", "m1"), ("A, B", "[m1], [m2]"), ("A, B", "m1"), (None, None)):
            self.execute(
                "INSERT INTO sessions (project_id, agent, model, start_at, end_at) VALUES "
                "(1, ?, ?, '2026-01-02T09:00:00-05:00', '2026-01-02T10:00:00-05:00')",
                agent, model)

    def copias(self):
        return list(self.db.parent.glob("worklog.db.bak-*"))

    def test_vista_previa_no_escribe(self):
        antes = self.dump()
        out = self.run_ok("migrate", "agents")
        self.assertIn("Filas a crear      : 3", out)
        self.assertEqual(self.dump(), antes)
        self.assertEqual(self.copias(), [])

    def test_apply_migra_una_sola_vez(self):
        total = self.report_rows("--model")["TOTAL"]
        self.run_ok("migrate", "agents", "--apply")
        self.assertEqual(
            self.query("SELECT session_id, agent, model, position FROM session_agents ORDER BY id"),
            [(1, "A", "m1", 1), (2, "A", "m1", 1), (2, "B", "m2", 2)])   # la 3 es ambigua
        self.assertEqual(len(self.copias()), 1)
        self.assertEqual(self.report_rows("--model")["TOTAL"], total)

        antes = self.dump()
        self.assertIn("Nada que migrar", self.run_ok("migrate", "agents", "--apply"))
        self.assertEqual(self.dump(), antes)


if __name__ == "__main__":
    unittest.main()
