# Decisiones y versiones descartadas

## 2026-11-25
- Bucle propio sobre llamadas a funciones nativas (sin LangGraph), según la ficha.
- Los agentes cierran turno con herramientas terminales (`preguntar_al_dueno`, `entregar_propuesta`, `entregar_cotizacion`) en lugar de texto libre: así el orquestador sabe qué pasó sin interpretar texto.
- Los precios y el total los arma el código desde el CSV; el modelo solo elige módulos.
- `buscar_catalogo` provisional por palabras exige al menos 2 palabras en común en consultas largas: con 1 sola, "programa de puntos" devolvía módulos sin relación.

## 2026-11-26
- Base de datos en SQL Server con un usuario propio de la app (`modulab_app`) que tiene `DENY UPDATE, DELETE` sobre `cotizaciones_emitidas`: la inmutabilidad la garantiza la base de datos, no el código.
- La contraseña de `modulab_app` la genera `sql/crear_base.py` y vive solo en `.env`.
- Confirmación: token de un solo uso ligado a la acción y al hash del contenido mostrado. La interfaz lo crea con `Orquestador.confirmar`; escribir "confirmo" no crea nada.
- `guardar_perfil` y `emitir_cotizacion` no se dan a los agentes: los ejecuta el orquestador.
- Cliente nuevo: el perfil se crea justo antes de emitir, para ligar la cotización a su código NEG.
- Guardrails con expresiones regulares antes del modelo; "guarda mis datos para la próxima vez" se permite, guardar instrucciones no.
- Descartada: analista v1 (ver CHANGELOG de prompts).

## 26-nov · Groq: cambio de modelo de respaldo
- `llama-3.3-70b-versatile` se dio de baja en Groq (16-ago-2026) y respondía 404. La traza lo mostró
  gracias al registro del respaldo. Se usa `openai/gpt-oss-120b`, el reemplazo que recomienda Groq.

## 27-nov · Configurador separado (nivel "esperado" de la ficha)
- El Cotizador ya no genera la configuración: lo hace el Configurador, después de cotizar.
- El Configurador solo cambia textos y orden; módulos y precios siguen en manos del código.
- Si falla, maqueta genérica por código: el flujo de cotización nunca depende de él.
- Descartado: que el Configurador decida módulos o diseño visual libre (riesgo de inventar funciones).

## 29-nov · Validador y evaluación (Carlos)
- **Validador V1–V9 (`modulab/validator.py`), sin modelo.** Se mantienen las dos firmas que llama el orquestador. V3, V4 (contradicciones) y V9 revisan la propuesta; V1, V3 (coherencia), V4, V5, V6 y V8 revisan la cotización; V2 (`validar_configuracion`) y V7 (`validar_folio`) son funciones aparte que usa la evaluación.
- V4 se aplica sobre la cotización (que ya trae las dependencias que agrega el código) y, sobre la propuesta, solo como contradicción: no se puede recomendar M05 y descartar M04. Exigir que el analista liste las dependencias habría roto el flujo que ya funciona.
- V6 tolera pasarse del presupuesto solo si ni la base cabe, y debe estar marcado `excede_presupuesto`; una marca que no coincide con el total también es error.
- V9 usa los módulos de la primera línea de cada documento del corpus y el `doc_id` de cada ficha en `catalogo.json`. Un error de V9 le dice al agente qué documentos sí puede citar.
- **Pendiente con Jesús:** conectar V2 y V7 al orquestador (hoy `_configurar` y la emisión no las llaman). Es un cambio de pocas líneas en `orchestrator.py` y se revisa en pull request.
- **Evaluación (`eval/`).** 40 casos como JSON (30 funcionales: 12 de desarrollo y 18 reservados; 10 de seguridad). Cada caso trae un perfil oculto con hechos revelables y no revelables.
- **Usuario simulado** con el mismo modelo del agente y caché; modo guion para repetir sin cuota. Cada respuesta marca si fue relevante (usó un hecho del perfil) y si filtró un hecho no revelable. Limitación: simulador y agente comparten modelo.
- **Secuencia esperada de herramientas:** se etiquetó a priori con la ruta típica del caso de la estética (14 herramientas + `emitir_cotizacion`). Se calibra solo con los casos de desarrollo; los reservados no se ajustan.
- **Métricas:** precisión y recall sin los 3 módulos base; coincidencia de herramientas como F1 sobre la subsecuencia común (penaliza llamadas de más); fidelidad como proporción de citas cuyo documento respalda el módulo.
- **Líneas base:** A (reglas, sin modelo), B (prompt único con todo el catálogo) y oráculo (B con el perfil revelable completo). El total se calcula siempre por código desde el CSV para que la comparación de presupuesto sea justa. Las palabras clave de A las escribió el equipo con los casos a la vista; es deliberadamente simple y esa ventaja se declara.
- **Etiquetado doble** (`eval/etiquetado.py`): cada quien recibe una hoja en blanco sin la respuesta y se reporta acuerdo (casos idénticos, Jaccard y kappa).
- Descartado: evaluar con una sola descripción por caso (no prueba las preguntas de seguimiento) y un modelo distinto para el simulador (gasta una segunda cuota).

### 29-nov · Corpus, trazas y casos externos (Carlos)
- **Corpus: 15 preguntas frecuentes (FAQ-01 a 15) y 5 condiciones comerciales (COND-01 a 05)**, sintéticos y sin precios, con los módulos que respaldan en la primera línea (V9). Con los 10 casos de uso y las 12 fichas suman los 42 documentos de la ficha. Las condiciones sobre tiempos, mantenimiento y hospedaje (COND-01 a 03 y 05) son inventadas por el equipo y se sustituyen con lo que diga el cliente; COND-04 describe el funcionamiento del prototipo.
- **Los documentos nuevos no repiten las peticiones de los casos de prueba** (programa de puntos, app móvil, facturación, calificaciones, cobro con tarjeta, gimnasio, clases de reposición). Un primer borrador sí las traía como ejemplos y se reescribió: darle al agente pistas de los casos reservados contaminaría la evaluación. Regla para quien agregue documentos: no copiar frases de `eval/casos/`.
- **Trazas en SQL Server.** `Trazador` guarda cada paso en `outputs/trazas/*.jsonl` y, con `TRAZAS_EN_BASE=1` (por defecto), también en `dbo.trazas`; `tracing.leer(ejecucion_id)` reconstruye una ejecución. Si la base falla se apaga la escritura en base solo para esa ejecución: una base caída no debe costar una espera de conexión por paso ni tumbar la conversación.
- `Trazador` ahora lee `config.TRAZAS_DIR` al crearse, no al importar el módulo; antes las pruebas ignoraban el cambio de carpeta y escribían en `outputs/trazas` real.
- **Casos externos:** `docs/CASOS_EXTERNOS.md` (mensaje para pedirlos, reglas y flujo), `eval/nuevo_caso.py` (crea el JSON validado) y hojas de etiquetado en blanco para Gustavo y Jesús. Para los casos que redactó el equipo, los etiquetadores son quienes **no** vieron lo esperado; Carlos concilia.
- **Uso de IA:** los borradores de los 40 casos, de los 20 documentos del corpus y del código de `eval/` y del validador se redactaron con ayuda de un asistente de IA y los revisó el equipo; se declara en el README y en el PDF final.
- La evaluación tiene `--sin-cache` y `--sin-respaldo`: la caché del cliente no guarda la latencia y el respaldo mezcla modelos. La tabla avisa y no califica la latencia si hubo llamadas de caché.
