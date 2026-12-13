# cowork

Herramienta CLI para registrar sesiones de trabajo colaborativo entre una persona y agentes/chats de IA. Registra tiempo, autores, agente, modelo, e inicio/fin de cada sesión, en una base de datos central fuera de tus proyectos.

> **No consume tokens de IA.** El agente solo invoca comandos de terminal; todo el procesamiento es local.

---

## Autor

Creado por **Rubén Orozco** ([@drincastX](https://github.com/drincastX)).

Si usas o adaptas este proyecto, se agradece mantener el crédito de autoría conforme a la licencia MIT incluida.

---

## Características

- Estado central en SQLite (`~/.worklog/worklog.db`), no contamina tus repos.
- Un solo script Python con biblioteca estándar. Sin dependencias externas.
- Multiplataforma: Windows, Linux, macOS.
- Consultas de tiempo por proyecto, modelo y mes (`report`) y listado de sesiones (`list`).
- Export opcional a `WORKLOG.md` versionable en el repo (`export`).
- Ubicación de la BD configurable: comando `config`, variable `WORKLOG_HOME` o flag `--db`.
- Identidad de proyecto portable entre equipos, discos y usuarios (marcador `.cowork` o remoto git), no atada a la ruta.

---

## Instalación

Requiere **Python 3.8+**. Sin dependencias externas.

```bash
# Clona el repo
git clone https://github.com/drincast/cowork.git

# Úsalo directamente
python cowork.py start "Claude Code" "claude-opus-4-8"
```

### Opción recomendada: instalar con pipx

[pipx](https://pipx.pypa.io) instala la herramienta en un entorno aislado y crea el comando `cowork` en el sistema. Una vez instalado pipx:

```bash
# Instala pipx una sola vez (si no lo tienes)
python -m pip install --user pipx
python -m pipx ensurepath        # abre una terminal nueva después

# Desde la carpeta del repo
pipx install .
```

A partir de ahí, `cowork ...` funciona desde cualquier carpeta. Para pasar a una versión nueva, ver [Actualización](#actualización).

### Alternativa sin pipx: lanzadores en `bin/`

Si prefieres no usar pipx, el repo trae lanzadores en `bin/`. Agrega esa carpeta `bin/` al PATH **una sola vez** por equipo.

**Windows** (PowerShell, persistente para tu usuario; reemplaza la ruta):

```powershell
[Environment]::SetEnvironmentVariable(
  "Path", $env:Path + ";C:\ruta\a\cowork\bin", "User")
```

Abre una terminal nueva y ya puedes ejecutar `cowork ...` desde cualquier carpeta.

**Linux / macOS** (bash o zsh; reemplaza la ruta):

```bash
chmod +x /ruta/a/cowork/bin/cowork
echo 'export PATH="$PATH:/ruta/a/cowork/bin"' >> ~/.bashrc   # o ~/.zshrc
source ~/.bashrc
```

Verifica desde cualquier carpeta:

```bash
cowork status
```

> Los lanzadores conservan tu carpeta actual: cowork identifica el proyecto por **dónde estás parado**, no por dónde vive el script.

### Mover la base de datos (`WORKLOG_HOME`)

Por defecto la BD vive en `~/.worklog/worklog.db`. Si quieres llevarla en un disco externo o carpeta sincronizada (para usarla desde varios equipos), define la variable `WORKLOG_HOME` apuntando a esa carpeta, o fija la ruta con `cowork config set-db <ruta>`. Ver la sección **Configuración e identidad**.

---

## Actualización

Tus sesiones viven en la base de datos, fuera del repo: actualizar el programa no las borra.

1. **Mira qué versión tienes** con `cowork --version`. Si da error, es anterior a la 0.2.0.

2. **Haz una copia de la BD.** `cowork config` muestra su ruta (`BD efectiva`); copia ese archivo
   a otro lugar.

3. **Trae los cambios y actualiza**, desde la carpeta del repo:

   ```bash
   git pull
   pipx install . --force     # solo si lo instalaste con pipx
   ```

   Con los lanzadores de `bin/` o `python cowork.py` basta el `git pull`: usan el código del repo.

4. **Comprueba la versión** en una terminal nueva con `cowork --version`. Si sigue saliendo la
   anterior, puede haber más de una instalación en el `PATH`; se usa la primera de la lista:

   ```bash
   where.exe cowork     # Windows
   which -a cowork      # Linux / macOS
   ```

5. **Solo si vienes de una versión anterior a la 0.3.0**, migra los agentes de las sesiones antiguas:

   ```bash
   cowork migrate agents           # vista previa: no escribe nada
   cowork migrate agents --apply   # migra (hace copia de seguridad antes)
   ```

Si compartes la BD entre varios equipos, actualiza cowork en todos. Si la BD tiene un esquema más
nuevo que tu versión, cowork avisa y no registra nada hasta que actualices.

---

## Uso

```bash
python cowork.py init "Nombre del proyecto"         # registra o renombra el proyecto actual
python cowork.py start "Claude Code" "claude-opus-4-8"  # abre sesión con agente
python cowork.py start "Claude ai, Hostgator ai" "[claude-sonnet-5], [gpt-5.6, grok-4.6]"  # varios agentes
python cowork.py start                              # abre sesión individual (solo-humano)
python cowork.py status                             # muestra sesión activa y tiempo transcurrido
python cowork.py pause "motivo"                    # pausa la sesión (el tiempo pausado no cuenta)
python cowork.py resume                             # reanuda la sesión pausada
python cowork.py end "resumen de lo trabajado"      # cierra y calcula duración neta
```

Consultas y export:

```bash
python cowork.py list -n 10                          # últimas sesiones del proyecto
python cowork.py report --model                      # tiempo agregado por modelo (o --project / --month / --this (datos del proyecto actual, carpeta de proyecto))
python cowork.py report --model --full               # tiempo completo de cada sesión a cada modelo (no sumable)
python cowork.py export                              # genera WORKLOG.md desde la BD
python cowork.py export --force                      # reemplaza un archivo protegido, guardando antes una copia
```

`export` (también con `--path`) avisa y para si el archivo de destino no lo generó cowork, o si
quedaría vacío porque el proyecto no tiene sesiones cerradas. Con `--force` lo reemplaza y guarda
antes una copia `<archivo>.bak-AAAAMMDD-HHMMSS` en la misma carpeta.

### Varios agentes y modelos en una sesión

Con varios agentes, el modelo lleva **un grupo `[...]` por agente, en el mismo orden**.
Un agente agregador puede tener varios modelos dentro de su grupo:

```bash
cowork start "Claude ai, Hostgator ai" "[claude-sonnet-5], [gpt-5.6 Terra, grok-4.6]"
# → Claude ai (claude-sonnet-5) · Hostgator ai (gpt-5.6 Terra, grok-4.6)
```

Con un solo agente, todos los modelos son suyos (`"Mammouth ai" "[kimi-k2.6, gemini-3.5-pro]"`).
Si el texto es ambiguo (p. ej. dos agentes y un solo modelo), `start` avisa y no abre la sesión.

En `report --model`, el tiempo de una sesión con varios modelos **se reparte en partes
iguales** entre ellos (1 h con 3 modelos → 20 min cada uno), así la columna suma el tiempo
real. Con `--full`, cada modelo suma la duración completa (tiempo de presencia; la columna
no es sumable).

### Corregir los agentes de una sesión

Si al final no usaste el agente con el que abriste la sesión, o usaste otro, corrígelo al cerrar:

```bash
cowork end "resumen" --individual                                       # sin agentes
cowork end "resumen" --agent "Claude ai" --model "claude-opus-5.5"      # reemplaza los agentes
```

O en cualquier momento con `cowork agent`:

```bash
cowork agent list                                # agentes numerados de la sesión
cowork agent add "Claude ai" "claude-opus-5.5"   # agrega; si el agente ya está, le suma el modelo
cowork agent edit 1 --model "claude-opus-5.5"    # cambia los modelos del agente 1 (--name: su nombre)
cowork agent remove 2                            # quita el agente 2 (--model X: solo ese modelo)
cowork agent set "A, B" "[m1], [m2, m3]"         # reemplaza todos (mismo formato que start)
cowork agent clear                               # quita todos: queda individual
```

Actúan sobre la sesión abierta del proyecto. Para una **sesión cerrada**, agrega `--session <ID>`
con el ID que muestra `cowork list`; sirve también para sesiones de otros proyectos:

```bash
cowork agent clear --session 171
```

Cada cambio muestra cómo estaba y cómo quedó (`Antes` / `Después`). No hace falta editar la BD a
mano, y conviene no hacerlo: el dato se guarda en dos tablas que deben coincidir.

### Migrar sesiones antiguas

**Sesiones registradas antes de la v0.3.0:** se migran a la tabla nueva con

```bash
cowork migrate agents           # vista previa: no escribe nada
cowork migrate agents --apply   # migra (hace copia de seguridad de la BD antes)
```

Es idempotente: se puede repetir sin duplicar. Mientras una sesión no esté migrada, se
muestra con su texto original.

### Sesión anterior sin cerrar

Si olvidaste cerrar una sesión anterior:

```bash
python cowork.py start "Claude Code" --force        # auto-cierra la anterior y abre la nueva
```

---

## Versión

```bash
cowork --version    # imprime "cowork version x.y.z" y termina
cowork -h           # la primera línea también muestra "cowork version x.y.z"
```

`cowork status` muestra la versión como primera línea en cualquier estado (sin
proyecto, sin sesión, sesión abierta o en pausa). Sirve para distinguir, cuando hay
más de una instalación en el `PATH` (lanzador `bin/` del repo vs. `cowork.exe` de
pipx), cuál se está ejecutando realmente.

La versión tiene una sola fuente de verdad: la constante `__version__` en
`cowork.py`. `pyproject.toml` la lee de ahí (versión dinámica), así que liberar una
versión nueva es editar esa única línea y, si está instalado con pipx, reinstalar
(`pipx install . --force`).

---

## Configuración e identidad

**¿Dónde vive la base de datos?** Se resuelve por capas (gana la primera): flag `--db <ruta>` → variable `WORKLOG_HOME` → `config.json` → por defecto `~/.worklog/worklog.db`.

Si la BD no existe, cowork avisa y para en vez de crear una vacía silenciosamente. Solo `init` la crea intencionalmente.

```bash
python cowork.py config                              # muestra la ruta efectiva de la BD y de qué fuente salió
python cowork.py config set-db "D:\datos\worklog.db" # fija la ruta en config.json
python cowork.py init --db-path "D:\datos\worklog.db"  # crea la BD en la ruta indicada y la persiste en config.json
```

**¿Cómo se identifica un proyecto?** No por la ruta (que cambia entre equipos o discos), sino por un identificador estable resuelto por capas: marcador `.cowork` → URL del remoto git → ruta (último recurso). La primera vez, `init`/`start` crean un archivo `.cowork` con un `id` y un `name`.

> **Commitea el archivo `.cowork`.** Es una etiqueta de identidad (como `.git`), no guarda datos de sesiones. Versionarlo hace que el mismo proyecto cuente igual desde cualquier equipo, disco o usuario. Si dos proyectos comparten nombre, `init` avisa y puedes asociarlos con `cowork init --link <uid>`.

**La carpeta personal no es un proyecto.** El marcador se busca hacia arriba, así que un `.cowork` en tu carpeta personal (`C:\Users\<usuario>`, `~`) capturaría el tiempo de cualquier proyecto de dentro que no tenga el suyo. `init` y `start` avisan y paran en ese caso e indican qué archivo borrar; los comandos de consulta avisan y continúan.

---

## Documentación

- [`USAGE.md`](USAGE.md) — guía breve para registrar el tiempo con cowork (para el agente).
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — diseño del sistema y decisiones técnicas.
- [`docs/PLAN.md`](docs/PLAN.md) — plan de ejecución por fases con checklist de progreso.
- [`docs/guides/automated-tests.md`](docs/guides/automated-tests.md) — cómo ejecutar, crear y modificar las pruebas automatizadas, paso a paso.
- [`docs/manual-tests/`](docs/manual-tests/) — guías de prueba manual en entorno aislado.
- [`AGENTS.md`](AGENTS.md) — instrucciones para el agente de código.
- [`DEVLOG.md`](DEVLOG.md) — registro de desarrollo sesión a sesión.

---

## Estado

- **Fase 1 completada** — `init`, `start`, `end`, `status` con SQLite.
- **Fase 2 completada** — `list`, `report`, `export`.
- **Fase 2.5 completada** — configuración de la BD (`config`) e identidad de proyecto portable (`.cowork` / remoto git).
- **Fase 3 completada** — `cowork` invocable desde cualquier carpeta (lanzadores en `bin/` + PATH) y guía de uso para el agente.
- **Fase 4 completada** — empaquetado con `pyproject.toml`, instalable con `pipx install .` (versión 0.1.0).
- **Fase 5 completada** — portabilidad de la BD (validación de existencia, `init --db-path`, resumen de ruta/fuente) y campos opcionales para trabajo solo-humano (`start` sin agente).
- **Fase 6 completada** — `status` muestra la última sesión cerrada cuando no hay sesión abierta y `report --this` da el resumen del proyecto actual.
- **Fase 7 completada** — pausas de sesión (`pause` / `resume`); la duración se calcula como tiempo neto, sin el tiempo pausado.
- **Fase 8 completada** — versión visible (`--version`, `-h` y `status` muestran `cowork version 0.2.0`); versión dinámica en `pyproject.toml` desde `cowork.__version__`.
- **Fase 9 completada** — registro estructurado de agentes/modelos por sesión (tabla `session_agents`), `cowork migrate agents`, reparto de tiempo por modelo en `report --model` (versión 0.3.0).
- **Fase 10 completada** — edición de los agentes de una sesión, abierta o cerrada (`cowork agent`, `end --individual`, `end --agent`) y guía de actualización (versión 0.4.0).
- **Fase 11 completada** — suite de pruebas automatizadas con `unittest` (`python -m unittest discover tests`).
- **Fase 11.5 completada** — `export` no reemplaza archivos que no generó (salvo `--force`, con copia) y la carpeta personal no se usa como proyecto (versión 0.4.1).
- Siguiente: Fase 12 (normalización de agentes y modelos). La publicación en PyPI es la Fase 14 (ver `docs/PLAN.md`).

---

## Licencia

MIT © 2026 Rubén Orozco (drincastX). Ver [`LICENSE`](LICENSE).
