# Manual — Pruebas automatizadas en cowork

Guía paso a paso para entender, ejecutar, crear y modificar las pruebas del
proyecto. No hace falta experiencia previa: la sección 4 crea una prueba desde cero.

---

## 1. Qué es una prueba automatizada

Es código que ejecuta una parte del programa y **comprueba que el resultado es el
esperado**. Si mañana cambias algo y rompes otra cosa sin querer, la prueba falla y
te dice dónde.

| Pieza | Qué es |
|---|---|
| `unittest` | Herramienta de pruebas que ya viene con Python. No se instala nada. |
| Archivo `test_*.py` | Agrupa las pruebas de un tema. |
| Clase (`TestCase`) | Grupo de pruebas que comparten preparación. |
| Método `test_*` | **Una** prueba. |
| `assert...` | La comprobación: si no se cumple, la prueba falla. |
| `setUp()` | Preparación que se ejecuta antes de **cada** prueba. |

> **¿Por qué no `pytest`?** Es muy popular, pero es una dependencia externa y la
> regla 1 de `AGENTS.md` pide solo biblioteca estándar.

## 2. Cómo están configuradas en el proyecto

No hay archivo de configuración: `unittest` encuentra las pruebas **por su nombre**.

```
tests/
├── helpers.py             # base común: entorno aislado (no contiene pruebas)
├── test_sessions.py       # start, end, status, list
├── test_pauses.py         # pause, resume y tiempo neto
├── test_agents.py         # cowork agent y las opciones de end
├── test_participants.py   # interpretación del texto agente/modelo
├── test_reports.py        # report, export, migrate agents
├── test_database.py       # ubicación de la BD, BD ausente, migración del esquema
├── test_identity.py       # marcador .cowork, remoto git, ruta, carpeta personal
└── test_version.py        # versión visible y programa como proceso real
```

Para que una prueba se detecte tiene que cumplir **tres condiciones**:

1. El archivo está en `tests/` y se llama `test_<algo>.py`.
2. La clase hereda de `unittest.TestCase` o de `CoworkTestCase`.
3. El método empieza por `test_`.

### El entorno aislado: `CoworkTestCase`

Las pruebas ejecutan comandos que escriben en la BD, así que **nunca deben usar la
real**. La clase `CoworkTestCase` de `tests/helpers.py` da a cada prueba una carpeta
temporal con su propia BD, y la borra al terminar. También simula el reloj: una
sesión de 90 minutos se prueba al instante.

| Quiero... | Uso |
|---|---|
| Ejecutar un comando que debe funcionar | `out = self.run_ok("start", "Claude Code")` |
| Ejecutar un comando que debe fallar sin escribir nada | `out = self.run_error("end")` |
| Que pase el tiempo | `self.advance(90)` (minutos) |
| Registrar una sesión cerrada de una vez | `self.session("A", "m1", minutes=60)` |
| Cambiar de carpeta o proyecto | `self.go_to("otro")` |
| Simular un remoto git | `self.remote = "https://github.com/a/b"` |
| Consultar la BD | `self.query("SELECT summary FROM sessions")` |
| Simular datos antiguos o dañados | `self.execute("UPDATE ...")` |
| Leer la tabla de un reporte | `self.report_rows("--model")` |

`run_ok` y `run_error` devuelven el texto que el comando mostraría en pantalla.

## 3. Cómo se ejecutan

Siempre desde la **raíz del repo**:

```bash
python -m unittest discover tests                              # todas
python -m unittest discover tests -v                           # todas, con el nombre de cada una
python -m unittest discover tests -p test_pauses.py            # solo un archivo
python -m unittest discover tests -k pausa                     # solo las que contienen "pausa"
python -m unittest discover tests -f                           # parar en el primer fallo
```

Resultado correcto:

```
----------------------------------------------------------------------
Ran 115 tests in 6.894s

OK
```

Cada punto que aparece encima es una prueba que pasó. Las otras letras:

| Letra | Significado |
|---|---|
| `.` | Pasó |
| `F` | Falló una comprobación: el resultado no es el esperado |
| `E` | Error inesperado: el código o la prueba lanzó una excepción |
| `s` | Se omitió (p. ej. la que necesita git, si no está instalado) |

### Desde VS Code (opcional)

Crea `.vscode/settings.json` y abre el panel **Testing** (icono de matraz), con la
extensión de Python instalada:

```json
{
  "python.testing.unittestEnabled": true,
  "python.testing.pytestEnabled": false,
  "python.testing.unittestArgs": ["-v", "-s", "tests", "-p", "test_*.py"]
}
```

## 4. Crear una prueba, paso a paso

Vamos a crear un archivo de práctica. Al final lo puedes borrar.

### Paso 1 — Crear el archivo

Crea `tests/test_practice.py` con este contenido:

```python
"""Práctica: mis primeras pruebas."""

import unittest

from helpers import CoworkTestCase, cowork


class FormatoTest(unittest.TestCase):

    def test_menos_de_una_hora(self):
        self.assertEqual(cowork.fmt_duration(45), "45m")

    def test_una_hora_y_cinco(self):
        self.assertEqual(cowork.fmt_duration(65), "1h 05m")


class ResumenTest(CoworkTestCase):

    def test_end_guarda_el_resumen(self):
        # 1. Preparar: un proyecto con una sesión abierta
        self.run_ok("init", "Prueba")
        self.run_ok("start", "Claude Code", "m1")
        self.advance(30)

        # 2. Ejecutar: el comando que se prueba
        out = self.run_ok("end", "login terminado")

        # 3. Comprobar: lo que se muestra y lo que queda en la BD
        self.assertIn("30.0 min", out)
        self.assertEqual(self.query("SELECT summary FROM sessions"),
                         [("login terminado",)])

    def test_end_sin_sesion_avisa(self):
        self.run_ok("init", "Prueba")
        self.assertIn("No hay sesión abierta", self.run_error("end"))


if __name__ == "__main__":
    unittest.main()
```

Hay dos tipos de prueba:

- **`FormatoTest`** prueba una función suelta: le da un valor y compara lo que
  devuelve. No usa la BD, así que basta `unittest.TestCase`.
- **`ResumenTest`** prueba comandos completos. Usa `CoworkTestCase` para tener el
  entorno aislado.

Casi todas siguen los mismos tres pasos: **preparar → ejecutar → comprobar**.

### Paso 2 — Ejecutarlo

```bash
python -m unittest discover tests -p test_practice.py -v
```

```
test_menos_de_una_hora (test_practice.FormatoTest.test_menos_de_una_hora) ... ok
test_una_hora_y_cinco (test_practice.FormatoTest.test_una_hora_y_cinco) ... ok
test_end_guarda_el_resumen (test_practice.ResumenTest.test_end_guarda_el_resumen) ... ok
test_end_sin_sesion_avisa (test_practice.ResumenTest.test_end_sin_sesion_avisa) ... ok

Ran 4 tests in 0.056s

OK
```

### Paso 3 — Verla fallar

Una prueba que nunca has visto fallar no es de fiar: puede que no compruebe nada.
Cambia `"1h 05m"` por `"1h 5m"` y vuelve a ejecutar:

```
FAIL: test_una_hora_y_cinco (test_practice.FormatoTest.test_una_hora_y_cinco)
  File "...\tests\test_practice.py", line 14, in test_una_hora_y_cinco
    self.assertEqual(cowork.fmt_duration(65), "1h 5m")
AssertionError: '1h 05m' != '1h 5m'
```

Se lee así:

1. **`FAIL: ...`** — qué prueba falló.
2. **`line 14`** — en qué línea.
3. **`'1h 05m' != '1h 5m'`** — a la izquierda lo que devolvió cowork; a la derecha lo
   que esperaba la prueba.

Deja el valor correcto (`"1h 05m"`) y comprueba que vuelve a pasar.

### Paso 4 — Dejarla en su sitio

Las pruebas de verdad van en el archivo de su tema (ver sección 2). Crea un archivo
nuevo solo si el tema no existe. Al acabar la práctica, borra `tests/test_practice.py`.

## 5. Comprobaciones más usadas

| Comprobación | Pasa si... |
|---|---|
| `self.assertEqual(a, b)` | son iguales |
| `self.assertIn("texto", out)` | `out` contiene el texto |
| `self.assertNotIn("texto", out)` | no lo contiene |
| `self.assertTrue(x)` / `self.assertFalse(x)` | es verdadero / falso |
| `self.assertIsNone(x)` | es `None` |
| `self.assertRegex(out, r"Sesiones : 1\b")` | cumple la expresión regular |

Para repetir una prueba con varios valores, usa `subTest`: si uno falla, te dice cuál.

```python
for minutos, texto in ((0, "0m"), (45, "45m"), (65, "1h 05m")):
    with self.subTest(minutos=minutos):
        self.assertEqual(cowork.fmt_duration(minutos), texto)
```

## 6. Modificar pruebas

Cuando una prueba falla después de un cambio, la pregunta es: **¿quería cambiar ese
comportamiento?**

- **No** → encontraste un error. Corrige `cowork.py` y no toques la prueba.
- **Sí** → la prueba describe el comportamiento antiguo. Actualiza lo que espera.

Ejemplo: decides que `end` muestre `Sesión terminada.` en vez de `Sesión cerrada.`. Si
una prueba buscaba el texto anterior, cambia ese texto en la prueba, en el mismo
commit que el cambio de `cowork.py`.

> Nunca borres una prueba ni relajes su comprobación solo para que vuelva a pasar.

Para no tener que cambiarlas a menudo, comprueba solo lo importante: mejor
`assertIn("30.0 min", out)` que comparar todo el texto que muestra el comando.

## 7. Cuándo agregar una prueba

- **Función nueva:** al menos una del caso normal y una por cada error previsto.
- **Error encontrado:** primero escribe una prueba que lo reproduzca y **falle**; luego
  corrige el código hasta que pase. Así ese error no vuelve sin avisar.
- **Cambio de esquema:** una prueba que parta de una BD antigua y compruebe que no se
  pierden datos. Modelo: `test_migra_una_bd_antigua_sin_perder_datos` en
  `test_database.py`.

Flujo recomendado para cada cambio:

1. Ejecuta todas las pruebas antes de empezar; deben pasar.
2. Haz el cambio en `cowork.py` y agrega o modifica sus pruebas.
3. Ejecuta solo el archivo del tema mientras trabajas (`-p`).
4. Ejecuta todas antes del commit.

## 8. Problemas comunes

| Síntoma | Causa y solución |
|---|---|
| `Ran 0 tests` | El archivo, la clase o el método no cumplen las condiciones de la sección 2, o `-k` no coincide con nada. |
| `ModuleNotFoundError: No module named 'helpers'` | Se ejecutó como `python -m unittest tests.test_x`. Usa `discover tests -p test_x.py`. |
| `La BD ... no está disponible` | Falta `self.run_ok("init", "Prueba")` al preparar la prueba. |
| Las pruebas de una clase fallan tras agregarle `setUp()` | Falta `super().setUp()` en su primera línea: sin él no hay entorno aislado. |
| La duración sale `0.0 min` | Falta `self.advance(...)`: el reloj simulado no avanza solo. |

> **Cuidado:** una prueba que ejecute comandos de cowork debe heredar **siempre** de
> `CoworkTestCase`. Con `unittest.TestCase` a secas escribiría en tu BD real.

## 9. Resumen (chuleta)

```bash
python -m unittest discover tests                      # todas
python -m unittest discover tests -p test_pauses.py    # un archivo
python -m unittest discover tests -k pausa -v          # por nombre, con detalle
```

```python
class MiTest(CoworkTestCase):
    def test_algo(self):
        self.run_ok("init", "Prueba")          # preparar
        out = self.run_ok("start", "Agente")   # ejecutar
        self.assertIn("Agente", out)           # comprobar
```
