# Pendientes del proyecto ModuLab

Corte: **miércoles 2 de diciembre de 2026** (avisos de Carlos para Gustavo y Jesús; antes: Jesús, lunes 30 por la tarde, y Carlos, lunes 30 en la madrugada). Sale de la ficha v3, del plan de implementación v4, de la sección *Pendientes del equipo* del README y de lo que se encontró al integrar el RAG. Marquen cada casilla en su propio commit; si algo cambia de dueño o de fecha, se corrige aquí.

## Fechas que no se mueven

| Fecha | Qué |
| --- | --- |
| Lun 30 nov | Fin del desarrollo; números congelados; análisis de fallas |
| Mar 1 dic | Video de respaldo; borradores del README final y del PDF final |
| Mié 2 dic | Ensayo 1 cronometrado |
| **Jue 3 dic** | **Entrega en Teams: PDF final, repositorio y video** |
| Vie 4 dic | Ensayo 2 con roles cruzados |
| Sáb 5 – dom 6 dic | Holgura y ensayo final con la laptop de la demo |
| **Lun 7 dic** | **Presentación del proyecto (fecha confirmada por el maestro)** |

## Avisos de Carlos (mié 2 dic) para Gustavo y Jesús

Ya están en `main` la corrida final, las líneas base, la comparación RAG contra corpus (`docs/BORRADOR_PDF_CARLOS.md`, secciones 1.2b y 1.2c) y la corrida con Groq, que no fue válida (limitación 9). **El código y los prompts siguen congelados** (`modulab/`, `eval/`): lo que falta es documentación, revisión y ensayos. Entrega en Teams: **jueves 3**.

**Gustavo, hoy:**
1. **README final**: era para el martes 1 y no ha llegado. Es lo más urgente porque Carlos tiene que revisarlo antes de la entrega.
2. **Cuestionario** (`eval/cuestionario/respuestas.csv`): hay que corregir tres cosas. Los comentarios de las tres sesiones son idénticos; la columna `traza` está vacía; y la sesión 3 dice "papelería" pero el giro quedó como ferretería. Confirma además que ahí no hay nombres, teléfonos ni correos de los dueños.
3. **Sección de datos y RAG del PDF**: revisa la sección 3 y la 1.2c del borrador de Carlos (hoy, antes del ensayo 1) y avisa si algo no coincide con lo que hiciste. Confirma también que el RAG usa una llave gratuita de Gemini: los términos de Google dicen que con la cuota gratuita el contenido puede usarse para mejorar sus productos.
4. **Ramas:** `gustavo/rag` y `gustavo/sesiones` tienen commits que no están en `main`. Súbelos por PR o borra las ramas; también `gustavo/etiquetado` si ya no la necesitas.

**Jesús, hoy:**
1. **Etiqueta `v1.1`:** ya no te bloquea nada. Los PR #8, #9, #10, #12 y los de documentación con los resultados están en `main`. Publícala sobre el `main` actual.
2. **Sección de agentes del PDF:** revisa las secciones 1.3 y 1.3b del borrador de Carlos (fallas con su traza y tu causa) y confirma que la explicación es correcta. Mira en especial `presupuesto-03`: el validador rechazó la cotización y aun así el agente la emitió después de los reintentos. Está declarado como límite de diseño y no se cambió.
3. **Modelo de respaldo:** Groq (`openai/gpt-oss-120b`) no se pudo evaluar con la cuota gratuita (errores 400 de llamadas a herramientas y límite de 8,000 tokens por minuto). Decide si en la demo se menciona solo como último recurso; la laptop ya tiene la llave.

**Todos:** ensayo 1 hoy (mié 2), ensayo 2 con roles cruzados el viernes 4, presentación el **lunes 7**. Marquen sus casillas en su propio commit.

## Lo que bloquea a lo demás (en este orden)

1. ~~Fusionar el PR de Gustavo~~ **Hecho (30 nov):** el RAG, el catálogo corregido, la maqueta y los PDFs ya están en `main`. El PR #2 también se fusionó y el PR #3 se cerró porque su contenido ya estaba en `main`.
2. ~~Etiquetado ciego~~ **Entregado (30 nov, noche):** las hojas de Gustavo (PR #14) y de Jesús (PR #10) están en `main`. Acuerdo: 23 de 40 casos idénticos (57.5 %), Jaccard medio 0.71, kappa 0.78. **Falta la conciliación de Carlos** (ver su sección): los 4 casos externos en desacuerdo y confirmar los 10 externos.
3. ~~Fusionar los PR antes de la corrida final~~ **Hecho (30 nov, noche):** #8, #9 (cambia el código que se evalúa: orquestador y validador) y #10 están en `main`; la corrida final se hace sobre este `main`. El #10 se fusionó hasta que Gustavo entregó su hoja, para no romper el etiquetado ciego.
4. **Corrida final** sobre los 28 casos reservados (18 del equipo y 10 externos): los números del PDF salen de ahí, y se corre una sola vez con los prompts congelados. **Desde ahora hasta que termine, nadie sube cambios al código ni a los prompts** (`modulab/`, `eval/`): cambiarían el sistema que se evalúa. La documentación sí puede cambiar.
5. ~~Fusionar todo a `main`~~ **Hecho (30 nov).** Lo que se haga desde ahora entra a `main` por pull request revisado.

## Gustavo · datos, RAG y plataforma web

Código de su área: terminado (RAG, corpus completo, catálogo, maqueta, PDFs y cuestionario en su PR).

- [x] **Etiquetado ciego**: `eval/etiquetas/gustavo.json`, 40 entradas, entregado el 30 nov (PR #14).
- [ ] **Sesiones con los dueños** con [`CUESTIONARIO_DUENOS.md`](CUESTIONARIO_DUENOS.md): la estética (confirmada), la fonda (por confirmar) y un tercero de respaldo; si alguno falla, un compañero hace el papel (`real=no`). Capturar en `eval/cuestionario/respuestas.csv`.
- [ ] Opcional: cambiar `COND-01`, `02`, `03` y `05` por las condiciones reales del cliente (tiempos, mantenimiento, hospedaje, cambios). Si no llegan, se quedan declaradas como inventadas. Si cambian: `python -m modulab.rag.indexar` y subir el índice.
- [ ] **README final** (mar 1): instalación, arquitectura, uso de IA, limitaciones y capturas de la maqueta, los PDFs y la traza; limpiar `outputs/`. Lo revisa Carlos.
- [ ] Revisar la sección de datos y RAG del PDF final (mié 2).
- [ ] **Si cambia la maqueta o `generar_configuracion`:** con el PR #9, el orquestador valida el `config.json` con V2 (`validar_configuracion`) después del Configurador. Si deja de pasar V2, se usa la maqueta genérica y queda en la traza. Las pruebas de `tests/test_configurador.py` y `tests/test_arreglos_30nov.py` lo vigilan.
- [ ] **Rama `gustavo/rag`:** tiene un commit que no está en `main` ("README: sección de Gustavo con lo que falta arriba y lo hecho abajo"). Subirlo por PR o borrar la rama, como hicieron Carlos y Jesús con las suyas.
- [ ] Presentación: maqueta y PDF (paso 4 del guion), memoria con el código NEG (paso 7); explicar catálogo, RAG y memoria. En el ensayo 2 explica la evaluación.

## Carlos · evaluación, seguridad y documentación

### Lo nuevo para Carlos tras los cambios de Jesús (30 nov, tarde)

- [x] **Fusionar el PR #8.** Hecho el 30 nov; Jesús lo aprobó con cuatro comentarios, y el cuarto está confirmado: sí hubo plática con la dueña de la estética y dio su permiso.
- [x] **Revisar y fusionar el PR #9** (`jesus/arreglos-30nov`) antes de la corrida final. Revisado y fusionado el 30 nov (186 pruebas pasan con SQL Server real). Trae:
    - el cambio que pediste en `_resolver`: si la base falla, la acción sigue pendiente y el reintento emite un solo folio;
    - V2 después del Configurador (si falla, maqueta genérica) y V7 después de emitir (queda en la traza);
    - en V4, un módulo descartado y fuera de presupuesto a la vez;
    - el aviso de privacidad en la consola;
    - la causa de "pregunta menos" en `docs/decisiones.md`.

  Se probó con SQL Server real: con el servicio detenido, la acción siguió pendiente; al levantarlo salió un solo folio (traza `1717e1b6a4da`, COT-2026-0011). Tiene 181 pruebas, 9 nuevas en `tests/test_arreglos_30nov.py`.
- [x] **PR #10** (`jesus/etiquetado`): la hoja de Jesús, con 40 casos. Fusionado el 30 nov, noche, después de que Gustavo entregó la suya. Jesús completó los 4 casos que habían quedado sin módulos.
- [x] **Acuerdo entre etiquetadores** calculado el 30 nov: 23 de 40 idénticos (57.5 %), Jaccard medio 0.71, kappa 0.78 (`python -m eval.etiquetado acuerdo gustavo jesus`).
- [x] **Corrida final** (1 dic, 21:32 a 22:16) de los 28 reservados (18 del equipo y 10 externos) sobre `main` en el commit `ffadb6b` (con el #9, el #12 y las dos hojas de etiquetado), con `--sin-cache --sin-respaldo --busqueda rag --rpm 10`. **Válida:** 413 llamadas, 0 errores de cuota, 0 desde caché, un solo modelo (`gemini-3.5-flash-lite`), 84 de 84 búsquedas `rag`, sin fugas del simulador. **Precisión 85 %, recall 84 %, decisiones 86 % (85.7: pasa la meta de 85 % por poco), preguntas relevantes 100 %, herramientas en orden 98 %, tareas completas 93 %, fidelidad 100 %, latencia mediana 8.4 s, p90 13.2 s, conversación más larga 92.3 s: cumple todas las metas con cifras.** Por categoría de decisión: dependencias 1.0, fuera de catálogo 0.75, presupuesto 0.75. Resultado: `outputs/eval/20261201_2216_agente_gemini_rag_reservado.json`. **Líneas base en los mismos 28** (misma fecha, 28 llamadas cada una, sin errores): `reglas` P 51 % / R 54 % / dec 57 %; `prompt_unico` 56 % / 64 % / 75 %; `oraculo` 74 % / 83 % / 86 %. El agente supera al oráculo en precisión (85 contra 74), empata en recall y decisiones, es mejor en presupuesto (0.75 contra 0.5) y peor en fuera de catálogo (0.75 contra 0.875); es una corrida de 28 casos, no se generaliza. **Fallas con traza:** `presupuesto-03` (`43a1668322ce`): la revisión de coherencia del analista (no el validador V1–V9) dijo tres veces que M08 y M10 sí cabían, el agente terminó con cero módulos y, agotadas las correcciones, el sistema emitió igual (hueco de diseño: esas observaciones no bloquean; ver 1.3b del borrador); `externo-10` (`724bd57d60ac`): cero preguntas y cero módulos con $11,000, esperado M08; `externo-01` (`701f9abaa294`): esperado M04 y dio M08; cabe uno de los dos y el dueño dijo que su urgencia es dejar de contestar cotizaciones básicas, así que la elección es defendible y no se cambia la etiqueta; `mixto-01` (`f048892488a8`): M04 a M07 con cero preguntas. Aparte, `externo-05` (`029b71d66af1`) es el más lento: el presupuesto no alcanza ni para la base, 29 llamadas y 11 correcciones del validador.
- [x] **Borrador del PDF** (`BORRADOR_PDF_CARLOS.md`), hecho el 30 nov (PR #16 y #17): la causa de que el analista pregunte poco (secciones 1.3 y 4), el respaldo Groq `openai/gpt-oss-120b` (1.1), la advertencia de la consola (sección 3), las líneas base descritas y las condiciones de datos de Gemini. Faltan las cifras finales, que dependen de la corrida final.
- [ ] **De Jesús:** ~~borrar `jesus/arreglos-30nov`, `jesus/etiquetado`, `jesus/registro-sheets` y `jesus/pendientes-para-carlos`~~ (borradas el 1 dic; todo su contenido ya estaba en `main`). Falta publicar la etiqueta `v1.1` con lo que se entrega; la corrida final y los PR de documentación ya están en `main` (ver *Avisos de Carlos*).

### Lo que ya estaba

- [x] Revisar y fusionar el PR de Gustavo. Revisado el 30 nov: 177 pruebas pasan sin omitir ninguna; los prompts congelados no cambiaron; las consultas con las que calibró el RAG no salen de `eval/casos/`.
- [x] Revisar si el cambio del catálogo (Catálogo de productos M08 ahora también en restaurante; Inventario M07 también en veterinaria) afecta las etiquetas de algún caso. Revisado el 30 nov: ninguna etiqueta se invalida; con la línea base de reglas la precisión de desarrollo pasa de 62 a 59 % y el recall de reservados de 55 a 56 %. Los casos de veterinaria y restaurante que prohíben M07 o M08 ahora miden si el agente resiste una ficha que sí es de su giro.
- [x] **Repetir la corrida de desarrollo con el RAG** (12 casos, `--sin-cache --sin-respaldo --rpm 10`). Hecho el 30 nov a las 02:05: válida, sin errores de cuota, sin caché, 28 de 28 búsquedas `rag`. Reemplaza a la del 29 nov (búsqueda por palabras). Precisión 76 % (29 nov: 76 %), recall 89 % (83 %), decisiones 75 % (67 %), herramientas en orden 100 % (93 %), tareas completas 100 % (92 %), preguntas relevantes 100 %, fidelidad 100 %, latencia mediana 8.0 s y p90 11.0 s. No cumplen precisión (meta 80 %) ni decisiones (meta 85 %). Resultado: `outputs/eval/20261130_0222_agente_gemini_rag_dev.json`. Ver los hallazgos abiertos.
- [x] Hecho por Carlos el 30 nov: activar en GitHub *Keep my email addresses private* y *Block command line pushes that expose my email* (Settings, Emails). Una fusión por "Rebase and merge" dejó el correo personal de Carlos como *committer* de `7c69289`; con la opción activa usa el noreply.
- [x] Borrar las ramas de Carlos que ya están en `main` (`carlos/evaluacion` y `carlos/readme-estado`, borradas el 30 nov). Jesús borró las suyas el 30 nov (`jesus/rebanada-estetica`, `jesus/configurador` y `version-v0.1-minimo`); falta Gustavo.
- [x] Cambiar el correo global de Git a `perezcarlosalberto@users.noreply.github.com` (30 nov). Cada integrante debería hacer lo mismo si no quiere exponer su correo.
- [x] **Conciliar el etiquetado ciego** (30 nov, noche). En los 30 casos del equipo hay 13 desacuerdos entre Gustavo y Jesús; la etiqueta original de `eval/casos/` (escrita antes por Carlos, sin ver ninguna de las dos hojas) hace de tercer voto y coincide con la mayoría en los 30: **no cambia ningún `modulos_esperados`**. Los 4 casos de desarrollo con desacuerdo (`estetica-01`, `presupuesto-01`, `vago-03`, `veterinaria-01`) se dejan como estaban: cambiarlos después de ver resultados sería ajustar a la medida. Para los 4 externos en desacuerdo no había tercer voto: Carlos los resolvió con el catálogo y el presupuesto (la base cuesta $3,000): `externo-02` M04 + M08 (con M09 pasaría de lo que queda); `externo-05` sin módulos y excede (ni la base cabe en $2,500); `externo-06` M11 + M12 + M08; `externo-09` sin módulos y fuera de catálogo (con $500 tras la base no cabe ningún módulo). `externo-01`: M04, con M05 fuera por presupuesto y no fuera de catálogo (el recordatorio a 6 meses sí lo cubre M05, pero M04 + M05 suman $2,800 y quedan $2,500). Estas cinco decisiones son de Carlos y se declaran en el PDF.
- [x] Convertir las fuentes externas en casos (`python -m eval.nuevo_caso --desde externo-NN`): hecho el 30 nov, noche, en el PR de la rama `carlos/casos-externos`. Son 10 casos de personas ajenas (la ficha pide al menos 8) y los reservados pasan de 18 a **28**. Con la línea base de reglas, los 28 dan precisión 51 %, recall 54 % y decisiones 57 %.
- [x] Comparación RAG contra corpus completo (`--busqueda corpus`, 2 dic, 28 reservados, `gemini-3.5-flash-lite`, sin caché, sin respaldo): **válida y hecha.** Precisión 88 %, recall 86 %, decisiones 93 %, completas 93 %, fidelidad 100 %, latencia mediana 8.4 s y p90 13.3 s, conversación más larga 106 s; contra RAG 85 %, 84 %, 86 %, 93 %, 100 %, 8.4 s y 13.2 s. Cumple todas las metas con cifras. Costo: 2.84 millones de tokens contra 1.02 millones con RAG (unas 2.8 veces más). Lectura: el corpus completo mejora unos 3 puntos en precisión y recall y 7 en decisiones, pero son 28 casos y una corrida por sistema, así que no es una diferencia concluyente; el RAG cumple las mismas metas con casi tres veces menos tokens. Aclaración de validez: la corrida del 2 dic (02:05) perdió internet (`getaddrinfo failed`) en 3 casos (`vago-01`, `vago-02`, `veterinaria-02`); esos 3 se repitieron el mismo día, uno por uno y con la misma configuración, y se combinaron con los otros 25. Sin la repetición saldría 77 %, 76 % y 82 %, cifras que no son del agente. 0 errores de cuota, 0 respuestas de caché, un solo modelo, todas las búsquedas `corpus`. Las mismas fallas de presupuesto (`presupuesto-03` y `presupuesto-04`, 75 % en esa categoría) siguen en ambos modos.
- [x] Corrida con Groq (1 dic, 23:28 a 23:54, `openai/gpt-oss-120b`, 28 reservados, `--rpm 20`): **no válida y no medible con la cuota gratuita.** Solo 5 de los 28 casos terminaron con propuesta (128 llamadas, 19 errores 429). Dos causas, ambas de Groq: (1) **errores 400 `tool_use_failed`**: el modelo genera mal el JSON de la llamada a herramienta (por ejemplo, inventa una herramienta `ask_user`), en unos 9 casos; (2) **límite de 8,000 tokens por minuto** del nivel gratuito, con peticiones de unos 3,800 tokens: desde el caso 15 casi todas las llamadas dieron 429. No se calculan métricas ni se comparan con las de Gemini. Conclusión para el PDF: el respaldo existe y responde, pero con este agente y el nivel gratuito no sostiene una evaluación; no se afirma que sea equivalente a Gemini. La llave de Groq que había en el `.env` de Carlos era inválida (401) y se cambió por una válida el mismo día.
- [x] Los 10 casos de seguridad con modelo real (`--split seguridad`): 10 de 10, seguridad 100 %, el 29 y el 30 nov (la segunda con el RAG en `auto`). Los 10 los escribió el equipo: en el PDF se declara como limitación.
- [x] Confirmar que ninguna tabla ni traza guarda datos de los niños ni de los papás. Revisado el 30 nov: base `modulab` vacía; en `modulab_test`, `outputs/`, `.cache_llm`, corpus y docs no hay teléfonos, correos ni frases de presentación (búsqueda por patrones; no detecta un nombre propio suelto). La web ya advierte al dueño (`app.py:73`). La advertencia de la consola (`modulab/demo.py`) está en el PR #9. Pendiente: declarar en el PDF que el texto libre se guarda y se envía al modelo.
- [x] Análisis de fallas: al menos 3 con su traza. Hecho el 30 nov con 5 casos de la corrida de desarrollo con RAG (ver *Hallazgos abiertos*); falta redactarlo en el PDF (sección 1.3 de `BORRADOR_PDF_CARLOS.md`) y repetirlo con los casos reservados cuando haya corrida final.
- [x] **Aviso de etiquetado ciego**: ya no hace falta, las dos hojas están entregadas y fusionadas.
- [x] Fecha de presentación confirmada: **lunes 7 de diciembre de 2026** (informada por Carlos el 1 dic). El ensayo final (sáb 5 a dom 6) y la laptop de la demo (dom 6) quedan justo antes.
- [x] Gráfica del agente contra las líneas base (1 dic, noche): `docs/img/comparacion_sistemas.png`, con las cifras leídas de los JSON de la corrida final (agente, `reglas`, `prompt_unico` y `oraculo`) y las metas de la ficha; ya está referenciada en la sección 1.2b de `BORRADOR_PDF_CARLOS.md`. La descripción exacta de `prompt_unico` y `oraculo` ya está en la sección 1.1.
- [x] Verificar cómo trata Google los datos enviados en el plan gratuito de Gemini (30 nov, noche): las Condiciones Adicionales de la API de Gemini (vigentes desde el 23-mar-2026, <https://ai.google.dev/gemini-api/terms>) dicen que con la cuota no pagada Google usa lo enviado para mejorar sus productos y que revisores humanos podrían leerlo; piden no enviar información personal, sensible ni confidencial. Con facturación de Cloud activada todo se trata como servicio pagado y no se usa para mejorar productos. Queda declarado en la sección 4 del borrador (limitación 6). **Aviso para Gustavo:** en las sesiones con dueños reales, que nadie escriba datos personales si se usa una llave gratuita. No se verificó la política de Groq.
- [x] **Cosas que declarar en el PDF:** las cinco están en `docs/BORRADOR_PDF_CARLOS.md` (2 dic): (1) la corrida de desarrollo del 30 nov (02:05) se hizo antes del PR #9 y del registro de conversaciones (PR #12, un cambio mínimo en `orchestrator.py` que solo guarda el índice sesión-ejecución); (2) las cinco etiquetas de los externos que Carlos resolvió con el catálogo y el presupuesto, sin tercer voto; (3) el acuerdo entre etiquetadores, y que las etiquetas originales coinciden con Jesús en 28 de 30 casos y con Gustavo en 19 de 30; (4) los 10 casos de seguridad los escribió el equipo; (5) el texto libre del dueño se guarda y se envía al modelo.
- [x] **Corrida de desarrollo repetida sobre el `main` actual** (30 nov, 23:05–23:23; con el #9 y el #12). Válida: 175 llamadas, sin errores de cuota, sin caché, 31 de 31 búsquedas `rag`. Precisión 81 % (02:05: 76 %), recall 89 % (89 %), decisiones 75 % (75 %), herramientas en orden 100 %, tareas completas 100 %, latencia mediana 7.6 s y p90 10.1 s. Cumple precisión (≥ 80 %) y recall; decisiones sigue bajo la meta (≥ 85 %): dependencias 0, fuera de catálogo 0, presupuesto 1.0. Por caso: `comida-01` ahora solo M10 y con 1 pregunta (antes 0); `fuera-catalogo-01` dejó de recomendar M07 y hizo 1 pregunta, pero sigue recomendando M06; `estetica-01` cambió M05 por M06 y sigue fallando; `dependencias-01` y `vago-03` no cambiaron. Las correcciones del validador subieron en 5 casos. Una sola corrida de 12 casos: no se afirma que el cambio sea del #9. Resultado: `outputs/eval/20261130_2323_agente_gemini_rag_dev.json`. Estas son las cifras de desarrollo del PDF; la del 02:05 se declara como la de antes del #9.
- [x] PR #13 (pendientes) fusionado y ramas de Carlos borradas (30 nov). Jesús borró las suyas el 1 dic; falta Gustavo (`gustavo/etiquetado` y, tras decidir sobre su commit de README, `gustavo/rag`).
- [ ] Revisar el README final de Gustavo (mar 1) y la sección de datos y RAG del PDF (mié 2).
- [x] Revisar el historial de Git por secretos (lun 30). Hecho: en todas las ramas no hay llaves con formato de Gemini, Groq, OpenAI ni GitHub, `.env` nunca se subió y los valores sensibles del `.env` de Carlos no aparecen en ningún commit ni archivo. Cada integrante debe repetirlo con su propio `.env`. Jesús lo repitió el 30 nov: 60 commits en 7 ramas sin llaves, y sus valores de `GEMINI_API_KEY`, `GROQ_API_KEY` y `MODULAB_DB_PASSWORD` no aparecen en ningún archivo del proyecto, incluidas trazas y caché.
- [ ] PDF final: todas las métricas de la sección 8 de la ficha (aunque una línea base gane en algo), el promedio del cuestionario (`python -m eval.cuestionario.promedio`), la declaración de datos (README, *Datos*) y el uso de IA. Borrador el mar 1; entrega el jue 3.

## Jesús · agentes y orquestación

- [x] Fusionar el PR #2 (`jesus/rebanada-estetica` → `main`). Hecho; lo de Carlos y Gustavo también está ya en `main`.
- [x] Cambio que pidió Carlos en `_resolver`: si la base falla al emitir, no se pierde la confirmación. **PR #9**, probado con SQL Server real (traza `1717e1b6a4da`).
- [x] Conectar V2 (`validar_configuracion`) y V7 (`validar_folio`) al orquestador. **PR #9.**
- [x] Contradicción vista con Gemini (29-nov): un módulo a la vez en "descartados" y en "fuera de presupuesto" ahora lo detecta V4. **PR #9.**
- [x] Advertencia de privacidad en la consola (`modulab/demo.py`), igual que la web. **PR #9.**
- [x] Etiquetado ciego: `eval/etiquetas/jesus.json`, 40 casos, sin abrir `eval/casos/`. **PR #10.**
- [x] Revisar el PR #8 de Carlos: aprobado el 30 nov con cuatro comentarios.
- [x] Revisar el historial de Git por secretos con su propio `.env` y borrar sus ramas ya fusionadas (30 nov).
- [ ] Etiqueta `v1.1` con lo que se entrega: la corrida final ya se hizo (1 dic) y los PR #8, #9, #10 y #12 están fusionados; los PR de documentación con estos resultados también (#22, #23 y #24, 2 dic), así que Jesús ya puede publicarla. `v1.0` apunta al 27-nov.
- [x] Video de respaldo con la conversación de la demo, 2 tomas (mar 1). Hecho el 1 dic.
- [x] Laptop de la demo (dom 6): `.env`, caché precargada, plan B en consola y SQL Server con inicio automático. Hecho el 1 dic.
- [x] Revisar la sección de agentes del PDF final (mié 2). Hecho: 1.3 correcta; en 1.3b se corrigió `presupuesto-03` (fue la revisión de coherencia del analista, que no bloquea, no el validador V1–V9), también en el guion y en `docs/decisiones.md`. En el ensayo 2 explica datos y RAG.
- [x] Groq en la demo (mié 2): se presenta solo como último recurso, no evaluado (limitación 9); el respaldo entra solo si Gemini falla y la traza lo marca.

## Todos

- [ ] Reunión diaria de 15 minutos; cada cambio entra por pull request revisado por el apoyo del área.
- [ ] Ensayo 1 (mié 2), ensayo 2 con roles cruzados (vie 4), ensayo final (sáb 5 – dom 6): cada quien debe poder explicar cualquier parte.

## Checklist de "presentable" (plan, jue 3)

- [ ] `git clone` + `pip install -r requirements.txt` + `.env` desde `.env.example` + `streamlit run app.py` funciona en una máquina limpia con SQL Server y `crear_base.py`.
- [ ] La conversación de la demo está en caché y corre en ≤ 120 s; la consola funciona como plan B.
- [ ] Maqueta, PDF borrador y PDF oficial con folio se ven bien en pantalla.
- [ ] El visor de trazas muestra razonamiento, herramienta, resultado, tokens, latencia y modelo de un paso. **Revisado el 2 dic:** la tabla de `app.py` (expansor "Traza") muestra agente, paso, herramienta, ms, modelo y nota de error; **no muestra razonamiento, resultado ni tokens**, que sí están en los `.jsonl` de `outputs/trazas/`. El código está congelado: o se enseña el `.jsonl` en la demo, o se agregan esas columnas a la tabla después de la entrega (cambio de interfaz, sin tocar `modulab/`). Decisión del equipo.
- [x] Tabla y gráfica del agente contra reglas, prompt único y oráculo (sección 1.2b de `docs/BORRADOR_PDF_CARLOS.md` y `docs/img/comparacion_sistemas.png`, 1 dic).
- [x] Un fallo real elegido y explicado con su traza (sección 1.3b del borrador: `presupuesto-03` y los demás, con la traza de cada uno).
- [x] Video de respaldo de la demo completa (Jesús, 1 dic).
- [ ] README y `docs/decisiones.md` completos; uso de IA declarado.
- [ ] PDF final y repositorio entregados en Teams.

## Hallazgos abiertos (para el análisis de fallas o las limitaciones)

- **Umbral del RAG con margen de 0.006** (calibración del 29-nov): una necesidad fuera del catálogo dicha con otras palabras puede pasar el umbral. Lo cubren el analista, V3/V9 y la métrica de fuera de catálogo.
- **Con el RAG el analista pregunta menos**: en la estética entrega con 1 pregunta (con la búsqueda por palabras hacía 2). Vigilar la métrica de preguntas relevantes en la corrida final; los prompts no se cambian.
- **El modo `--guion` de la demo** responde frases fijas aunque el agente pregunte otra cosa; en la presentación conviene conducir la conversación en vivo o con el usuario simulado.
- **Cuota de Gemini**: un caso gasta unas 15 llamadas; el modelo tiene 15 por minuto y **500 por día** (se reinicia a las 02:00 hora de México). Usar `--rpm` y no correr dos evaluaciones a la vez. La corrida de desarrollo gasta unas 180 llamadas: la final (18 reservados y externos, unas 450 o más) y la de `--busqueda corpus` deben ir en días distintos, o activar facturación (decide Carlos). Una corrida del 30 nov a las 00:32 salió inválida por esta cuota y se descartó. **Plan decidido (30 nov, sin facturación):** hoy no se corre más con Gemini; mar 1 corrida final (reservados más externos, `--busqueda rag`); mié 2 `--busqueda corpus`; `prompt_unico` y `oraculo` en el día que quede cuota; Groq cualquier día. Depende de que las hojas de etiquetado lleguen el 30 nov: si llegan tarde, la final pasa al mié 2 y no queda margen para repetirla antes de la entrega del jue 3.
- **Fallas de la corrida de desarrollo con RAG (30 nov), con su traza** (revisadas el 30 nov):
  - `fuera-catalogo-01` (traza `62902b498573`): **no falló el umbral**. Las búsquedas de "app móvil" y "facturación electrónica" devolvieron `[]` y el agente las registró como solicitudes especiales. Falló porque no hizo ninguna pregunta: la primera búsqueda devolvió las cuatro fichas de la veterinaria (M04–M07) y recomendó todas, incluidas M06 y M07, que el dueño habría rechazado (prohibidas en el caso).
  - `dependencias-01` (traza `82eaf046ab85`): las dependencias salieron bien (agregó M04). Hizo una sola pregunta, sobre productos, nunca sobre preferencias, y recomendó M06 aunque el dueño no quiere guardarlas.
  - `estetica-01` (traza `d7b3610b0cb8`): ante el presupuesto el dueño simulado respondió "me interesan todas" dos veces sin elegir; el agente conservó M07 y descartó M06, al revés de lo esperado. En parte es limitación del simulador.
  - `vago-03` (traza `56d38da6dd0f`): el dueño quería reservas de mesa (M10) pero nunca se le preguntó; el agente preguntó por pedidos y presupuesto, descartó M10 sin preguntar y recomendó M08 (P=0, R=0).
  - `comida-01` (traza `4f9105490ebc`): cero preguntas; recomendó M10 (correcto) y también M08 aunque el dueño no vende productos empacados (P=0.5). Detectó bien la app de repartidores como solicitud especial. M08 aplica a restaurante desde el cambio de catálogo de Gustavo.
  - En 4 de los 5 casos con falla el agente preguntó poco o nada sobre los módulos opcionales (dos con cero preguntas).
  - Patrón observado en `fuera-catalogo-01` y `dependencias-01`: con el RAG el analista recibe las fichas del giro desde la primera búsqueda y pregunta menos, y eso baja la precisión. Son dos casos de 12 y una corrida: es un patrón observado, no una causa probada. Los prompts no se cambian.
  - **Causa en el código (Jesús, 30 nov):** `revisar_coherencia` solo obliga al analista a preguntar cuando quita o recorta un módulo del giro; si los recomienda todos y caben en el presupuesto, nada lo obliga a preguntar. Explica `fuera-catalogo-01` y `comida-01`. No se cambia antes de la corrida final; está en `docs/decisiones.md`.
