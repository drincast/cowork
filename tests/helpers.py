"""Base común de las pruebas: entorno aislado para ejecutar comandos de cowork.

Guía de uso: docs/guides/automated-tests.md
"""

import contextlib
import io
import os
import re
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import cowork  # noqa: E402

# Referencia a la función real, para las pruebas que necesitan git de verdad.
REAL_GIT_REMOTE = cowork.git_remote


class CoworkTestCase(unittest.TestCase):
    """Cada prueba recibe carpetas, BD y reloj propios. Nunca toca la BD real.

    self.tmp      carpeta temporal de la prueba (se borra al terminar)
    self.cwd      carpeta "actual" para cowork; cámbiala con go_to()
    self.remote   remoto git simulado (None = sin remoto)
    self.clock    hora simulada; avánzala con advance()
    """

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.home = self.tmp / "home"
        self.home.mkdir()
        self.cwd = self.go_to("proyecto")
        self.remote = None
        self.clock = datetime.fromisoformat("2026-01-10T09:00:00-05:00")

        # HOME y USERPROFILE también: aunque una prueba quite WORKLOG_HOME,
        # ~/.worklog apunta a la carpeta temporal.
        self._patch(mock.patch.dict(os.environ, {
            "WORKLOG_HOME": str(self.tmp / "datos"),
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
        }))
        self._patch(mock.patch.object(cowork, "_DB_OVERRIDE", None))
        self._patch(mock.patch.object(cowork, "current_path", lambda: str(self.cwd)))
        self._patch(mock.patch.object(cowork, "git_remote", lambda d: self.remote))
        self._patch(mock.patch.object(
            cowork, "now_iso", lambda: self.clock.isoformat(timespec="seconds")))
        self._patch(mock.patch.object(cowork, "find_marker", self._find_marker()))
        self._patch(mock.patch.object(sqlite3, "connect", self._connect()))

    def _patch(self, patcher):
        patcher.start()
        self.addCleanup(patcher.stop)

    def _find_marker(self):
        """find_marker real, pero ignora marcadores de fuera de la carpeta temporal."""
        real = cowork.find_marker

        def find(start):
            data, path = real(start)
            if path is not None and self.tmp not in path.parents:
                return None, None
            return data, path
        return find

    def _connect(self):
        """sqlite3.connect que cierra la conexión al final (Windows no deja borrar
        una BD abierta) y no espera al disco, para que las pruebas sean rápidas."""
        real = sqlite3.connect

        def connect(*args, **kwargs):
            conn = real(*args, **kwargs)
            self.addCleanup(conn.close)
            conn.execute("PRAGMA synchronous = OFF")
            return conn
        return connect

    # --- preparar el escenario ---------------------------------------------

    def go_to(self, name):
        """Cambia a la carpeta `name` (la crea si no existe) y la devuelve."""
        self.cwd = self.tmp / name
        self.cwd.mkdir(parents=True, exist_ok=True)
        return self.cwd

    def advance(self, minutes):
        """Avanza el reloj simulado."""
        self.clock += timedelta(minutes=minutes)

    def session(self, *start_args, minutes=60):
        """Registra una sesión cerrada de `minutes` minutos."""
        self.run_ok("start", *start_args)
        self.advance(minutes)
        self.run_ok("end", "listo")

    # --- ejecutar comandos -------------------------------------------------

    def run_cli(self, *argv):
        """Ejecuta `cowork <argv>`. Devuelve (código de salida, texto mostrado)."""
        out = io.StringIO()
        code = 0
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                args = cowork.build_parser().parse_args(argv)
                cowork._DB_OVERRIDE = args.db
                args.func(args)
            except SystemExit as e:
                code = e.code or 0
        return code, out.getvalue()

    def run_ok(self, *argv):
        """Ejecuta un comando que debe funcionar y devuelve su texto."""
        code, out = self.run_cli(*argv)
        self.assertEqual(code, 0, out)
        return out

    def run_error(self, *argv):
        """Ejecuta un comando que debe fallar sin escribir nada en la BD."""
        before = self.dump()
        code, out = self.run_cli(*argv)
        self.assertEqual(code, 1, out)
        self.assertEqual(self.dump(), before, "un error no debe escribir en la BD")
        return out

    # --- mirar la BD -------------------------------------------------------

    @property
    def db(self):
        return cowork.get_db_path()

    def query(self, sql, *params):
        """Filas de una consulta, como lista de tuplas."""
        conn = sqlite3.connect(self.db)
        try:
            return conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    def execute(self, sql, *params):
        """Modifica la BD directamente, para simular datos antiguos o dañados."""
        conn = sqlite3.connect(self.db)
        try:
            conn.execute(sql, params)
            conn.commit()
        finally:
            conn.close()

    def dump(self):
        """Contenido completo de la BD (None si no existe)."""
        if not self.db.exists():
            return None
        conn = sqlite3.connect(self.db)
        try:
            return list(conn.iterdump())
        finally:
            conn.close()

    # --- leer reportes -----------------------------------------------------

    def report_rows(self, *flags):
        """{etiqueta: (sesiones, minutos)} de la tabla de `cowork report`."""
        rows = {}
        for line in self.run_ok("report", *flags).splitlines():
            m = re.match(r"(.+?)\s+(\d+)\s+([\d.]+)\s+[\d.]+$", line)
            if m:
                label = " | ".join(re.split(r"\s{2,}", m.group(1)))
                rows[label] = (int(m.group(2)), float(m.group(3)))
        return rows
