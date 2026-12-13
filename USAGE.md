# Cómo registrar el tiempo con cowork (guía para el agente)

Guía breve para un agente de IA (o una persona) que trabaja en **cualquier**
proyecto y quiere dejar registrado el tiempo invertido. Estos comandos son
locales y **no consumen tokens**; se ejecutan como cualquier comando de
terminal.

Requisito: tener `cowork` invocable (ver "Invocar cowork desde cualquier
carpeta" en el README). Si no, usa `python /ruta/a/cowork.py` en su lugar.

## Flujo de cada sesión

1. **Al empezar**, parado en la carpeta del proyecto:

   ```bash
   cowork start "Claude Code" "claude-opus-4-8"
   ```

   El agente es el nombre de quien trabaja (ej. `"Claude Code"`, `"Cursor"`);
   el segundo argumento es el modelo (opcional).

   Con **varios agentes**, sepáralos por coma y da un grupo `[...]` de modelos
   por agente, en el mismo orden:

   ```bash
   cowork start "Claude ai, Hostgator ai" "[claude-sonnet-5], [gpt-5.6 Terra, grok-4.6]"
   ```

   Para registrar **trabajo individual** (solo-humano, sin agente de IA):

   ```bash
   cowork start
   ```

   La sesión queda etiquetada como "individual".

2. **Mientras trabajas**, para ver la sesión activa y el tiempo transcurrido:

   ```bash
   cowork status
   ```

   Si te interrumpen un rato, pausa la sesión (el tiempo pausado no cuenta):

   ```bash
   cowork pause "reunión"     # motivo opcional
   cowork resume
   ```

3. **Al terminar**, cierra con un resumen breve de lo hecho:

   ```bash
   cowork end "implementacion del login y pruebas"
   ```

   Si al final **no se usó el agente** o fue otro, corrígelo al cerrar:

   ```bash
   cowork end "resumen" --individual
   cowork end "resumen" --agent "Claude ai" --model "claude-opus-5.5"
   ```

## Corregir agentes después

`cowork agent list`, `add`, `edit`, `remove`, `set` y `clear` corrigen los agentes de la
sesión abierta. Para una cerrada, agrega `--session <ID>` (el ID sale en `cowork list`):

```bash
cowork agent edit 1 --model "claude-opus-5.5" --session 166
cowork agent clear --session 171      # queda como individual
```

No edites la base de datos a mano: el dato se guarda en dos tablas que deben coincidir.
Más detalle en "Corregir los agentes de una sesión" del README.

## Reglas útiles

- **Una sola sesión abierta por proyecto.** Si olvidaste cerrar una anterior,
  `cowork start ... --force` la cierra y abre la nueva.
- Si cierras (`end` o `start --force`) con una pausa activa, se cierra sola en ese instante.
- El proyecto se identifica solo (por marcador `.cowork`, remoto git o ruta);
  no necesitas configurar nada para empezar.
- Si la base de datos no existe, cowork avisa en vez de crearla silenciosamente.
  Usa `cowork init` para crearla por primera vez, o
  `cowork init --db-path <ruta>` para elegir dónde vivirá (ej. disco externo).
- Para pasar a una versión nueva de cowork, sigue la sección "Actualización" del README.
- Consultas cuando quieras: `cowork list` (últimas sesiones),
  `cowork report --model` (tiempo por modelo/proyecto/mes; con varios modelos
  la sesión se reparte en partes iguales, `--full` da el tiempo completo),
  `cowork export` (genera `WORKLOG.md` versionable).
- Si `cowork export` para porque el archivo no lo generó cowork, no uses `--force` sin
  consultarlo con el usuario: puede ser un historial que no está en la BD.
- No ejecutes `init` ni `start` en la carpeta personal: no es un proyecto y cowork para.

## Recomendación para el agente

Si trabajas con un agente de IA, pídele que ejecute `cowork start` al iniciar y
`cowork end "<resumen>"` al cerrar. Así el registro queda casi automático sin
esfuerzo manual.
