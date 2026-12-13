# DEVLOG — cowork CLI

Registro diario de desarrollo, decisiones tomadas y progreso.
Archivo muestra lo más actual al inicio.

---

## 2026-12-12 | Sesión 16 | Fase 11.5 — Protección del export y de la carpeta personal

### Implementado

- `cowork export` avisa y para si el destino no lo generó cowork, o si quedaría vacío por no haber
  sesiones cerradas. `--force` lo reemplaza y guarda antes una copia; si la copia falla, no
  reemplaza. La copia solo se hace en esos dos casos, no al actualizar un export propio.
- Un archivo es propio si una línea **empieza** por la firma del export. Buscar la frase en
  cualquier parte daría por propio un documento que solo la mencione, como `docs/PLAN.md`.
- `status` y `report --this` avisan de un `WORKLOG.md` ajeno cuando no hay sesiones cerradas.
- `init` y `start` paran en la carpeta personal o con su marcador; las consultas solo avisan.
- Versión 0.4.1, sin cambios de esquema.

### Verificación

- `python -m unittest discover tests`: 115 pruebas (16 nuevas). Se introdujeron 11 fallos a
  propósito en una copia y se detectan todos.
- Los dos casos de origen, repetidos sobre una copia de la BD: el `WORKLOG.md` de
  `iachatexporter-extension` ya no se pierde y `start` para en `C:\Users\Ruben`.

### Pendiente

- Limpieza opcional: borrar `C:\Users\Ruben\.cowork` y el proyecto "Ruben" (0 sesiones) de la BD.

---

## 2026-12-12 | Sesión 15 | Fase 11 — Pruebas automatizadas

### Implementado

- Suite con `unittest` (biblioteca estándar; se descartó `pytest` por la regla de no añadir
  dependencias). 99 pruebas: sesiones, pausas, BD y migración de esquema, identidad, reportes,
  export, `migrate agents`, edición de agentes, parser y versión.
- `tests/helpers.py`: entorno aislado por prueba con carpetas, BD, remoto git y reloj simulados.
  `test_agents.py` pasa a usarlo. La suite baja de unos 30 s (52 pruebas) a unos 6 s (99).
- Guía `docs/guides/automated-tests.md`: configurar, ejecutar, crear, modificar y leer fallos.

### Verificación

- La BD real no cambia al ejecutar la suite (mismo hash antes y después).
- Se introdujeron 13 fallos a propósito en una copia de `cowork.py`. Uno no se detectaba
  (`start --force` sin cerrar la pausa activa); se reforzó la prueba y ahora se detectan los 13.
- No aparecieron errores en `cowork.py`; no se modificó.

---

## 2026-12-12 | Sesión 15 | Fase 10 — Edición de los agentes de una sesión

### Análisis previo

El usuario corregía los agentes directamente en la BD cuando abría una sesión con agente y al
final no lo usaba. Al comparar las dos tablas (solo lectura, 231 sesiones) aparecieron 10 que no
coinciden: en 171 y 178 se vació el texto de `sessions` pero quedaron las filas de
`session_agents`; en 166, 187, 198 y 204 a 208 el modelo se corrigió en una sola tabla. El plan
solo cubría la sesión abierta; se amplió a sesiones cerradas y al cierre.

### Implementado

- `cowork agent list|add|edit|remove|set|clear [--session ID]`, con salida `Antes` / `Después`.
- `cowork end --individual` y `cowork end --agent ... [--model ...]`.
- `replace_participants()` como único punto de edición de ambas tablas y
  `participants_to_text()`, inverso del parser.
- README: sección "Actualización" y URL de clonado corregida (apuntaba a un repositorio
  inexistente). Versión 0.4.0, sin cambios de esquema.

### Verificación

- `python -m unittest discover tests`: 52 pruebas (20 nuevas).
- Recorrido en un entorno aislado (`WORKLOG_HOME` temporal).
- Las 10 correcciones, ensayadas sobre una copia y aplicadas después en la BD real (copia previa
  `worklog.db.bak-20261212-181707`): 0 diferencias entre tablas, `integrity_check` ok y `report`
  con el mismo total (230 sesiones cerradas, 35190.8 min).

---

## 2026-10-19 | Sesión 14 | Fase 9 — Registro estructurado de agentes/modelos (multi-agente)

### Análisis previo

Se revisó la propuesta original contra la BD real (150 sesiones, solo lectura) con un
parser prototipo. Faltaban casos: agregadores con varios modelos dentro de un mismo
corchete (`[gpt-5.6 Terra, grok-4.6, gemini-3.1-pro]`), sesiones simples con corchetes
(`[claude-sonnet-5]`, las más comunes), texto vacío `''` en lugar de NULL, comas finales y
un `]]` suelto. Se rediseñó la fase (ver `docs/PLAN.md`). El usuario corrigió a mano las
sesiones ambiguas (ids 20, 21, 25) y la 57; quedaron 0 ambiguas.

Decisiones: `report --model` reparte por defecto en partes iguales entre los modelos de la
sesión (la columna suma el total real) y `--full` da el tiempo completo; se descartó pedir
porcentajes manuales (una decisión más al cerrar cada sesión). Doble escritura temporal en
`start`, que se retira en la Fase 12, protegida por la versión de esquema.

### Implementado

- Tabla `session_agents` (una fila por par agente-modelo, `position` = orden del agente) y
  `PRAGMA user_version = 1`. Con un esquema más nuevo, los comandos que escriben paran.
- `parse_participants()`: parser único para `start` y la migración.
- `cowork migrate agents [--apply]`: vista previa por defecto (tipos, filas, valores
  distintos para detectar erratas, pendientes); `--apply` hace copia de seguridad con la API
  de backup de SQLite y migra. Idempotente.
- `start` acepta varios agentes (`"A, B" "[m1], [m2, m3]"`), rechaza texto ambiguo antes de
  tocar la BD y escribe en `sessions` (texto crudo) y en `session_agents`.
- `status`, `end`, `list`, `report --this` y `export` muestran
  `Claude ai (claude-sonnet-5) · Hostgator ai (gpt-5.6 Terra, grok-4.6)`, con respaldo al
  texto crudo si la sesión no tiene filas. `list` pasa la columna de participantes al final
  y sin truncar; `export` cambia `- Modelo:` por `- Agentes:`.
- `report --model` con reparto igual y `--full`; TOTAL = sesiones distintas y tiempo real.
- Versión 0.3.0.

### Verificación

- `tests/test_participants.py`: 32 pruebas con `unittest` sobre los formatos reales.
- Sobre una copia de la BD real: vista previa = 218 filas en 143 sesiones; `--apply` crea la
  copia de seguridad y migra; una segunda pasada no escribe nada; `report` idéntico antes y
  después (149 sesiones, 23651.8 min); la columna de `report --model` suma el total.
- Sandbox aislado (`WORKLOG_HOME` temporal): start multi/simple/individual/ambiguo,
  `--force`, status, end, list, report, export, sesión "legacy" sin filas (respaldo) y
  guarda de esquema (`user_version = 99` → `start` para, `status` avisa).
- El `cowork.exe` de pipx (anterior a 0.2.0) lee la copia migrada sin problemas.
- BD real: el usuario hizo una copia manual y ejecutó `migrate agents --apply` (copia
  automática `worklog.db.bak-20261019-233631`). Resultado: 218 filas en 143 sesiones (las 7
  sin filas son individuales), `user_version = 1`, `integrity_check` ok, 0 violaciones de FK,
  0 duplicados, `report` idéntico al de antes. La sesión abierta (156) quedó migrada.

---

## 2026-09-21 | Sesión 13 | Fase 8 — Versión visible de cowork

### Implementado

- Constante única `__version__ = "0.2.0"` en `cowork.py` (justo tras los imports).
  Se sube de `0.1.0` a `0.2.0` porque las Fases 5-7 agregaron esquema y
  funcionalidad real (campos opcionales, pausas) desde el `0.1.0` original.
- `pyproject.toml`: `version` estático → `dynamic = ["version"]` +
  `[tool.setuptools.dynamic] version = {attr = "cowork.__version__"}`. Se
  descartó `importlib.metadata` porque falla ejecutando `python cowork.py`
  directo (fuera de una instalación pip/pipx).
- Flag global `cowork --version` con `argparse action="version"`.
- `cowork -h`: se sobreescribe `parser.print_help` del parser raíz (no los de
  los subcomandos) para anteponer `cowork version x.y.z` antes del `usage:`
  normal de argparse.
- `cowork status`: `cowork version x.y.z` como primera línea, impresa antes de
  abrir la BD, así cubre las cuatro ramas (sin proyecto, sin sesión, abierta,
  en pausa) con una sola línea de código.

### Verificación

Sin cambios de esquema ni de datos (riesgo nulo para la BD). Probado en un
proyecto aislado con `WORKLOG_HOME` temporal: `--version`, `-h` (con y sin
subcomando), y `status` en sus cuatro ramas. Confirmado que `cowork start -h` /
`cowork end -h` etc. no llevan la línea de versión (solo el `-h` raíz).

### Documentación

Actualizados `docs/PLAN.md` (Fase 8 → completada) y `README.md` (sección nueva
"Versión" + estado). Sin cambios en `AGENTS.md` (Fase 8 no toca ninguna regla
no negociable).

---

## 2026-09-18 | Sesión 12 (planeación) | Nueva Fase 8 — versión visible; renumeración 8→9 … 13→14

Se agregó al plan la idea de mostrar la versión de cowork en `cowork -h` y `cowork status`
(y `cowork --version`) como **Fase 8**, porque con el lanzador `bin/` del repo y el
`cowork.exe` de pipx en el PATH no se sabe cuál versión corre. Las fases 8-13 anteriores
pasaron a 9-14 (multi-agente 9, edición de sesión 10, pruebas 11, normalización 12,
extras 13, PyPI 14) y se ajustaron las referencias cruzadas en `docs/PLAN.md`. La entrada de
la sesión 11 conserva la numeración vieja a propósito (es histórica). Solo documentación;
no se tocó `cowork.py`.

---

## 2026-09-18 | Sesión 12 | Fase 7 — Sistema de pausas

### Análisis de impacto previo

BD real revisada en solo lectura (106 sesiones, 0 abiertas): la tabla nueva no altera datos
existentes. Riesgos identificados y resueltos: `duration_minutes` se usaba en 7 sitios (se
reemplazó por `net_minutes` en todos para no mezclar bruto/neto); el `report` global no
seleccionaba `s.id`; `session_pauses` se crea después de la reconstrucción de `sessions`
(Fase 5B); `end`/`start --force` deben cerrar la pausa activa.

### Implementado

- Tabla `session_pauses` + índice único parcial (una pausa activa por sesión).
- `cowork pause [motivo]` y `cowork resume`, con errores claros por estado inválido.
- Duración neta en `end`, `status`, `list`, `report`, `report --this` y `export`;
  `status` muestra EN PAUSA, motivo y pausado acumulado.
- `end`/`start --force` con pausa activa: se cierra en ese instante y se avisa.

### Verificación

Sobre copia de la BD real: salida de `report` (4 variantes) idéntica antes/después.
Pausas de prueba con timestamps controlados (100 min − 30 pausados = 70 neto; auto-cierre
con pausa activa = 40). Migración de una BD pre-Fase 5B: sin violaciones de FK e idempotente.

---

## 2026-09-12 | Sesión 11 | Planeación — Nuevas fases 7 a 9 (sin implementación)

### Naturaleza de la sesión

Sesión **solo de análisis y planeación**. No se tocó `cowork.py` ni el core; el objetivo
fue incorporar al plan tres limitaciones de uso identificadas por el usuario al usar la
herramienta en sesiones reales.

### Contexto: tres ideas a analizar

1. **Sistema de pausas.** Al interrumpir el trabajo (para atender algo distinto un rato),
   hoy no hay forma de pausar; la alternativa era cerrar (`end`) y volver a abrir
   (`start`), fragmentando en varias sesiones lo que en realidad es una sola.
2. **Registro multi-agente frágil.** Cuando se trabaja con varios modelos/agentes LLM en
   la misma sesión, el usuario fuerza el dato en las columnas de texto libre `agent`/
   `model` así: `agent = "claude ai, openai, brave ai"` y
   `model = "[claude-sonnet-5], [openai-luna], [ai-grounding]"`, confiando en que el
   orden de ambas listas coincida (relación 1:1 por posición, sin ninguna garantía real).
   Se confirmó que la mayoría de los registros recientes ya están así y que la solución
   debe incluir **migrar esos datos históricos**.
3. **Sin edición de sesión.** Si a mitad de una sesión abierta se suma un segundo
   agente/modelo, no había forma de agregarlo — solo podía reflejarse si se sabía desde
   el `start`.

### Decisiones tomadas

- **Idea 1 → Fase 7 (Sistema de pausas).** Tabla nueva `session_pauses(id, session_id,
  pause_at, resume_at NULL, motivo)` en vez de columnas simples en `sessions`, para
  soportar varias pausas por sesión y guardar el motivo de cada una. Comandos
  `cowork pause [motivo]` / `cowork resume`. `duration_minutes()` pasa a calcular
  **tiempo neto** restando las pausas cerradas; las sesiones históricas (sin filas en
  `session_pauses`) no cambian su duración calculada.
- **Idea 2 → Fase 8 (Registro estructurado de agentes/modelos, multi-agente).** Tabla
  nueva `session_agents(id, session_id, agent, model, posicion, added_at)` con una fila
  por par agente↔modelo, reemplazando el emparejamiento manual por posición.
  `sessions.agent`/`model` quedan como histórico de solo lectura (respaldo crudo, no se
  eliminan). Se define una **migración idempotente y revisable** (`--dry-run`) que separa
  los casos simples (un solo agente/modelo) de los casos "multi" (comas + corchetes,
  emparejados por posición) y deja explícitamente listadas para revisión manual las
  sesiones donde el conteo de agentes y modelos no cuadra.
- **Idea 3 → Fase 9 (Edición de sesión abierta).** Comandos `cowork agent add <agente>
  [modelo]` y `cowork agent list`, con alcance **solo a la sesión abierta actual** (no se
  editan sesiones ya cerradas). Depende de la Fase 8.
- **Reordenamiento de fases:** las fases pendientes existentes se desplazan tres
  posiciones: 7 (Pruebas automatizadas) → 10, 8 (Normalización agentes/modelos con FK) →
  11, 9 (Extras) → 12, 10 (Publicación en PyPI) → 13. La Fase 11 se ajusta para operar
  sobre `session_agents.agent`/`model` en vez de `sessions.agent`/`model`, ya que la
  Fase 8 pasa a ser la fuente de verdad del dato crudo.

### Archivos modificados

- `docs/PLAN.md`: inserción de las Fases 7, 8 y 9 nuevas; renumeración de las Fases 7-10
  existentes a 10-13 con ajustes de texto donde correspondía.
- `DEVLOG.md`: esta entrada.

### Pendiente para próxima sesión

- Implementar Fase 7 (pausas), empezando por el esquema (`session_pauses`) y el cambio en
  `duration_minutes()`.
- Commit de la replanificación (PLAN + DEVLOG).

---

## 2026-07-30 | Sesión 10 | Fase 6 — Mejoras de Status y Reporte de Proyecto
 
### Tareas realizadas
 
- **Mejora de `cowork status`.** Ahora, cuando no hay una sesión abierta, el comando no se limita a decir "No hay sesión abierta", sino que recupera y muestra la fecha y duración de la última sesión cerrada del proyecto.
- **Nuevo reporte específico de proyecto (`cowork report --this`).** Implementación de un resumen detallado del proyecto actual que incluye:
  - Total de sesiones cerradas.
  - Tiempo acumulado en minutos y horas.
  - Fecha del primer y último registro.
  - Detalles de la última sesión (agente, modelo y duración).
- **Verificación de despliegue.** Validada la correcta actualización de la herramienta mediante `pipx install .` para asegurar que los cambios se reflejan en el comando global.
 
---
 
## 2026-07-05 | Sesión 9 | Fase 5 (Etapas A y B) — Portabilidad inicial + campos opcionales

### Etapa B — Campos opcionales (trabajo solo-humano)

- **`sessions.agent` ahora es nullable.** Las BDs nuevas nacen así; las existentes se migran
  de forma **idempotente** reconstruyendo la tabla (SQLite no permite quitar `NOT NULL` con
  `ALTER`): tabla nueva → copia de datos → drop → rename → recrea índices, con
  `foreign_keys OFF` durante la operación. Verificado: sobre una BD "vieja" con `agent NOT NULL`
  y un registro, `notnull` pasó de 1 a 0 sin perder datos y la 2ª pasada no reconstruye.

- **`start` con agente opcional.** El posicional `agente` pasa a `nargs="?"`; `cowork start` sin
  argumentos abre una sesión **individual** (solo humano). No rompe `cowork start <agente> [modelo]`.

- **Formateo tolerante a NULL.** Helper `fmt_agent()` muestra `individual` cuando `agent` es NULL
  en `list`, `status`, `export`, `end` y los mensajes de `start`. El SQL de `report` no cambió.

### Etapa A — Portabilidad inicial de la BD

#### Tareas realizadas

- **Validación de existencia de la BD (fin de la "BD fantasma").**
  `open_db()` recibe un parámetro `create`. Con `create=False` (todos los comandos salvo
  `init`), si la ruta de BD resuelta no existe **avisa y para** con mensaje guía en vez de
  crear una BD vacía. Solo `init` la crea intencionalmente (`create=True`). Así se distingue
  "crear por primera vez" de "ruta ausente inesperada" (disco desconectado).

- **Resumen de BD en `init`, `start` y `status`.**
  Nuevo helper `db_summary_line()` imprime la ruta efectiva de la BD y su fuente
  (`--db` / `WORKLOG_HOME` / `config.json` / default). `init` además indica si el proyecto
  es nuevo o existente.

- **`init --db-path <ruta>`.**
  Persiste la ubicación de la BD en `config.json` (equivale a `config set-db`) y la crea ahí
  en un solo paso, pensado para elegir un disco externo en un equipo nuevo. Avisa si
  `WORKLOG_HOME` está activo (tiene prioridad y anula esa ruta).

### Verificación (sandbox aislado con WORKLOG_HOME temporal)

- `status`/`start` con BD inexistente → avisan y paran (exit 1), sin crear archivo.
- `init` → crea la BD, muestra estado "nuevo" y la ruta/fuente.
- `start`/`status`/`end` con BD existente → funcionan y muestran la ruta.
- BD renombrada (simula disco desconectado) → `start` avisa y **no** recrea BD fantasma.
- `init --db-path` → escribe `db_path` en `config.json`.
- BD real intacta: `cowork config` sigue resolviendo `~/.worklog/worklog.db` (fuente default).

### Nota de diseño

- **`init` es el único punto de creación intencional** de la BD (decisión del usuario).
  El resto de comandos asume que la BD ya existe. Bajo `WORKLOG_HOME`, la capa `config.json`
  se ignora por las reglas de capas de Fase 2.5 (comportamiento esperado y avisado).

### Pendiente para próxima sesión

- **Fase 5 completa (Etapas A y B).** Siguiente: Fase 6 (pruebas automatizadas en `tests/`,
  buena red de seguridad antes de la Fase 7) o Fase 7 (normalización agentes/modelos con FK).
- Commit y push de la Fase 5.

---

## 2026-06-30 | Sesión 8 | Planeación — Replanificación de fases 5 a 9 (sin implementación)

### Naturaleza de la sesión

Sesión **solo de análisis y planeación**. No se tocó `cowork.py` ni el core; el objetivo fue
encaminar dos inconvenientes/ideas del usuario y dejar el plan reorganizado antes de implementar.

### Contexto: dos ideas a analizar

1. **Portabilidad de la BD** entre equipos. El problema observado: en cada PC se crea una BD
   "fantasma" vacía en la ruta por defecto (`[UNIDAD]:\Users\[USUARIO]\.worklog\worklog.db`),
   sin los registros previos. La meta a futuro es sincronización automática (aún sin diseño);
   el paso inicial acordado es manual: llevar la BD en un disco externo y apuntar cada equipo
   a esa ruta vía `config.json`.
2. **Estructura de agentes/modelos:** pasar de texto libre a tablas normalizadas con FK
   nullable, para habilitar trabajo individual (humano solo) sin agente/modelo.

### Decisiones tomadas

- **Idea 1 → Fase 5 (Etapa A).** Enfoque manual y explícito, sin que la app detecte unidades:
  - `init`/`start` mostrarán un **resumen** (proyecto nuevo o no, ruta efectiva de la BD y su fuente).
  - **No crear BD "fantasma":** si la ruta resuelta no existe (disco desconectado o proyecto
    nuevo sin ruta), **avisar y parar** con mensaje guía que incluye el comando de ejemplo
    `cowork config set-db <ruta>`. Sin prompt interactivo.
  - La ruta de la BD vive en **`config.json` local**, NO en el `.cowork` versionado
    (se respetó la regla de Fase 2.5: `.cowork` es identidad, no estado per-máquina; meterle
    la ruta causaría conflictos de merge entre equipos).
- **Avance parcial de Idea 2 → Fase 5 (Etapa B).** Hacer `sessions.agent` **nullable**
  (migración idempotente, sin tablas nuevas todavía) y `start` con agente opcional. El SQL de
  `report` **no cambia** (no agrupa por agente; `model` ya tolera NULL); solo se ajusta el
  formateo de salida en `list`/`status`/`export`/`end` para mostrar `—` en vez de `None`.
- **Idea 2 completa → Fase 7.** Normalización con tablas `agents`/`models`, FK nullable,
  migración del texto a IDs y JOINs. Se reconoce como cambio grande y se separa para mantener
  el core estable.
- **Reordenamiento de fases:** 5 = portabilidad inicial + campos opcionales · 6 = pruebas
  automatizadas (antes "extras") · 7 = normalización agentes/modelos · 8 = extras restantes
  (import histórico, PyInstaller, export CSV/JSON) · 9 = publicación PyPI (final).

### Hallazgo verificado

- `config.json` es código real (`load_config`/`save_config`/`cmd_config`) pero **el archivo no
  existe** en la máquina del usuario: solo se crea al ejecutar `cowork config set-db`. Se revisó
  `~/.worklog/` y solo contiene `worklog.db`. Es comportamiento intencional de Fase 2.5
  (no auto-escribir al leer), no un bug.

### Pendientes anotados (futuro, fuera de fase asignada)

- **Multiplataforma:** la ruta por defecto es solo-Windows; definir comportamiento en
  Linux / macOS / Android.
- **Identificación de unidad por etiqueta de volumen:** resolver la letra a partir del nombre
  del volumen (ej. `COWORK_USB`) para no depender de la letra que asigne el SO. Se explicó el
  concepto al usuario; se aplaza.
- **Sincronización automática** de la BD entre equipos (meta de largo plazo, sin diseño).

### Archivos modificados

- `docs/PLAN.md`: reorganización de fases 5 a 9 con sus checklists y criterios de aceptación.
- `DEVLOG.md`: esta entrada.

### Pendiente para próxima sesión

- Implementar Fase 5 (Etapa A portabilidad + Etapa B campos opcionales).
- Commit de la replanificación (PLAN + DEVLOG).

---

## 2026-06-15 | Sesión 7 | Fase 4 — Empaquetado (instalación local)

### Tareas realizadas

- **`pyproject.toml`**
  Backend `setuptools`, módulo único (`py-modules = ["cowork"]`), entry point `cowork = "cowork:main"` y versión `0.1.0`. Sin dependencias de ejecución (solo build).

- **Verificación en venv aislado**
  `pip install .` construyó `cowork-0.1.0-py3-none-any.whl` y creó el comando `cowork`; `cowork --help` y `cowork config` corrieron correctamente. La instalación no tocó el Python global ni la BD real.

- **`.gitignore`**
  Se ignoran artefactos de build (`build/`, `dist/`, `*.egg-info/`).

- **Documentación**
  README con sección de `pipx install .` (vía recomendada) y los lanzadores `bin/` como alternativa. PLAN: Fase 4 completada.

- **Decisión: publicación en PyPI a una fase aparte**
  Se separó la publicación pública a una nueva **Fase 6** (final), dejando la Fase 4 acotada a instalación local. Versión semántica inicial `0.1.0`.

- **Aclaración Fase 3 vs Fase 4**
  No se solapan en vano: los lanzadores `bin/` (Fase 3) son el respaldo sin herramientas de empaquetado; pipx (Fase 4) es la vía recomendada. Conviven.

### Pendiente para próxima sesión

- El usuario debe instalar `pipx` (no estaba) y ejecutar `pipx install .` para tener el comando global por esa vía.
- Commit y push de Fase 4.
- Fase 5 (extras) o Fase 6 (PyPI) cuando se decida.

---

## 2026-06-15 | Sesión 6 | Fase 3 — Ergonomía + guía de pruebas

### Tareas realizadas

- **Invocación global de `cowork`**
  Lanzadores `bin/cowork.cmd` (Windows) y `bin/cowork` (Linux/macOS) que llaman a `cowork.py` conservando la carpeta actual. Instrucciones de PATH para los tres sistemas en el README. Verificado: `cowork status` funciona desde cualquier carpeta.

- **Guía para el agente (`USAGE.md`)**
  Sucesor de `COWORK.md`: explica de forma breve cuándo correr `start`/`end`, con ejemplos. Pensada para minimizar lectura del agente.

- **Refuerzo de `WORKLOG_HOME`**
  Documentado en el README (instalación y configuración) para llevar la BD a un disco externo o carpeta sincronizada.

- **Guías de prueba manual (`docs/manual-tests/`)**
  `README.md` (índice + propósito) y `portable-identity.md` (con encabezado de alcance: propósito, alcance, fuera de alcance). Aclara que NO son la suite automatizada (esa será de Fase 5, en `tests/`).

- **Dogfooding: `.cowork` del propio repo**
  Al iniciar la sesión, `cowork start` creó el marcador `.cowork` del repo y fijó su `git_remote`.

- **Convención de nombres confirmada**
  Carpetas y archivos en inglés; código fuente en inglés; comentarios de código en español; contenido de documentos en español.

### Pendiente para próxima sesión

- **Push** del commit de Fase 2.5 (`1775e92`) y de los de esta sesión a `origin/main`.
- Iniciar Fase 4: empaquetado con `pipx` (`pyproject.toml` con entry point `cowork`).

---

## 2026-06-15 | Sesión 5 | Fase 2.5 Etapa B — Implementación

### Tareas realizadas

- **Almacenamiento configurable**
  `config.json` (gestionado por comandos, no auto-escrito al leer) y resolución de la BD por capas: `--db` → `WORKLOG_HOME` → `config.json` → default. Nuevo comando `config` (muestra ruta efectiva + fuente) y `config set-db <ruta>`. Flag global `--db`.

- **Identidad de proyecto portable**
  Esquema migrado idempotente: `uid` (UUID4) con índice único + `git_remote`; `path` pasa a informativo. Resolución por capas: marcador `.cowork` → URL del remoto git (https/ssh normalizadas) → ruta. `find_project` (lectura) y `ensure_project` (creación + escribe marcador). Detección de duplicados de nombre e `init --link <uid>`.

- **Comandos adaptados**
  `start`, `end`, `status`, `list`, `export` resuelven el proyecto por identidad, ya no por ruta.

- **Documentación**
  `AGENTS.md` (reglas 1, 2, 4, 5), `README.md` (config e identidad) y `docs/PLAN.md` (Fase 2.5 completada).

- **Pruebas manuales en sandbox aislado**
  Con `WORKLOG_HOME` temporal y proyectos falsos se verificaron las 3 capas de identidad, normalización https/ssh, detección de duplicados y `--link`. La migración de la BD real no perdió datos.

### Pendiente para próxima sesión

- Decidir nombre/ubicación de una guía de pruebas manuales (propuesta: `docs/pruebas/identidad-portable.md` con encabezado de alcance).
- Generar el `.cowork` del propio repo (dogfooding, previsto para Fase 3).
- Iniciar Fase 3: `cowork` invocable desde cualquier carpeta.

---

## 2026-06-15 | Sesión 4 | Fase 2.5 Etapa A — Análisis y diseño

### Tareas realizadas

- **Diagnóstico de portabilidad**
  Se identificó que identificar el proyecto por la ruta absoluta falla con disco externo (cambia la letra), otro equipo u otro usuario.

- **Diseño por capas**
  Se separó "dónde viven los datos" (config) de "quién es el proyecto" (identidad). Decisiones: config en JSON; identidad por `uid` estable (UUID4) resuelto por capas; el marcador `.cowork` (solo `id` + `name`) es etiqueta de identidad versionable, no estado.

- **Documentación del diseño**
  Nueva sección `ARCHITECTURE.md` §11 y `docs/PLAN.md` (Fase 2.5 con etapas de análisis e implementación). Se corrigió además el mensaje corrupto del commit de Fase 2 (amend) y se commiteó la documentación.

---

## 2026-06-15 | Sesión 3 | Fase 2 — Consultas y export

### Tareas realizadas

- **Comando `list [-n N]`**
  Lista las últimas N sesiones (default 10) del proyecto actual en tabla legible: ID, agente, modelo, inicio, fin y duración. La sesión abierta se muestra con duración en vivo y "— (abierta)" en Fin.

- **Comando `report [--project] [--month] [--model]`**
  Agregados de tiempo (sesiones, minutos, horas) con flags combinables; orden por minutos desc y fila TOTAL. Decisión: la agregación se hace en Python reutilizando `duration_minutes()`, no con `SUM`/`GROUP BY` en SQL, porque la duración no se almacena y restar timestamps ISO 8601 con offset en SQL es frágil. `report` tiene alcance global (todos los proyectos) y solo cuenta sesiones cerradas.

- **Comando `export [--md] [--path]`**
  Genera `WORKLOG.md` del proyecto actual desde la BD: encabezado con totales (sesiones, minutos, horas, última sesión) y sesiones en orden descendente con agente, modelo, inicio, fin, duración y resumen. Es la única escritura autorizada dentro del repo; vista derivada, no se edita a mano. Se generó el `WORKLOG.md` inicial del proyecto.

- **Helper `fmt_duration` extraído**
  Formateo de minutos a `Xh YYm` reutilizado por `list` y `export`.

- **Corrección en `docs/PLAN.md`**
  Se detectó que la línea `**Estado:**` se repetía idéntica en las 5 fases (`[ ] Pendiente / [x] Completada`), haciendo parecer que todas estaban completadas. Se añadió una sección "Estado de fases" como lista de overview y se dejó un estado real único por fase (solo Fase 1 y 2 completadas).

### Pendiente para próxima sesión

- Retomar el análisis de **identidad portable del proyecto** (ruta absoluta falla con disco externo, otro equipo u otro usuario). El usuario tiene una propuesta propia por revisar.
- Iniciar Fase 3: añadir `cowork` al PATH y guía breve para el agente.

---

## 2026-06-14 | Sesión 2 | Subida a GitHub y licencia MIT

### Tareas realizadas

- **Licencia MIT agregada**
  Archivo `LICENSE` con copyright a nombre de Rubén Orozco (drincastX). Decisión: MIT por ser permisiva y requerir que se mantenga el aviso de autoría en cualquier copia o uso del código.

- **README actualizado**
  Se agregó sección de autor con enlace al perfil de GitHub, instrucciones de instalación, uso con los comandos reales de Fase 1, estado de fases y referencia a la licencia.

- **Repositorio subido a GitHub**
  Repo público en `https://github.com/drincast/cowork`. Se corrigió la URL del remote (nombre de usuario `drincast`, no `drincastX`).

- **Registro de sesión en BD**
  Primera sesión registrada con `cowork` en producción: 23 minutos, agente Claude Code (claude-sonnet-4-6).

### Pendiente para próxima sesión

- Iniciar Fase 2: comandos `list`, `report` y `export`.

---

## 2026-06-14 | Sesión 1 | Implementación Fase 1 — Núcleo funcional

### Tareas realizadas

- **Git init y configuración base del repositorio**
  Se inicializó el repositorio local (`git init`) con rama `main`. Se configuró identidad de git para el repo (`drincastX`, `drincast@gmail.com`). El repositorio aún es solo local; se subirá a GitHub una vez se revise y apruebe el estado actual.

- **Creación de `.gitignore`**
  Incluye `venv/`, `*.db`, `__pycache__/`, `*.pyc` y `.env`. Garantiza que la base de datos SQLite y los ambientes virtuales nunca se versionen.

- **Regla de ambiente virtual agregada a `AGENTS.md`**
  Se añadió la Regla 8: el proyecto es Python y se debe usar siempre un ambiente virtual (`venv`) para no instalar nada en el Python global del sistema. El directorio `venv/` va en `.gitignore`.

- **Checklists de fases en `docs/PLAN.md`**
  Cada fase ahora tiene un estado (`Pendiente` / `Completada`) y una lista de tareas con casillas Markdown (`- [ ]` / `- [x]`). La Fase 1 quedó completamente marcada como hecha.

- **Implementación de `cowork.py` — Fase 1 completa**
  Script principal con solo biblioteca estándar de Python (3.14.5). Implementa:
  - `cowork init [nombre]` — registra o renombra el proyecto actual por ruta absoluta.
  - `cowork start <agente> [modelo] [--force]` — abre sesión con timestamp ISO 8601 + offset local (`-05:00`). Detecta sesión huérfana: avisa y para por defecto; `--force` la auto-cierra y abre la nueva.
  - `cowork end [resumen]` — cierra la sesión abierta, calcula duración en minutos. Error claro si no hay sesión.
  - `cowork status` — muestra sesión activa y tiempo transcurrido en vivo.
  - Auto-creación del esquema SQLite si la BD no existe (idempotente).
  - Corrección de encoding UTF-8 para consola Windows.

- **Verificación en dos proyectos**
  Se probaron los cuatro comandos en `cowork` y en `iachatexporter-extension` de forma independiente. La BD en `~\.worklog\worklog.db` quedó con datos correctos: dos proyectos separados, timestamps con offset `-05:00`, sin mezcla de sesiones.

- **Decisiones de diseño confirmadas (no repreguntar)**
  - La BD y la carpeta de datos usan "worklog" (`~/.worklog/worklog.db`); el comando usa "cowork".
  - No se convierte a UTC; se almacena la hora local con offset explícito.
  - Sin columna de duración en la BD; se calcula al vuelo.
  - Export a demanda únicamente (`cowork export`, Fase 2).

- **Commit inicial creado**
  `42c942e — feat(fase1): implementacion completa del nucleo funcional cowork`

### Pendiente para próxima sesión

- Subir a GitHub: crear repo remoto → `git remote add origin` → `git push`.
- Iniciar Fase 2: comandos `list`, `report` y `export`.
- Evaluar si agregar `cowork` al PATH de Windows antes de la Fase 2 (para no escribir la ruta completa al script en cada llamada).
