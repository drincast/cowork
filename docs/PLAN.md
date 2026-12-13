# Plan de ejecución — Sistema de registro de sesiones (worklog)

> Plan por fases para implementar con un agente de código.
> Cada fase es entregable e independiente: al terminar la Fase 1 ya reemplaza al sistema actual.

---

## Estado de fases

- [x] **Fase 1** — Núcleo funcional (MVP) · completada en sesión 2 (2026-06-14)
- [x] **Fase 2** — Consultas y export · completada en sesión 3 (2026-06-15)
- [x] **Fase 2.5** — Configuración e identidad portable · completada en sesión 5 (2026-06-15)
- [x] **Fase 3** — Ergonomía de instalación · completada en sesión 6 (2026-06-15)
- [x] **Fase 4** — Empaquetado pip (instalación local) · completada en sesión 7 (2026-06-15)
- [x] **Fase 5** — Portabilidad inicial de la BD + campos opcionales · completada en sesión 9 (2026-07-05)
- [x] **Fase 6** — Mejoras de Status y Reporte de Proyecto · completada en sesión 10 (2026-07-30)
- [x] **Fase 7** — Sistema de pausas · completada en sesión 12 (2026-09-18)
- [x] **Fase 8** — Versión visible de cowork (`--version`, `-h` y `status`) · completada en sesión 13 (2026-09-21)
- [x] **Fase 9** — Registro estructurado de agentes/modelos por sesión (multi-agente) · completada en sesión 14 (2026-10-19)
- [x] **Fase 10** — Edición de los agentes de una sesión · completada en sesión 15 (2026-12-12)
- [x] **Fase 11** — Pruebas automatizadas · completada en sesión 15 (2026-12-12)
- [x] **Fase 11.5** — Protección del export y de la carpeta personal · completada en sesión 16 (2026-12-12)
- [ ] **Fase 12** — Normalización de agentes y modelos (tablas + FK)
- [ ] **Fase 13** — Extras
- [ ] **Fase 14** — Publicación en PyPI (final)

> Leyenda: `[x]` completada · `[ ]` pendiente. El detalle de tareas de cada fase está en su checklist más abajo.

---

## Fase 1 — Núcleo funcional (MVP)

**Estado:** ✅ Completada (sesión 2 · 2026-06-14)

**Objetivo:** un `cowork.py` que abra y cierre sesiones contra SQLite. Reemplaza el sistema actual de scripts + Markdown.

Checklist de tareas:

- [x] Crear `cowork.py` con `argparse` y subcomandos.
- [x] Resolución de la carpeta de datos: `WORKLOG_HOME` o `~/.worklog/`.
- [x] Auto-creación del esquema SQLite si la BD no existe (idempotente).
- [x] Resolución de proyecto por ruta absoluta del directorio actual.
- [x] Comando `init [nombre]`: registra o renombra el proyecto actual.
- [x] Comando `start <agente> [modelo]`: crea proyecto si no existe, abre sesión con timestamp ISO 8601 + offset. Si hay sesión huérfana, avisa y para. Con `--force` la auto-cierra y abre la nueva.
- [x] Comando `end [resumen]`: cierra la sesión abierta, calcula duración en minutos. Error claro si no hay sesión abierta.
- [x] Comando `status`: muestra sesión abierta y tiempo transcurrido.
- [x] Git init + primer commit local
- [x] `.gitignore` con `venv/` y `*.db`

**Criterio de aceptación:** iniciar y cerrar una sesión en dos proyectos distintos; verificar en la BD que las sesiones quedan correctas y las duraciones bien calculadas.

---

## Fase 2 — Consultas y export

**Estado:** ✅ Completada (sesión 3 · 2026-06-15)

**Objetivo:** sacar valor de tener los datos en SQLite. Supera lo que el sistema Markdown nunca pudo hacer.

Checklist de tareas:

- [x] Comando `list [-n N]`: últimas N sesiones del proyecto actual, formateadas en tabla legible.
- [x] Comando `report`: agregados de tiempo. Flags `--project`, `--month`, `--model`. Totales por dimensión (agregación en Python reutilizando `duration_minutes`; ver nota abajo).
- [x] Comando `export --md [--path]`: genera `WORKLOG.md` desde la BD con el formato del sistema actual (totales arriba, sesiones en orden descendente).

**Criterio de aceptación:** `report --model` muestra minutos totales agrupados por modelo; `export` produce un `WORKLOG.md` equivalente al formato actual.

> Nota de diseño (sesión 3): la agregación de `report` se hace en Python, no con `SUM`/`GROUP BY` en SQL. La duración no se almacena (se calcula de `start_at`/`end_at`), y restar timestamps ISO 8601 con offset en SQL (`julianday`) es frágil. Se reutiliza el helper `duration_minutes()` ya probado; el volumen de datos es mínimo. `report` opera sobre **todos los proyectos** (alcance global) y solo sobre **sesiones cerradas**.

---

## Fase 2.5 — Configuración e identidad portable

**Estado:** ✅ Completada (análisis sesión 4, implementación sesión 5 · 2026-06-15)

**Objetivo:** que la herramienta funcione igual desde cualquier equipo, disco o usuario. Separa dos preguntas que hoy dependen del entorno: *dónde viven los datos* (almacenamiento) y *quién es el proyecto* (identidad). Diseño completo en `ARCHITECTURE.md` §11.

> Esta fase tiene dos etapas: **análisis** (esta sesión, ya documentado) e **implementación** (pendiente).

### Etapa A — Análisis (completada)

- [x] Detectar que identidad por ruta absoluta falla con disco externo / otro equipo / otro usuario / otro SO.
- [x] Decidir resolución por capas para almacenamiento e identidad.
- [x] Decidir formato de configuración: **JSON** (stdlib lee y escribe; gestionable por comandos).
- [x] Decidir identidad: `uid` (UUID4 completo, se muestra prefijo corto) + `name` (repetible) + `path` (informativo).
- [x] Precisar la regla "no escribir estado en el proyecto": el marcador `.cowork` (solo `id` + `name`) es etiqueta de identidad, no estado de sesiones; permitido y versionable.
- [x] Documentar el diseño en `ARCHITECTURE.md` §11.

### Etapa B — Implementación (completada · sesión 5)

- [x] **Config JSON** en `~/.worklog/config.json` (o `WORKLOG_HOME`): clave `db_path`. Se crea con `config set-db` (no se auto-escribe al leer, para evitar escrituras sorpresa).
- [x] **Resolución de BD por capas:** `--db` → `WORKLOG_HOME` → `config.json` → default `~/.worklog/worklog.db`.
- [x] **Comando `config`:** muestra la ruta efectiva de la BD y de qué fuente salió; `config set-db <ruta>` la cambia.
- [x] **Esquema:** añadido `uid TEXT` (UUID4) con índice único y `git_remote TEXT`; `path` pasa a informativo. Migración idempotente que rellena `uid` a proyectos existentes.
- [x] **Marcador `.cowork`** (JSON con `id` + `name`): lo crean `init`/`start`; se busca subiendo directorios.
- [x] **Resolución de identidad por capas:** `.cowork` → URL del remoto git (https/ssh normalizadas) → ruta. Lectura con `find_project`, creación con `ensure_project`.
- [x] **Detección de duplicados:** `init` avisa si el `name` ya existe con otro `uid`; opción `--link <uid>` para asociar (acepta prefijo corto del uid).
- [x] Actualizado `AGENTS.md` (reglas 1, 2, 4, 5) y `README.md` (config e identidad).

**Criterio de aceptación:** registrar sesiones del mismo proyecto desde dos rutas/letras de unidad distintas y que cuenten como **un solo** proyecto; `cowork config` muestra claramente dónde está la BD.

---

## Fase 3 — Ergonomía de instalación

**Estado:** ✅ Completada (sesión 6 · 2026-06-15)

**Objetivo:** que `cowork` sea invocable globalmente y que el agente sepa usarlo.

Checklist de tareas:

- [x] Lanzadores `bin/cowork.cmd` (Windows) y `bin/cowork` (POSIX) que conservan la carpeta actual; instrucciones de PATH para Windows, Linux y macOS en el README (script directo, sin paquete).
- [x] Guía breve para el agente (`USAGE.md`, sucesor de `COWORK.md`): cuándo correr `start`/`end`, con ejemplos.
- [x] Soporte de la variable `WORKLOG_HOME` documentado (README, sección de instalación y de configuración).

**Criterio de aceptación:** desde cualquier carpeta, `cowork status` funciona sin ruta completa al script.

---

## Fase 4 — Empaquetado pip (instalación local)

**Estado:** ✅ Completada (sesión 7 · 2026-06-15)

**Objetivo:** instalación local reproducible con `pipx install .`. (La publicación en PyPI se separó a la Fase 6.)

Checklist de tareas:

- [x] `pyproject.toml` con entry point de consola `cowork` (backend `setuptools`, módulo único `cowork.py`).
- [x] Construible/instalable: verificado con `pip install .` en venv aislado (genera `cowork-0.1.0-py3-none-any.whl` y el comando `cowork`). `pipx install .` requiere que el usuario tenga `pipx`.
- [x] Versionado semántico: arranca en `0.1.0`.
- [x] Configuración: ya resuelta en Fase 2.5 con `config.json` (capas `--db`/`WORKLOG_HOME`/`config.json`); no se usa `config.toml`.
- [x] `.gitignore` con artefactos de build (`build/`, `dist/`, `*.egg-info/`).

**Nota:** la instalación con pipx coexiste con los lanzadores `bin/` de la Fase 3; pipx es la vía recomendada, `bin/` el respaldo sin herramientas de empaquetado.

**Criterio de aceptación:** `pipx install .` deja el comando `cowork` disponible (cumplido a nivel de paquete; el usuario instala `pipx` una vez).

---

## Fase 5 — Portabilidad inicial de la BD + campos opcionales

**Estado:** ✅ Completada (sesión 9 · 2026-07-05) — Etapas A y B

**Objetivo:** dar el primer paso hacia trabajar el mismo proyecto desde varios equipos
sin que se cree una BD vacía "fantasma" en cada uno. La estrategia inicial es **manual y
explícita**: llevar la BD en un disco externo (EHD/USB) y que cada equipo apunte a esa
ruta vía `config.json`. En paralelo, habilitar trabajo individual (humano solo) haciendo
opcionales los campos `agent`/`model`.

> **Meta a futuro (no en esta fase):** sincronización automática de la BD entre equipos.
> Aún sin diseño; por ahora la portabilidad es manual mediante disco externo + `config set-db`.

### Etapa A — Portabilidad inicial de la BD (idea 1)

**Estado:** ✅ Completada (sesión 9 · 2026-07-05)

- [x] **Resumen al ejecutar `init` y `start`:** indican si el proyecto es nuevo o existente,
      la ruta efectiva de la BD y su fuente (`--db` / `WORKLOG_HOME` / `config.json` / default).
      `status` también muestra la ruta de la BD.
- [x] **No crear BD "fantasma":** `open_db()` valida existencia del archivo. Con `create=False`
      (todos los comandos salvo `init`), si la ruta resuelta **no existe** → **avisa y para**
      con mensaje guía (`cowork config set-db <ruta>` / `cowork init`). Solo `init` crea la BD
      intencionalmente (`create=True`), distinguiendo "crear por primera vez" de "ruta ausente".
- [x] **La ruta de la BD vive en `config.json` local**, no en el `.cowork` versionado. Se añadió
      la **validación de existencia** antes de operar. Nuevo `init --db-path <ruta>` persiste esa
      ruta en `config.json` (equivale a `config set-db`) y crea la BD ahí en un solo paso.
- [x] **Sin** detección automática de unidades ni etiquetas de volumen en esta fase
      (anotado para más adelante; ver "Pendientes anotados").

### Etapa B — Campos opcionales: trabajo individual (avance parcial de idea 2)

**Estado:** ✅ Completada (sesión 9 · 2026-07-05)

- [x] **Esquema:** `sessions.agent` pasa de `NOT NULL` a **nullable**. BDs nuevas ya nacen así;
      las existentes se migran de forma idempotente reconstruyendo la tabla (SQLite no permite
      quitar `NOT NULL` con `ALTER`). Sin tablas nuevas todavía. `model` ya era nullable.
- [x] **`start` con agente opcional:** el agente posicional pasa a `nargs="?"`; `cowork start`
      sin argumentos abre una sesión solo-humano (individual). No rompe `cowork start <agente> [modelo]`.
- [x] **Formateo de salida tolerante a NULL:** helper `fmt_agent()` muestra `individual` cuando
      `agent` es NULL en `list`, `status`, `export`, `end` y los mensajes de `start`.
      **El SQL de `report` no cambia** (no agrupa por agente; `model` ya tolera NULL).

**Criterio de aceptación:** (a) con la BD en un disco externo desconectado, `cowork start`
avisa y no crea una BD vacía; (b) `cowork start` sin agente registra una sesión individual
y `list`/`export` la muestran sin imprimir `None`.

### Pendientes anotados (futuro, fuera de esta fase)

- [ ] **Multiplataforma:** la ruta por defecto `[UNIDAD]:\Users\[USUARIO]\.worklog\` es
      solo-Windows. Definir comportamiento en Linux / macOS / Android.
- [ ] **Identificación de unidad por etiqueta de volumen:** resolver la letra de unidad a
      partir del nombre del volumen (ej. `COWORK_USB`), para que la ruta no dependa de la
      letra asignada por el SO.
- [ ] **Sincronización automática** de la BD entre equipos (meta de largo plazo).

---

## Fase 6 — Mejoras de Status y Reporte de Proyecto

**Estado:** ✅ Completada (sesión 10 · 2026-07-30)

**Objetivo:** Mejorar la visibilidad de la actividad reciente en el proyecto y proporcionar un reporte detallado y rápido del estado acumulado del proyecto actual.

Checklist de tareas:

- [x] Modificar `cowork status` para mostrar la fecha y duración de la última sesión cerrada si no hay una sesión abierta.
- [x] Agregar flag `--this` al comando `report` para generar un resumen específico del proyecto actual.
- [x] El reporte `--this` debe incluir: total de sesiones, minutos totales, horas totales, fecha del primer y último registro, y datos de la última sesión cerrada.
- [x] Actualizar documentación y verificar funcionamiento con instalación via pipx.

**Criterio de aceptación:** `cowork status` informa sobre la última sesión cuando no hay actividad actual; `cowork report --this` muestra la estadística completa del proyecto sin necesidad de flags de agrupación global.

---

## Fase 7 — Sistema de pausas

**Estado:** ✅ Completada (sesión 12 · 2026-09-18)

**Objetivo:** permitir pausar y reanudar una sesión abierta sin cerrarla, para reflejar
interrupciones reales del trabajo (atender algo distinto un rato) sin fragmentar el
registro en varias sesiones sueltas.

Checklist de tareas:

- [x] Tabla nueva `session_pauses(id, session_id, pause_at, resume_at NULL, motivo)`.
      Se prefiere tabla sobre columnas simples en `sessions` porque permite varias pausas
      por sesión y guardar el motivo de cada una.
- [x] Regla: solo una pausa activa (`resume_at IS NULL`) por sesión; solo se puede pausar
      una sesión abierta y que no esté ya pausada.
- [x] Comando `cowork pause [motivo]`: abre una pausa en la sesión activa.
- [x] Comando `cowork resume`: cierra la pausa activa.
- [x] `status` muestra si la sesión está en pausa (desde cuándo, motivo) y el tiempo
      pausado acumulado.
- [x] `duration_minutes()` pasa a calcular **tiempo neto** = `(end_at - start_at) -
      Σ(resume_at - pause_at)` de las pausas cerradas de esa sesión. Sesiones históricas
      sin filas en `session_pauses` no cambian su duración calculada.
- [x] Decidir y documentar el comportamiento de `end` con una pausa activa sin resolver
      (auto-cerrarla en ese instante, de forma que el tiempo pausado hasta ahí no cuente
      como trabajado). **Decidido:** `end` y `start --force` cierran la pausa activa en
      `end_at` y avisan en pantalla.
- [x] Decidir si `report`/`export` muestran el tiempo pausado como columna informativa
      aparte del tiempo neto. **Decidido:** `report`/`export` usan siempre tiempo neto; el pausado
      se muestra solo en `report --this` ("Tiempo pausado") y en `export` por sesión si > 0.

**Criterio de aceptación:** una sesión con una o más pausas registra duración neta
correcta (excluye el tiempo pausado); sesiones sin pausas no cambian de comportamiento;
`status` refleja el estado de pausa.

---

## Fase 8 — Versión visible de cowork

**Estado:** ✅ Completada (sesión 13 · 2026-09-21) · sin cambios de esquema ni de datos (riesgo nulo para la BD).

**Objetivo:** que se vea qué versión de cowork se está ejecutando. Hoy hay dos rutas en el
PATH (lanzador `bin/` del repo y `cowork.exe` de pipx) y no hay forma de distinguirlas.

Checklist de tareas:

- [x] Constante única `__version__ = "0.2.0"` en `cowork.py`; `pyproject.toml` pasa a versión
      dinámica (`dynamic = ["version"]` + `[tool.setuptools.dynamic] version = {attr = "cowork.__version__"}`,
      quitando el `version =` estático). Una sola fuente de verdad, válida con pipx y con
      `python cowork.py` (`importlib.metadata` no sirve: falla fuera de la instalación pipx).
- [x] Flag global `cowork --version` (`argparse action="version"`).
- [x] `cowork -h`: primera línea `cowork version x.y.z` (argparse imprime `usage:` primero; se
      resuelve sobreescribiendo `print_help` del parser raíz). Solo el `-h` raíz.
- [x] `cowork status`: primera línea `cowork version x.y.z` en **todas** las ramas (sin
      proyecto, sin sesión, abierta, en pausa). Validado: ningún script parsea la salida de `status`.
- [x] Se sube a `0.2.0`: hubo cambios de esquema y funcionalidad real en Fases 5-7
      (pausas, campos opcionales, migraciones) desde `0.1.0`; no es solo un parche.
- [x] Documentado en README/USAGE la salida nueva y la regla de release (se edita solo `__version__`).

**Criterio de aceptación:** `cowork --version`, `cowork -h` y `cowork status` muestran la misma
versión con `cowork.exe` de pipx y con `python cowork.py`; tras cambiar `__version__` y
reinstalar, el paquete instalado refleja el nuevo número.

---

## Fase 9 — Registro estructurado de agentes y modelos por sesión (multi-agente)

**Estado:** ✅ Completada (sesión 14 · 2026-10-19) · **cambio grande** (esquema, migración de datos reales, varias consultas) · sube a **v0.3.0**

**Objetivo:** reemplazar el emparejamiento implícito por posición entre `sessions.agent` y
`sessions.model` (`"Claude ai, Hostgator ai"` + `"[claude-sonnet-5], [gpt-5.6 Terra, grok-4.6]"`)
por una relación explícita agente↔modelo en una tabla propia.

### Esquema

- [x] Tabla nueva `session_agents(id, session_id, agent, model NULL, position, added_at)`.
      Una fila por par agente-modelo; `position` es el orden del agente (se repite si el
      agente tiene varios modelos, p.ej. agregadores como Hostgator/Mammouth).
- [x] `sessions.agent`/`model` se conservan como texto crudo (respaldo y auditoría).
- [x] Versión de esquema en la BD (`PRAGMA user_version = 1`). Si la BD tiene un esquema
      más nuevo del que cowork conoce, los comandos que escriben avisan y paran ("actualiza
      cowork"). Prepara el retiro seguro de la doble escritura (Fase 12).

### Parser de texto agente/modelo (compartido por migración y `start`)

- [x] `agent`/`model` NULL o vacíos (`''`) → sesión individual, sin filas.
- [x] Agentes: separar por coma, recortar y colapsar espacios, descartar vacíos (coma final).
- [x] Modelos con corchetes: cada `[...]` es el grupo del agente en esa posición; dentro,
      separar por coma. Corchetes sueltos (`]]`) se ignoran. Sin corchetes: separar por coma,
      un modelo por agente. Texto fuera de corchetes → ambiguo.
- [x] Nº agentes = nº grupos → emparejar por posición. Un solo agente → todos los modelos
      son suyos. Agentes sin modelo → filas con `model` NULL. Cualquier otro caso → ambiguo.
- [x] No corrige mayúsculas ni erratas (`Calude ai`, `claude-oppus-5.5`): eso es Fase 12.
- [x] Pruebas unitarias del parser con `unittest` (stdlib) sobre los formatos reales
      (`tests/test_participants.py`, 32 pruebas; `python -m unittest discover tests`).

### Migración de datos históricos

- [x] Comando `cowork migrate agents`: por defecto solo **muestra** el resultado (resumen por
      tipo, sesiones pendientes y valores distintos de agente/modelo para detectar erratas).
      Con `--apply` escribe. Nunca automática al abrir la BD.
- [x] Antes de `--apply`, copia de seguridad de la BD (`worklog.db.bak-AAAAMMDD-HHMMSS`).
- [x] Idempotente: salta sesiones que ya tienen filas en `session_agents`.
- [x] Las sesiones ambiguas no se migran; se listan como pendientes de revisión manual.
- [x] Referencia (2026-10-19, 150 sesiones, tras corregir a mano las ids 20, 21, 25 y 57):
      7 individuales, 100 simples, 43 multi, 0 ambiguas → 218 filas en 143 sesiones.
      Verificado sobre una copia: `report` idéntico antes/después y segunda pasada sin cambios.
- [x] Aplicada `cowork migrate agents --apply` en la BD real (2026-10-19): 218 filas en
      143 sesiones, `integrity_check` ok, sin violaciones de FK ni duplicados; `report`
      idéntico antes/después (149 sesiones cerradas, 23651.8 min).

### Comandos

- [x] `start` usa el mismo parser: acepta `start "Claude ai, Hostgator ai" "[m1], [m2, m3]"`
      y crea las filas. Si el texto es ambiguo, avisa y para mostrando el formato esperado.
- [x] **Doble escritura (temporal):** `start` guarda también el texto crudo en
      `sessions.agent`/`model`, para que versiones anteriores (pipx 0.2.0, otros equipos que
      usen la misma BD) sigan mostrando la sesión. Se retira en la Fase 12.
- [x] **Lectura con respaldo:** `list`, `status`, `export`, `end` y `report` leen de
      `session_agents`; si una sesión no tiene filas (no migrada, ambigua o creada con una
      versión vieja), muestran el texto de `sessions`. Verificado: el `cowork.exe` de pipx
      (pre-0.2.0) lee sin problemas una BD ya migrada.
- [x] Formato de salida agrupado por agente: `Claude ai (claude-sonnet-5) · Hostgator ai (gpt-5.6 Terra, grok-4.6)`.

### Tiempo en `report --model`

- [x] **Por defecto, reparto igual:** cada sesión se divide en partes iguales entre sus
      modelos distintos; la columna suma exactamente el tiempo trabajado. Ej.: 1 h con 3
      modelos → 20 min c/u. TOTAL muestra sesiones distintas y tiempo real.
- [x] **Opcional `--full`:** cada modelo suma la duración completa de las sesiones en que
      participó (tiempo de presencia). La columna no es sumable; se muestra el total real aparte.
- [x] Descartado: capturar porcentajes manuales por modelo (añade una decisión más al
      cerrar cada sesión). Si se quisiera a futuro, sería una columna opcional sin romper nada.

**Nota:** la Fase 12 (normalización con catálogo `agents`/`models` + FK) pasa a operar
sobre `session_agents.agent`/`model` en vez de `sessions.agent`/`model`, ya que esta fase
es la que se vuelve fuente de verdad del dato crudo.

**Criterio de aceptación:** todas las sesiones históricas quedan migradas a `session_agents` o
listadas como pendientes; `report --model` (reparto igual) suma el mismo total que `report` sin
agrupar; `start` con formato multi crea las filas correctas; una versión 0.2.0 sigue pudiendo
leer y escribir la BD sin perder datos.

---

## Fase 10 — Edición de los agentes de una sesión

**Estado:** ✅ Completada (sesión 15 · 2026-12-12) · sin cambios de esquema · sube a **v0.4.0**

**Objetivo:** agregar, modificar o quitar agentes/modelos de una sesión sin tocar la BD a mano.
Al hacer `start` no siempre se sabe si se usará un agente. El alcance original (solo la sesión
abierta) se amplió a **sesiones cerradas**, porque la corrección suele hacerse al terminar o después.

Checklist de tareas:

- [x] `cowork agent list|add|edit|remove|set|clear`: actúa sobre la sesión abierta o, con
      `--session <ID>`, sobre cualquiera. Sin sesión abierta avisa y sugiere el ID de la última.
- [x] `cowork end --individual` y `cowork end --agent ... [--model ...]`: corrigen al cerrar. Se
      validan antes de cerrar; ante un error la sesión sigue abierta.
- [x] `replace_participants()`: único punto de edición; actualiza `session_agents` y el texto de
      `sessions` en la misma transacción para que nunca difieran.
- [x] Pruebas en `tests/test_agents.py` sobre una BD temporal aislada.
- [x] Sección "Actualización" en el README.
- [x] Corregidas en la BD real las 10 sesiones cuyas tablas diferían por ediciones manuales
      (166, 171, 178, 187, 198 y 204 a 208): 0 diferencias y mismo total en `report`.

**Criterio de aceptación:** se pueden agregar, modificar y quitar agentes en una sesión abierta o
cerrada; `status`, `list`, `report` y `export` reflejan el cambio y ambas tablas coinciden.

---

## Fase 11 — Pruebas automatizadas

**Estado:** ✅ Completada (sesión 15 · 2026-12-12) · solo pruebas y documentación; la versión sigue en 0.4.0

**Objetivo:** blindar el core antes de seguir agregando funcionalidad. Tras las Fases 5,
7 y 9 (migraciones y cambios de esquema), conviene tener una red de seguridad.

Checklist de tareas:

- [x] Suite en `tests/`, ejecutable sobre una BD temporal aislada. **Decidido:** `unittest` y no
      `pytest`, por la regla de usar solo la biblioteca estándar.
- [x] Base común `tests/helpers.py` (`CoworkTestCase`): carpetas, BD, remoto git y reloj simulados.
- [x] Cubrir el ciclo `start`/`end`/`status`, cálculo de duración, resolución de BD por capas
      y resolución de identidad (`.cowork` / remoto git / ruta).
- [x] Cubrir los casos de Fase 5: BD ausente (avisar y parar) y sesión individual (agente null).
- [x] Cubrir pausas (Fase 7) y registro multi-agente (Fase 9), incluyendo la migración.
- [x] Cubrir `--version` y la línea de versión en `status` (Fase 8).
- [x] Cubrir `report`, `export` y la migración de una BD con el esquema antiguo.
- [x] Guía paso a paso: `docs/guides/automated-tests.md`.

**Criterio de aceptación:** `python -m unittest discover tests` pasa sin tocar la BD real, y falla
si se rompe a propósito un comportamiento cubierto.

---

## Fase 11.5 — Protección del export y de la carpeta personal

**Estado:** ✅ Completada (2026-12-12) · sin cambios de esquema · sube a **v0.4.1**

**Objetivo:** que cowork no pueda borrar un historial que no generó ni registrar tiempo en un
proyecto equivocado. Va antes de la Fase 12 porque evita perder datos.

**Origen:** en `iachatexporter-extension` no salía el resumen. El proyecto está registrado pero
sin sesiones: su historial es del sistema anterior (Markdown) y nunca se importó. Al analizarlo
se encontraron dos problemas:

- `cowork export` sobrescribe `WORKLOG.md` sin avisar. Reproducido con una copia de ese
  archivo: 2 sesiones reemplazadas por un archivo con 0.
- Hay un `.cowork` en la carpeta personal (`C:\Users\Ruben`), creado al ejecutar cowork ahí.
  Como el marcador se busca hacia arriba, el tiempo de cualquier proyecto dentro de esa carpeta
  que no tenga el suyo iría al proyecto "Ruben". No ha causado daños: tiene 0 sesiones.

### Proteger `export` (también con `--path`)

| El archivo de destino... | Comportamiento |
|---|---|
| no existe | Se crea, como hoy |
| lo generó cowork y hay sesiones | Se actualiza, como hoy |
| lo generó cowork y no hay sesiones | Avisa y para |
| no lo generó cowork | Avisa y para |

- [x] Aplicar la tabla en `cmd_export`. Un archivo es propio si contiene la línea
      ``Generado por `cowork export` `` que ya se escribe.
- [x] `export --force`: lo reemplaza, guardando antes una copia `<archivo>.bak-AAAAMMDD-HHMMSS`.

### Mensaje más claro

- [x] Si el proyecto no tiene sesiones cerradas y hay un `WORKLOG.md` que no generó cowork,
      `status` y `report --this` avisan de que ese historial no está en la BD.

### La carpeta personal no es un proyecto

La carpeta personal es la del usuario que ejecuta cowork, obtenida con `Path.home()`; nunca una
ruta fija. **Decidido:** avisar y parar, en vez de ignorar el marcador en silencio: un `.cowork`
que existe pero no hace nada sería una regla oculta. `find_marker()` no cambia.

- [x] `init` (también con `--link`) y `start` avisan y paran en dos casos: si se ejecutan justo en
      la carpeta personal, o si el marcador encontrado es el de esa carpeta. El mensaje indica
      qué archivo borrar. Un proyecto con su propio `.cowork` no se ve afectado.
- [x] `init --db-path` lo valida antes de guardar la ruta o crear la BD.
- [x] `status` y los demás comandos de consulta muestran el aviso, pero no paran.
- [ ] Limpieza opcional, con OK del usuario: borrar `C:\Users\Ruben\.cowork` y el proyecto
      "Ruben" de la BD.

### Pruebas y documentación

- [x] Pruebas con `CoworkTestCase`: cada fila de la tabla, `--force` con su copia, los avisos, y
      la carpeta personal con y sin marcador previo.
- [x] README (`export --force`), `ARCHITECTURE.md` (§7, §8 y §11.3) y DEVLOG.

**Criterio de aceptación:** ningún `export` sin `--force` reemplaza un archivo que cowork no
generó; ningún `start` registra tiempo en un proyecto identificado por el marcador de la carpeta
personal.

---

## Fase 12 — Normalización de agentes y modelos (tablas + FK)

**Estado:** ⬜ Pendiente · **cambio grande** (toca esquema, migración y varias consultas)

**Objetivo:** completar la idea 2. Pasar de texto libre a un catálogo normalizado, para
integridad referencial, evitar typos y reutilizar identificadores de modelo.

Checklist de tareas:

- [ ] Tablas nuevas `agents(id, name)` y `models(id, name[, agent_id])`.
- [ ] `session_agents.agent`/`model` (texto) → `session_agents.agent_id`/`model_id`
      (**FK nullable**).
- [ ] **Migración idempotente** que pueble `agents`/`models` con los valores de texto
      distintos ya existentes y reconecte cada fila de `session_agents` a su FK.
- [ ] `report`, `list`, `export` y `status` pasan a hacer **JOIN** en vez de leer la columna.
- [ ] Posibles comandos de catálogo (`agents`/`models` para listar/renombrar) — a evaluar.
- [ ] Retirar la doble escritura de `start` en `sessions.agent`/`model` y subir
      `user_version`. Requisito previo: ninguna instalación < 0.3.0 en uso (pipx y otros
      equipos que usen la BD).

**Criterio de aceptación:** las sesiones existentes quedan reconectadas a sus agentes/modelos
por FK; `report --model` sigue dando los mismos totales que antes de la migración.

---

## Fase 13 — Extras (futuro)

**Estado:** ⬜ Pendiente

Checklist de tareas candidatas:

- [ ] **Import del histórico:** parsear el `WORKLOG.md` actual (3 sesiones) y cargarlo en SQLite, para no perder el registro previo.
      También pendiente: `iachatexporter-extension` (`WORKLOG.md` en su rama `dev`), con 2
      sesiones. Sus datos no cuadran: dice "5 sessions", y la de 11:40 a 13:00 figura con 140 min
      cuando son 80. Confirmar los tiempos con el usuario antes de cargarlas.
- [ ] Binario standalone con PyInstaller para máquinas sin Python.
- [ ] Export adicional a CSV/JSON para análisis externo.

---

## Fase 14 — Publicación en PyPI (final)

**Estado:** ⬜ Pendiente

**Objetivo:** que cualquiera pueda `pipx install cowork` desde internet.

Checklist de tareas:

- [ ] Verificar que el nombre `cowork` esté disponible en PyPI (si no, elegir alternativa).
- [ ] Cuenta en PyPI (y TestPyPI para ensayar) con token de API.
- [ ] Construir artefactos: `python -m build` (genera `sdist` + `wheel` en `dist/`).
- [ ] Subir con `twine upload` (primero a TestPyPI, luego a PyPI).
- [ ] Completar metadatos para la ficha pública (descripción larga = README, clasificadores, URLs).

**Criterio de aceptación:** `pipx install cowork` funciona en una máquina limpia con acceso a internet.

> Es una acción **pública y permanente**: una versión publicada no se puede sobrescribir. Se hace solo cuando se decida liberar.

---

## Decisiones confirmadas

1. **Nombre del comando:** `cowork`. La carpeta de datos, la BD y el export conservan "worklog".
2. **Sesión huérfana:** ambas opciones. Por defecto avisa y para; `--force` auto-cierra la previa y abre la nueva.
3. **Export:** a demanda únicamente (`cowork export`), nunca automático.

---

## Orden de archivos a crear (para el agente de código)

```
worklog-project/
├── cowork.py               # Fase 1-2: script principal
├── docs/
│   ├── ARCHITECTURE.md     # este diseño
│   └── PLAN.md             # este plan
├── AGENTS.md          # Fase 3: guía breve para el agente (sucesor de COWORK.md)
├── pyproject.toml          # Fase 4: empaquetado
└── README.md               # uso e instalación
```
