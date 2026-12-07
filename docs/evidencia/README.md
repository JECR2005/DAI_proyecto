# Evidencia de la evaluación

Copia de los resultados y las trazas que sustentan las cifras del PDF. En el flujo normal, `outputs/` no se sube a GitHub (está en `.gitignore`); estos archivos se copiaron a mano para que quien revise pueda verlos sin volver a correr nada.

Revisados antes de subirlos: sin llaves de API, sin correos y sin teléfonos. Los casos son sintéticos o redactados por personas ajenas sin datos personales. Las trazas conservan las rutas de salida de la computadora donde corrió el equipo (por ejemplo `D:\DAI_proyecto\outputs\...`), que no son datos personales.

## `resultados/` (salida de `python -m eval.run_eval`)

| Archivo | Qué es |
| --- | --- |
| `20261201_2216_agente_gemini_rag_reservado.json` | **Corrida final del agente**: 28 casos reservados, Gemini, RAG, sin caché y sin respaldo (1 dic, commit `ffadb6b`). Precisión 85 %, recall 84 %, decisiones 86 %. |
| `20261130_2250_reglas_sin_modelo_auto_reservado.json` | Línea base `reglas` (sin modelo), mismos 28 casos. |
| `20261201_2220_prompt_unico_gemini_auto_reservado.json` | Línea base `prompt_unico`, mismos 28 casos. |
| `20261201_2223_oraculo_gemini_auto_reservado.json` | Línea base `oraculo` (recibe el perfil completo sin preguntar), mismos 28 casos. |
| `20261130_0001_agente_gemini_auto_seguridad.json` | **Seguridad**: 10 de 10 casos (con RAG). Incluye los tipos de respuesta de cada caso y las verificaciones. |
| `20261202_0541_…corpus_reservado.json` y `20261202_0748/0750/0751_…` | Comparación RAG contra corpus completo. Los tres archivos cortos son la repetición de 3 casos que se perdieron por un corte de internet; las cifras del PDF combinan la corrida larga con esas repeticiones. |

No se incluyen las corridas de desarrollo ni las de Groq (inválidas: 5 de 28 casos terminaron; ver `docs/decisiones.md`).

## `trazas/` (una por línea, formato `.jsonl`)

Campos: `ejecucion_id`, `agente`, `paso`, `razonamiento`, `herramienta`, `args`, `resultado`, `tokens_entrada`, `tokens_salida`, `latencia_ms`, `modelo`, `error`, `momento`.

| Traza | Caso | Resultado |
| --- | --- | --- |
| `144e96ba939e.jsonl` | `dependencias-02` | **Exitosa**: precisión 1.0, recall 1.0, decisión correcta (M11 y M12). |
| `43a1668322ce.jsonl` | `presupuesto-03` | **Fallida**: esperado M10; el agente terminó con cero módulos aunque M10 cabía. Análisis en el PDF. |

Para reproducir las cifras desde cero: `python -m eval.run_eval --split reservado --sin-cache --sin-respaldo --busqueda rag` (consume cuota de Gemini; ver el README principal).
