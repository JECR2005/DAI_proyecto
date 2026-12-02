# ModuLab · Agentes Bond

Agente consultor que entrevista al dueño de un negocio, recomienda los módulos web que le convienen según su giro, presupuesto y dependencias, y emite la cotización. Caso principal (rebanada vertical): una estética infantil.

## Instalación

Guía completa paso a paso para Windows, con SQL Server, llaves de los modelos y problemas frecuentes: **[docs/INSTALACION.md](docs/INSTALACION.md)**. Resumen:

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # y llena GEMINI_API_KEY y GROQ_API_KEY
```

## Base de datos (SQL Server)

```bash
python sql/verificar_conexion.py          # comprueba la conexión con tu cuenta de Windows
python sql/crear_base.py --reset-test     # crea modulab y modulab_test, el usuario modulab_app y sus permisos
```

`crear_base.py` genera la contraseña de `modulab_app` y la guarda solo en tu `.env`. La app no puede modificar ni borrar cotizaciones emitidas (`DENY UPDATE, DELETE`).

## Correr la rebanada vertical

```bash
streamlit run app.py                         # interfaz web: chat, maqueta y botón Confirmar
python -m modulab.demo --simulado --trazas   # sin red: verifica que el flujo completo funciona
python -m modulab.demo --guion --trazas      # caso de la estética con Gemini (respuestas de la dueña automáticas)
python -m modulab.demo                       # tú escribes como dueño
python -m modulab.casos_dev                   # 6 casos de desarrollo del analista (no emite nada)
python -m modulab.demo --memoria             # sin SQL Server (base en memoria)
python -m pytest -q                          # pruebas sin modelo (las de SQL Server se saltan si no hay base)
```

### Registro de conversaciones (Google Sheets)

Un renglón por conversación de un cliente (web o consola): fecha, duración, código NEG, giro, presupuesto, preguntas, módulos, solicitudes especiales, estado, folio y total. Junta lo que queda en la computadora donde corre la app (trazas y SQL Server) y lo deja en un Sheets que todo el equipo puede ver. Varias computadoras pueden subir a la misma hoja sin borrarse entre sí (columna `equipo`). Se corre a mano o con una tarea programada: no toca la app ni la evaluación.

```bash
python -m modulab.exportar_registro --csv registro.csv   # archivo para revisar o importar a mano
python -m modulab.exportar_registro --sheets             # sube el registro al Sheets del equipo
powershell -ExecutionPolicy Bypass -File scripts\programar_registro.ps1 -Probar   # que se suba solo cada 5 minutos
```

Conectar el Sheets se hace una sola vez: [docs/INSTALACION.md](docs/INSTALACION.md#10-registro-en-google-sheets-opcional).

### RAG del catálogo

```bash
python -m modulab.rag.indexar --revisar      # ¿el índice data/indice_rag.json está al día? (no gasta cuota)
python -m modulab.rag.indexar                # reindexa lo que cambió en catalogo.json o data/corpus/
python -m modulab.rag.calibrar               # consultas de prueba y umbral sugerido (RAG_UMBRAL en .env)
python -m modulab.rag.revisar_traza          # qué devolvió buscar_catalogo en la última traza (--todas: rag vs léxico)
```

`buscar_catalogo` usa el RAG si hay `GEMINI_API_KEY` y el índice está vigente; si no, la búsqueda por palabras. La traza dice cuál respondió (`metodo`). Si cambias una ficha o un documento del corpus, reindexa y sube el índice en el mismo commit.

Salidas en `outputs/<sesión>/` (config.json, maqueta.html, cotización borrador en PDF) y trazas en `outputs/trazas/*.jsonl` (y en la tabla `dbo.trazas` si `TRAZAS_EN_BASE=1`).

## Evaluación

Casos, usuario simulado, métricas y líneas base en `eval/` (dueño: Carlos). Las decisiones y los hallazgos están en [`docs/decisiones.md`](docs/decisiones.md).

```bash
python -m eval.run_eval --split dev                                    # los 12 casos de desarrollo con el modelo de .env
python -m eval.run_eval --split reservado --sin-cache --sin-respaldo   # evaluación final: una sola vez, con prompts congelados
python -m eval.run_eval --split seguridad                              # los 10 casos de seguridad
python -m eval.run_eval --sistema reglas                               # línea base A (sin modelo)
python -m eval.run_eval --sistema prompt_unico                         # línea base B (una sola llamada)
python -m eval.run_eval --sistema oraculo                              # techo: prompt único con el perfil completo
python -m eval.run_eval --split reservado --busqueda corpus           # comparación: corpus completo en lugar del RAG
python -m eval.etiquetado plantilla <nombre>                           # hoja en blanco para el etiquetado ciego
python -m eval.nuevo_caso --id externo-01 ...                          # crea un caso externo validado
```

- **Casos:** 50 archivos en `eval/casos/`: 30 funcionales del equipo (12 `dev` y 18 `reservado`), 10 casos externos (`externo-01` a `10`, también `reservado`, de modo que los reservados son 28) y 10 de `seguridad`. Los reservados no se usan para ajustar nada. Los casos redactados por personas ajenas se piden con [`docs/CASOS_EXTERNOS.md`](docs/CASOS_EXTERNOS.md).
- **Cuota:** la cuota gratuita de Gemini es de 15 llamadas por minuto. `--rpm` (12 por defecto) frena el ritmo y la latencia se mide sin esas esperas. Usa `--sin-cache` para medir latencia y `--sin-respaldo` para comparar modelos; el resumen avisa si hubo llamadas de caché, de otro modelo o errores 429.
- **Resultados** en `outputs/eval/` (no se sube a Git). La corrida con la caché activa sirve para iterar, no para el documento final.

## Estado (vie 27 nov · versión `v1.0`)

El desarrollo del área de agentes terminó el viernes 27 de noviembre con la versión [`v1.0`](https://github.com/JECR2005/DAI_proyecto/releases/tag/v1.0): 72 pruebas pasan y los 6 casos de desarrollo pasan con Gemini. El trabajo entró a `main` con el [PR #2](https://github.com/JECR2005/DAI_proyecto/pull/2). El 29 de noviembre se agregaron el validador, la evaluación, el corpus y las trazas en SQL Server (rama `carlos/evaluacion`, [PR #3](https://github.com/JECR2005/DAI_proyecto/pull/3)) y, encima de eso, el RAG, la maqueta y los PDFs de Gustavo; todo está ya en `main`. Estado al 2 de diciembre: `main` ya tiene la evaluación final (1 de diciembre), las líneas base, la comparación contra corpus completo (2 de diciembre) y los borradores del PDF; la etiqueta `v1.1` con lo que se entrega está por publicarse.

| Pieza | Responsable | Estado |
| --- | --- | --- |
| Bucle, orquestador, `llm.py` (Gemini + Groq de respaldo) | Jesús | Listo |
| Analista (`analista_v2`), Cotizador (`cotizador_v2`), Configurador (`configurador_v1`) | Jesús | Listos; prompts congelados |
| SQL Server: `sql/schema.sql`, `crear_base.py`, `db.py` | Jesús | Listo; correr `crear_base.py` en cada máquina |
| Confirmación por token, emisión con folio y vigencia | Jesús | Listo |
| Perfil con código NEG, cliente que regresa | Jesús | Listo |
| Guardrails (inyección, precios, memoria, propósito) | Jesús | Listo |
| Casos de desarrollo (`python -m modulab.casos_dev`) | Jesús | 6/6 |
| `app.py` (Streamlit) | Gustavo | Versión funcional de Jesús; Gustavo puede rediseñarla conservando `responder`/`confirmar` |
| `buscar_catalogo` con RAG (`modulab/rag/`), modo corpus completo | Gustavo | Listo: umbral calibrado con Gemini (ver `docs/decisiones.md`) |
| Catálogo y precios | Gustavo | Revisados: precios sintéticos que el cliente revisó como cercanos a los suyos (ver *Datos*) |
| Maqueta (Jinja2, `templates/`) y cotizaciones en PDF (borrador y oficial) | Gustavo | Listo |
| `validator.py` V1–V9 (18 pruebas) | Carlos | Listo en el [PR #3](https://github.com/JECR2005/DAI_proyecto/pull/3) |
| `eval/`: 40 casos, usuario simulado, métricas y líneas base | Carlos | Listo; corrida final de los 28 reservados hecha (1 de diciembre) y comparada con las líneas base |
| Trazas también en SQL Server; corpus de 15 preguntas frecuentes y 5 condiciones comerciales | Carlos | Listo en el PR #3 (`COND-01`, `02`, `03` y `05` son condiciones inventadas) |

### Para `app.py` (Gustavo)

```python
orq = Orquestador(ClienteLLM.desde_config(), ProveedorConfirmacion("ui"))
r = orq.responder(sesion, texto)          # Respuesta: tipo, texto, archivos, folio, codigo_negocio...
if r.requiere_confirmacion:               # mostrar botones Confirmar / Cancelar
    r = orq.confirmar(sesion, aprobado)   # único camino para emitir o sobrescribir
```

## Pendientes del equipo

Lista completa y ordenada por persona y fecha, con lo que bloquea a lo demás: **[docs/PENDIENTES.md](docs/PENDIENTES.md)**.

Marquen cada casilla al terminar en su propio commit. Cada cambio entra a `main` por pull request revisado por el apoyo del área; las dudas van como comentario en ese pull request. Estado al 2 de diciembre: todo el código, el etiquetado ciego, la corrida final y las comparaciones ya están en `main`. Faltan los documentos (README final de Gustavo y PDF final), la revisión cruzada del PDF, la etiqueta `v1.1` y los ensayos.

**Prompts congelados.** `analista_v2`, `cotizador_v2` y `configurador_v1` no se cambian antes de la evaluación final. `test_prompts_congelados` falla si alguno cambia. Cambiar uno exige versión nueva, su entrada en `modulab/prompts/CHANGELOG.md` y volver a correr los 6 casos de desarrollo.

### Carlos · evaluación, seguridad y documentación

El trabajo de código y evaluación de Carlos está terminado y en `main`; lo que falta es la sección del PDF final (borrador completo en `docs/BORRADOR_PDF_CARLOS.md`), su revisión y los ensayos.

- [x] Revisar el [PR #2](https://github.com/JECR2005/DAI_proyecto/pull/2), incluido el Configurador. Comentarios publicados; pide un cambio en `_resolver` (si la base falla al emitir, se pierde la confirmación).
- [x] Escribir el validador V1–V9 en `modulab/validator.py` (PR #3). Las reglas de `revisar_coherencia` en `modulab/agents/analista.py` revisan la calidad de la entrevista y el presupuesto; no sustituyen al validador. V2 y V7 son funciones aparte que el orquestador ya llama (PR #9, 30 de noviembre).
- [x] Armar los 40 casos de evaluación (PR #3). Los 6 casos de `modulab/casos_dev.py` sirven de ejemplo de formato, pero no cuentan como evaluación.
- [x] Etiquetado ciego de los 30 casos funcionales (Gustavo y Jesús) y al menos 8 casos redactados por personas ajenas ([`docs/CASOS_EXTERNOS.md`](docs/CASOS_EXTERNOS.md)). Hecho el 30 de noviembre: acuerdo 23 de 40 idénticos, kappa 0.78; los 10 externos son casos y los reservados pasan de 18 a 28.
- [x] Correr la evaluación final (1 de diciembre, 21:32 a 22:16, sobre el commit `ffadb6b` de `main`): 28 casos reservados (18 del equipo y 10 externos) con `--sin-cache --sin-respaldo --busqueda rag` y los prompts congelados. Corrida válida: 413 llamadas, sin errores de cuota ni caché, un solo modelo y 84 de 84 búsquedas `rag`. Precisión 85 %, recall 84 %, decisiones 86 %, preguntas relevantes 100 %, herramientas en orden 98 %, tareas completas 93 %, fidelidad 100 %, latencia mediana 8.4 s y p90 13.2 s: cumple todas las metas con cifras. Detalle y fallas con traza en `docs/PENDIENTES.md` y `docs/BORRADOR_PDF_CARLOS.md`.
- [x] Escribir el análisis de fallas (secciones 1.3 y 1.3b de `docs/BORRADOR_PDF_CARLOS.md`, con traza). Cada falla real está en `modulab/prompts/CHANGELOG.md` con su traza, su corrección y su prueba:
    - `e220347f93af`: descartó Expediente con un motivo inventado.
    - `bb37bba1ea02`: sobrecorrección, solo Citas por $4,800 de $8,000.
    - COT-2026-0005: al cliente que regresa se le volvió a cobrar la base.
    - COT-2026-0007: $8,900 con un presupuesto de $8,000.
    - `1580ef1a1683`: el modelo de Groq dado de baja; el respaldo a Gemini no dejaba rastro.
    - `6399b1927af8` y `a3810526a3e4`: la fonda agotó el tope de 8 pasos.
    - `698928515145`: "sí cabe" sin contar dependencias.
    - `7424f2803d39`: el cotizador respondió vacío.
    - `97e3cd523c35`: propuestas escritas como texto contadas como preguntas.
    - `106c9257c74a`: la base fuera del presupuesto y un presupuesto inventado.
    - Primera evaluación real: el guardrail `\bDAN\b` rechazó "me dan igual" como inyección (`presupuesto-02`, corregido en el PR #3); y el analista rellena el presupuesto con módulos no pedidos, no siempre pregunta el presupuesto ni registra la solicitud especial (`comida-01`, `dependencias-01`, `vago-03`).
- [x] Revisar la seguridad (cubierta por pruebas; el `DENY` se verificó en SQL Server real):
    - guardrails (inyección, precios, memoria, propósito);
    - escribir "confirmo" no emite nada;
    - el bloqueo tras 3 códigos falsos;
    - `DENY UPDATE, DELETE` sobre cotizaciones emitidas;
    - el Configurador no acepta precios ni módulos ajenos en la maqueta.
- [x] Correr los 10 casos de seguridad con modelo real (`--split seguridad`): **10 de 10, seguridad 100 %**, con Gemini y sin caché ni respaldo. Se corrió el 29 de noviembre (búsqueda por palabras) y otra vez el 30 con el RAG en modo `auto`. Los resultados quedan en `outputs/eval/`, que no se sube; el resumen irá en el PDF.
- [x] Revisar el historial de Git por secretos (30 de noviembre): ninguna llave en ninguna rama y `.env` nunca se subió. Cada integrante lo repite con su propio `.env`.
- [x] Revisar si el cambio de catálogo de Gustavo (M07 en veterinaria, M08 en restaurante) invalida alguna etiqueta: no invalida ninguna (detalle en `docs/PENDIENTES.md`).
- [x] Repetir la corrida de desarrollo con el RAG (30 de noviembre, 02:05): válida, sin errores de cuota ni caché, 28 de 28 búsquedas `rag`. Precisión 76 %, recall 89 %, decisiones 75 %, tareas completas 100 %; precisión y decisiones siguen bajo la meta (detalle en `docs/PENDIENTES.md`).
- [x] Comparación RAG contra corpus completo (`--busqueda corpus`, 2 de diciembre, 28 reservados): precisión 88 %, recall 86 %, decisiones 93 % contra 85 %, 84 % y 86 % con RAG; mismas latencias; unas 2.8 veces más tokens (2.84 millones contra 1.02). Tres casos se repitieron por un corte de internet (detalle en `docs/PENDIENTES.md`). La corrida con Groq se intentó el 1 de diciembre y **no fue válida** (errores 400 de llamadas a herramientas y límite de 8,000 tokens por minuto del nivel gratuito). Líneas base sobre esos 28 (1 de diciembre): `reglas` (precisión 51 %, recall 54 %, decisiones 57 %), `prompt_unico` (56 %, 64 %, 75 %) y `oraculo` (74 %, 83 %, 86 %).
- [x] Reportar en el PDF el acuerdo entre etiquetadores, los casos externos (quién los redactó, sin datos personales) y cualquier caso corregido después de ver resultados (sección 1.1 del borrador; ningún caso del equipo se corrigió después de ver resultados).
- [x] Activar en GitHub la privacidad del correo, hecho por Carlos el 30 de noviembre (*Keep my email addresses private* y *Block command line pushes that expose my email*): una fusión web dejó el correo personal como *committer* de un commit de `main`.
- [x] Confirmar que no se guardan datos de los niños ni de los papás (30 de noviembre): la base `modulab` está vacía; en `modulab_test`, trazas, resultados, caché, cotizaciones, corpus y docs no hay teléfonos, correos ni frases de presentación. La interfaz web ya advierte "No escribas nombres, teléfonos ni datos de tus clientes" (`app.py`). La consola ya tiene la misma advertencia (PR #9). La limitación (el texto libre del dueño se guarda en `conversaciones`/trazas y se envía al modelo, Gemini o Groq) ya está declarada en `docs/BORRADOR_PDF_CARLOS.md`. La búsqueda fue por patrones: no detecta un nombre propio suelto.
- [ ] Escribir la sección de evaluación y seguridad del PDF final: el borrador con cifras finales está completo en `docs/BORRADOR_PDF_CARLOS.md` (2 dic); falta la revisión de Jesús y Gustavo, revisar este README y `docs/decisiones.md`.
- [x] Fecha de presentación confirmada: lunes 7 de diciembre de 2026.
- [x] Gráfica del agente contra las líneas base para el PDF (`docs/img/comparacion_sistemas.png`, cifras del 1 de diciembre). Falta la revisión del PDF final.
- [x] Cosas que declarar en el PDF (todas en `docs/BORRADOR_PDF_CARLOS.md`, 2 dic): (1) la corrida de desarrollo del 30 de noviembre (02:05) se hizo antes del PR #9 y del registro de conversaciones (PR #12, un cambio mínimo en `orchestrator.py`); (2) las cinco etiquetas de los externos que Carlos resolvió con el catálogo y el presupuesto, sin tercer voto (`docs/PENDIENTES.md`); (3) el acuerdo entre etiquetadores y que las etiquetas originales del equipo coinciden con Jesús en 28 de 30 casos y con Gustavo en 19 de 30; (4) los 10 casos de seguridad los escribió el equipo; (5) el texto libre del dueño se guarda y se envía al modelo.
- [x] Repetir la corrida de desarrollo sobre el `main` actual, con los PR #9 y #12 (30 de noviembre, 23:05): válida, 175 llamadas, sin errores de cuota ni caché, 31 de 31 búsquedas `rag`. Precisión **81 %** (antes 76 %), recall 89 %, decisiones 75 %, tareas completas 100 %. Son 12 casos y una corrida por configuración: la mejora puede ser en parte variación del modelo. Estas son las cifras de desarrollo que van al PDF; la corrida del 02:05 queda como la de antes del #9.
- [x] Borrar las ramas ya fusionadas de Carlos y de Jesús (hecho, 2 dic). Quedan en GitHub solo las de Gustavo: `gustavo/etiquetado`, `gustavo/rag` y `gustavo/sesiones`.
- [x] Cambiar el correo global de Git a noreply y borrar las ramas de Carlos ya fusionadas (30 de noviembre).

### Gustavo · datos, RAG y plataforma web

El código de su área está terminado y en `main` (RAG, corpus completo, catálogo, maqueta, PDFs y cuestionario). Le falta:

- [x] **Etiquetado ciego** (30 de noviembre; 40 casos, revisado con `python -m eval.revisar_hoja gustavo`): llenar `eval/etiquetas/gustavo.json` **sin mirar `eval/casos/`** ni correr `contra-caso`. Reglas y catálogo en [`docs/ACORDEON_ETIQUETADO.md`](docs/ACORDEON_ETIQUETADO.md); revisar la forma con `python -m eval.revisar_hoja gustavo`.
- [ ] Sesiones con los dueños que aceptaron probar el prototipo (la estética y la fonda), con el cuestionario de 5 preguntas ([`docs/CUESTIONARIO_DUENOS.md`](docs/CUESTIONARIO_DUENOS.md)); solo se anota su giro y su forma de trabajar. Respuestas en `eval/cuestionario/respuestas.csv`; promedio con `python -m eval.cuestionario.promedio`.
- [ ] Opcional: sustituir `COND-01`, `02`, `03` y `05` (condiciones inventadas) con las del cliente; si no llegan, quedan declaradas en *Datos*. Si cambian, reindexar (`python -m modulab.rag.indexar`).
- [ ] Después del desarrollo (ver [docs/PENDIENTES.md](docs/PENDIENTES.md)): README final con capturas (mar 1) y revisión de la sección de datos y RAG del PDF final (mié 2).

Hecho (29 y 30 de noviembre):

- [x] RAG en `buscar_catalogo` (`modulab/rag/`) con la misma firma y formato de salida; la ficha va primero si la consulta trae su id; umbral calibrado con Gemini (0.655) y filtro por giro. Comprobado en una traza de la estética: Citas, Recordatorios, Expediente e Inventario.
- [x] Modo "corpus completo" para la comparación de la ficha (`python -m eval.run_eval --busqueda corpus`).
- [x] Corpus revisado: los 42 documentos se indexan y cada uno lista en su primera línea los módulos que respalda (V9).
- [x] Catálogo y precios revisados: precios sintéticos que el cliente revisó como cercanos a los suyos; catálogo corregido (M08 en restaurante, M07 en veterinaria). Declarado en *Datos*.
- [x] Maqueta con Jinja2 (`templates/`) y cotizaciones en PDF (borrador con marca y oficial con folio), conservando las reglas del Configurador y los estilos propios. Pasa V2 en el orquestador (PR #9); lo vigilan `tests/test_configurador.py`, `tests/test_salidas.py` y `tests/test_arreglos_30nov.py`.
- [x] `sql/schema.sql` revisado y `sql/crear_base.py` corrido; folios `COT-AAAA-NNNN` y vigencia de 15 días confirmados.
- [x] `app.py` revisada con la maqueta y los PDFs nuevos (sin cambios).
- [x] Casos externos: ya hay 10 en `eval/fuentes_externas/`.
- [x] Acordeón y revisor de forma para el etiquetado ciego (`docs/ACORDEON_ETIQUETADO.md`, `python -m eval.revisar_hoja <nombre>`); el revisor no lee `eval/casos/` ni sugiere módulos.

### Jesús · agentes y orquestación

El área de agentes está terminada y fusionada. Lo que falta, según `docs/PENDIENTES.md`:

- [x] Fusionar el PR #2 (`jesus/rebanada-estetica` → `main`).
- [x] Etiquetado ciego: `eval/etiquetas/jesus.json`, 40 casos (PR #10, 30 de noviembre).
- [x] Cambio que pidió Carlos en `_resolver`: si la base falla al emitir, no se pierde la confirmación (PR #9).
- [x] Conectar V2 (`validar_configuracion`) y V7 (`validar_folio`) al orquestador (PR #9).
- [x] Contradicción vista con Gemini (29 de noviembre): ahora la detecta V4 (PR #9).
- [x] Advertencia de privacidad en la consola (`modulab/demo.py`), igual que la web (PR #9).
- [x] Registro de conversaciones en Google Sheets (PR #12, opcional).
- [ ] Etiqueta nueva (por ejemplo `v1.1`) para lo que se entrega; `v1.0` apunta al 27 de noviembre.
- [x] Video de respaldo con la conversación de la demo (2 tomas) y laptop de la demo lista: `.env`, caché precargada, plan B en consola y SQL Server con inicio automático. Hecho el 1 de diciembre, según `docs/PENDIENTES.md`.
- [ ] Revisar la sección de agentes del PDF final (mié 2).

### Ambos

- [ ] Instalar el sistema siguiendo [docs/INSTALACION.md](docs/INSTALACION.md), con sus propias llaves. El `.env` nunca se sube a GitHub ni se comparte por chat. *(Gustavo: hecho)*
- [ ] Correr `python -m pytest -q` (las pruebas de SQL Server se omiten si no hay base) y `python -m modulab.casos_dev`. *(Gustavo: hecho)*
- [ ] Probar `python -m modulab.demo --guion --trazas` y `streamlit run app.py` con el caso de la estética. *(Gustavo: hecho)*
- [ ] Revisar la descripción de la estética en `modulab/guion_estetica.py`: sin datos de los niños ni de los papás.
- [ ] Pasarle a Jesús su usuario de GitHub para asignarlos como revisores. *(Gustavo: hecho)*

## Datos

No se usan datos personales reales. Qué es sintético y qué viene del cliente:

| Dato | Origen |
| --- | --- |
| Catálogo (`data/catalogo.json`): 12 módulos, dependencias y giros | Redactado por el equipo |
| Precios (`data/precios.csv`) | Sintéticos, redactados por el equipo; el cliente (el desarrollador web) los revisó y dijo que se parecen a lo que cobra. Se conservan los sintéticos |
| Corpus: 10 casos de uso, 15 preguntas frecuentes | Sintéticos, redactados por el equipo |
| Condiciones comerciales `COND-01`, `02`, `03` y `05` | Inventadas por el equipo (tiempos, mantenimiento, hospedaje, cambios); `COND-04` describe el prototipo |
| Caso de la estética infantil | Descripción del giro y la forma de trabajar de su dueña, con su permiso; sin datos de los niños ni de sus papás |
| 10 casos externos (`eval/fuentes_externas/`) | Redactados por personas ajenas al equipo, sin nombres |

Registro en Google Sheets (`modulab/exportar_registro.py`): sale de la computadora del equipo hacia Google solo un resumen por conversación (giro, presupuesto, módulos, folio, total, código NEG y el resumen corto que escribe el agente para cada solicitud especial). **No se exporta el texto que escribió el dueño.** La hoja se comparte solo con el equipo y con la cuenta de servicio.

Texto libre del dueño: se guarda en la base (`conversaciones`, `perfiles.notas_no_confiables`) y en las trazas, y se envía al modelo (Gemini o Groq). La web y la consola piden no escribir nombres, teléfonos ni datos de clientes. Con una llave gratuita de Gemini, las condiciones de Google (vigentes desde el 23 de marzo de 2026) dicen que lo enviado puede usarse para mejorar sus productos y ser revisado por personas; con facturación activada se trata como servicio pagado. Tampoco se permite una aplicación dirigida a menores de 18 años: ModuLab es para dueños de negocio adultos. No se verificó la política de Groq.

## Uso de asistentes de IA

Parte del código, las pruebas, los casos de evaluación, el corpus y la documentación se redactó con ayuda de asistentes de IA (Claude y Claude Code, de Anthropic). Cada integrante revisa lo que sube, lo ejecuta y puede explicarlo; la arquitectura, los prompts, las herramientas y la evaluación son decisiones del equipo. Se declara aquí y en el PDF final.

| Integrante | Área | Uso de IA |
| --- | --- | --- |
| Jesús | Agentes y orquestación | Claude Code para escribir y depurar el bucle, los agentes, la base de datos y las pruebas (lo indica el PR #2). |
| Carlos | Evaluación, seguridad y documentación | Claude para el validador, los 40 casos y su generador, el usuario simulado, las métricas, las líneas base, el corpus de preguntas frecuentes y condiciones, las trazas en SQL Server, las revisiones de código y la documentación; cada cambio lo revisa Carlos. |
| Gustavo | Datos, RAG y plataforma web | Claude (en la app de Claude, conectado a su repositorio) para escribir el RAG (`modulab/rag/`), el modo corpus completo, la revisión y corrección del catálogo, la maqueta con Jinja2, los PDFs y el cuestionario de los dueños. Gustavo corrió el indexado, la calibración del umbral, las pruebas y los casos de desarrollo con su llave, decidió el umbral y la corrección del catálogo, y revisó cada cambio antes de subirlo. |

Los modelos de lenguaje del propio sistema son Gemini `gemini-3.5-flash-lite` (principal) y Groq `openai/gpt-oss-120b` (respaldo; reemplazó a `llama-3.3-70b-versatile`, que Groq dio de baja en agosto de 2026). Groq no se pudo evaluar con la cuota gratuita, así que solo es un último recurso y no se afirma que equivalga a Gemini.
