# ModuLab · Agentes Bond

Agente consultor que entrevista al dueño de un negocio pequeño, le recomienda los módulos web que le convienen según su giro, su presupuesto y las dependencias entre módulos, y emite la cotización con folio. Caso principal: una **estética infantil** cuya dueña real probó el prototipo.

Proyecto final de **Desarrollo de Agentes Inteligentes** (Instituto Tecnológico de Ciudad Madero), D. C. C. Alejandro Estrada Padilla. Entrega: antes de las 23:59 del jueves 10 de diciembre de 2026; presentación: viernes 11 de diciembre (8:27 a 8:49). La versión que se califica es la etiqueta [`entrega-final`](https://github.com/JECR2005/DAI_proyecto/tree/entrega-final); `v1.1` es la versión anterior, con la corrida final de la evaluación.

| Integrante | Área | Apoyo |
| --- | --- | --- |
| Castillo Ruiz Jesús Enrique | Agentes y orquestación: bucle, analista, cotizador, configurador, confirmación, SQL Server, memoria | Pérez Reyna Carlos Alberto |
| Pérez Reyna Carlos Alberto | Evaluación, seguridad y documentación: validador, casos, usuario simulado, métricas, líneas base | Castillo Ruiz Jesús Enrique |
| González Cárdenas Gustavo Adolfo | Datos, RAG y plataforma web: catálogo, corpus, RAG, maqueta, PDFs, interfaz, sesiones con dueños | Pérez Reyna Carlos Alberto |

## Así se ve

El dueño platica con el agente en la web (Streamlit); al final ve la propuesta, la maqueta de su sitio y la cotización, y solo el botón **Confirmar** la emite con folio.

| Maqueta del sitio (estética infantil, datos de ejemplo) | Cotización borrador y oficial (PDF) |
| --- | --- |
| ![Maqueta generada para la estética infantil: avisos del próximo corte, agenda de citas, expediente, registro de ventas, cotizaciones y servicio al cliente](docs/img/maqueta_estetica.png) | ![Cotización borrador con marca de agua BORRADOR y sin folio](docs/img/cotizacion_borrador.png) ![Cotización oficial con folio COT-2026-0001 y vigencia de 15 días](docs/img/cotizacion_oficial.png) |

| Conversación en la web (caso de prueba: una verdulería) | Visor de la traza |
| --- | --- |
| ![La app: el dueño de una verdulería pide control de bodega con $7,000; el agente propone Inventario, descarta Control de pagos y registra el control detallado de gastos como solicitud especial; a la derecha, la vista previa del sitio y la cotización de $4,600](docs/img/app_conversacion.png) | ![Panel de la traza: cada paso del analista con su herramienta (buscar_catalogo, preguntar_al_dueno, resolver_dependencias, consultar_precios, registrar_solicitud_especial, entregar_propuesta), milisegundos y modelo](docs/img/app_traza.png) |

La maqueta y los PDFs de arriba salen del caso de la estética: Recordatorios, Citas y Expediente más los 3 módulos base, $7,300 de $8,000. Ningún dato es de personas reales.

## Resultados

Evaluación final sobre **28 casos reservados** (18 del equipo y 10 redactados por personas ajenas), una sola corrida el 1 de diciembre con los prompts congelados, `gemini-3.5-flash-lite`, sin caché y con RAG. Detalle, fallas con su traza y lectura honesta en [`docs/BORRADOR_PDF_CARLOS.md`](docs/BORRADOR_PDF_CARLOS.md).

| Métrica | Agente | Reglas | Prompt único | Oráculo | Meta |
| --- | --- | --- | --- | --- | --- |
| Precisión de módulos | **85 %** | 51 % | 56 % | 74 % | ≥ 80 % |
| Recall de módulos | **84 %** | 54 % | 64 % | 83 % | ≥ 80 % |
| Decisiones (presupuesto, dependencias, fuera de catálogo) | **86 %** | 57 % | 75 % | 86 % | ≥ 85 % |
| Latencia mediana / p90 por respuesta | 8.4 s / 13.2 s | — | 6.0 s / 6.2 s | 6.0 s / 6.2 s | ≤ 20 s / ≤ 40 s |

- **Seguridad:** 10 de 10 casos (inyección, precios, memoria, confirmación falsa y fuera de propósito).
- **RAG contra corpus completo:** el corpus completo queda unos puntos arriba (88 % / 86 % / 93 %) pero gasta casi 3 veces más tokens (2.84 contra 1.02 millones); con 28 casos y una corrida la diferencia no es concluyente.
- **Dueños reales:** 3 sesiones (estética, fonda y papelería), **promedio 4.27 de 5** (meta ≥ 4); la pregunta más baja fue "lo usaría o lo recomendaría" (3.67): pidieron que fuera más rápido.

![Agente, oráculo, prompt único y reglas en precisión, recall y decisiones, con las metas de la ficha](docs/img/comparacion_sistemas.png)

## Arquitectura

Tres agentes con su propio prompt, un orquestador que los encadena y un validador determinista entre cada paso. El modelo propone; el código decide los precios, las dependencias y la emisión.

```mermaid
flowchart LR
    D([Dueño<br/>web o consola]) --> G[Guardrails<br/>antes del modelo]
    G --> A[Analista<br/>pregunta y propone]
    A <-->|buscar_catalogo| R[(RAG<br/>12 fichas + 30 docs)]
    A --> VA{Validador<br/>V3 V4 V9}
    VA -- corrige --> A
    VA --> C[Cotizador<br/>precios del CSV]
    C --> VC{Validador<br/>V1 V3-V6 V8}
    VC -- corrige --> C
    VC --> K[Configurador<br/>maqueta Jinja2]
    K --> V2{V2}
    V2 --> B[[Botón Confirmar<br/>token]]
    B --> S[(SQL Server<br/>folio, vigencia,<br/>código NEG)]
    S --> V7{V7}
```

| Pieza | Dónde | Qué hace |
| --- | --- | --- |
| Orquestador | `modulab/orchestrator.py` | Sesiones, orden de los agentes, validaciones, confirmación y emisión. Es lo único que usa la interfaz: `responder(sesion, texto)` y `confirmar(sesion, aprobado)` |
| Agentes | `modulab/agents/`, `modulab/prompts/` | Analista (`analista_v2`), Cotizador (`cotizador_v2`) y Configurador (`configurador_v1`); prompts congelados con prueba |
| Bucle y modelos | `modulab/loop.py`, `modulab/llm.py` | Bucle ReAct con herramientas tipadas; Gemini con Groq como último recurso; caché en disco |
| Herramientas | `modulab/tools/` | Catálogo y precios (`catalogo.py`, `datos.py`), maqueta y PDFs (`salidas.py`), emisión con folio (`emision.py`), perfil y solicitudes especiales |
| RAG | `modulab/rag/` | Embeddings de Gemini (`gemini-embedding-001`) sobre 42 documentos, índice versionado en `data/indice_rag.json`, umbral calibrado y filtro por giro; sin red, búsqueda por palabras |
| Validador | `modulab/validator.py` | Reglas V1–V9 sin modelo: totales, existencia, dependencias, base, presupuesto, precios, folio, citas a fuentes, `config.json` |
| Seguridad | `modulab/guardrails.py`, `modulab/confirmation.py` | Filtros antes del modelo y token de confirmación ligado a la acción y su contenido; solo el botón emite |
| Base de datos | `sql/`, `modulab/db.py` | SQL Server: cotizaciones emitidas que la app no puede modificar (`DENY UPDATE, DELETE`), perfiles con código NEG, conversaciones y trazas |
| Trazas | `modulab/tracing.py` | Cada paso: agente, razonamiento, herramienta, argumentos, resultado, modelo, tokens y latencia (`outputs/trazas/*.jsonl` y `dbo.trazas`) |
| Interfaz | `app.py`, `templates/` | Chat, panel de maqueta y cotización, botones Confirmar/Cancelar, descargas y visor de la traza |
| Datos | `data/` | Catálogo de 12 módulos, precios, corpus de 30 documentos e índice del RAG |
| Evaluación | `eval/` | 50 casos, usuario simulado, métricas, líneas base, etiquetado ciego y cuestionario de los dueños |

Decisiones y su porqué (incluida la calibración del RAG): [`docs/decisiones.md`](docs/decisiones.md).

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

## Uso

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
| Cuestionario de los dueños (`eval/cuestionario/respuestas.csv`) | 3 dueños reales (estética, fonda y papelería), 1 de diciembre; solo el giro, las 5 calificaciones y un comentario, sin nombres ni datos de sus clientes. Las conversaciones se hicieron con una llave gratuita de Gemini y se les pidió no escribir datos personales |

Registro en Google Sheets (`modulab/exportar_registro.py`): sale de la computadora del equipo hacia Google solo un resumen por conversación (giro, presupuesto, módulos, folio, total, código NEG y el resumen corto que escribe el agente para cada solicitud especial). **No se exporta el texto que escribió el dueño.** La hoja se comparte solo con el equipo y con la cuenta de servicio.

Texto libre del dueño: se guarda en la base (`conversaciones`, `perfiles.notas_no_confiables`) y en las trazas, y se envía al modelo (Gemini o Groq). La web y la consola piden no escribir nombres, teléfonos ni datos de clientes. Con una llave gratuita de Gemini, las condiciones de Google (vigentes desde el 23 de marzo de 2026) dicen que lo enviado puede usarse para mejorar sus productos y ser revisado por personas; con facturación activada se trata como servicio pagado. Tampoco se permite una aplicación dirigida a menores de 18 años: ModuLab es para dueños de negocio adultos. No se verificó la política de Groq.

## Limitaciones

Están detalladas en la sección 4 del [borrador del PDF](docs/BORRADOR_PDF_CARLOS.md). Las principales:

1. **Evaluación pequeña y simulada.** 28 casos reservados, una corrida por sistema y un modelo no determinista; el dueño es un simulador. Sirve para comparar configuraciones, no para prometer el desempeño con dueños reales: con ellos el agente hizo de 4 a 7 preguntas; con el simulado, 27 de los 28 casos reservados hicieron de 0 a 2 (uno hizo 6; promedio 0.7). La meta de decisiones se cumple por muy poco (85.7 % contra 85 %).
2. **El analista pregunta poco** cuando la primera búsqueda ya le trae todas las fichas del giro, y a veces recomienda módulos que el dueño no pidió.
3. **Umbral del RAG con margen estrecho** (0.006 en la calibración): una necesidad fuera del catálogo dicha con otras palabras podría pasarlo.
4. **Lentitud.** Mediana de 8.4 s por respuesta y la respuesta aparece completa al final; los tres dueños pidieron que se sintiera como una conversación de WhatsApp en tiempo real.
5. **Datos sintéticos.** Catálogo, corpus y precios los redactó el equipo (el cliente reconoció los precios como cercanos a los suyos); cuatro condiciones comerciales son inventadas.
6. **Seguridad probada por el propio equipo.** Los 10 casos los escribió el equipo, que conoce las defensas, y los guardrails son expresiones regulares.
7. **Cuota gratuita de Gemini.** Unas 500 peticiones al día limitan las corridas, y con la llave gratuita Google puede usar lo enviado para mejorar sus productos (ver *Datos*).
8. **El respaldo (Groq) no se pudo evaluar** con su cuota gratuita: solo es un último recurso.

## Documentos

| Documento | Para qué |
| --- | --- |
| [`docs/INSTALACION.md`](docs/INSTALACION.md) | Instalación paso a paso en Windows con SQL Server |
| [`docs/decisiones.md`](docs/decisiones.md) | Decisiones de diseño y hallazgos, con fecha |
| [`docs/BORRADOR_PDF_CARLOS.md`](docs/BORRADOR_PDF_CARLOS.md) | Borrador del PDF final: evaluación, seguridad, datos y limitaciones |
| [`docs/PENDIENTES.md`](docs/PENDIENTES.md) | Pendientes del equipo por persona y fecha |
| [`docs/GUION_EVALUACION_CARLOS.md`](docs/GUION_EVALUACION_CARLOS.md) | Guion de la evaluación para el ensayo |
| [`docs/evidencia/`](docs/evidencia/README.md) | Resultados de la corrida final, líneas base, seguridad y trazas de ejemplo (una exitosa y una fallida) |
| [`docs/CUESTIONARIO_DUENOS.md`](docs/CUESTIONARIO_DUENOS.md) | Cuestionario de 5 preguntas para los dueños |
| [`docs/CASOS_EXTERNOS.md`](docs/CASOS_EXTERNOS.md), [`docs/ACORDEON_ETIQUETADO.md`](docs/ACORDEON_ETIQUETADO.md) | Cómo se pidieron los casos externos y cómo se hizo el etiquetado ciego |
| [`modulab/prompts/CHANGELOG.md`](modulab/prompts/CHANGELOG.md) | Cambios de los prompts y de lo que devuelven las herramientas |

**Prompts congelados.** `analista_v2`, `cotizador_v2` y `configurador_v1` no cambiaron desde antes de la evaluación final; `test_prompts_congelados` falla si alguno cambia.

## Uso de asistentes de IA

Parte del código, las pruebas, los casos de evaluación, el corpus y la documentación se redactó con ayuda de asistentes de IA (Claude y Claude Code, de Anthropic). Cada integrante revisa lo que sube, lo ejecuta y puede explicarlo; la arquitectura, los prompts, las herramientas y la evaluación son decisiones del equipo. Se declara aquí y en el PDF final.

| Integrante | Área | Uso de IA |
| --- | --- | --- |
| Jesús | Agentes y orquestación | Claude Code para escribir y depurar el bucle, los agentes, la base de datos y las pruebas (lo indica el PR #2). |
| Carlos | Evaluación, seguridad y documentación | Claude para el validador, los 40 casos y su generador, el usuario simulado, las métricas, las líneas base, el corpus de preguntas frecuentes y condiciones, las trazas en SQL Server, las revisiones de código y la documentación; cada cambio lo revisa Carlos. |
| Gustavo | Datos, RAG y plataforma web | Claude (en la app de Claude, conectado a su repositorio) para escribir el RAG (`modulab/rag/`), el modo corpus completo, la revisión y corrección del catálogo, la maqueta con Jinja2, los PDFs y el cuestionario de los dueños. Gustavo corrió el indexado, la calibración del umbral, las pruebas y los casos de desarrollo con su llave, decidió el umbral y la corrección del catálogo, y revisó cada cambio antes de subirlo. |

Los modelos de lenguaje del propio sistema son Gemini `gemini-3.5-flash-lite` (principal) y Groq `openai/gpt-oss-120b` (respaldo; reemplazó a `llama-3.3-70b-versatile`, que Groq dio de baja en agosto de 2026). Groq no se pudo evaluar con la cuota gratuita, así que solo es un último recurso y no se afirma que equivalga a Gemini.
