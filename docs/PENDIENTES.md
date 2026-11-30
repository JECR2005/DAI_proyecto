# Pendientes del proyecto ModuLab

Corte: **domingo 29 de noviembre de 2026, noche**. Sale de la ficha v3, del plan de implementación v4, de la sección *Pendientes del equipo* del README y de lo que se encontró al integrar el RAG. Marquen cada casilla en su propio commit; si algo cambia de dueño o de fecha, se corrige aquí.

## Fechas que no se mueven

| Fecha | Qué |
| --- | --- |
| Lun 30 nov | Fin del desarrollo; números congelados; análisis de fallas |
| Mar 1 dic | Video de respaldo; borradores del README final y del PDF final |
| Mié 2 dic | Ensayo 1 cronometrado |
| **Jue 3 dic** | **Entrega en Teams: PDF final, repositorio y video** |
| Vie 4 dic | Ensayo 2 con roles cruzados |
| Sáb 5 – dom 6 dic | Holgura y ensayo final con la laptop de la demo |
| 1 – 11 dic | Presentaciones según el calendario de Teams |

## Lo que bloquea a lo demás (en este orden)

1. **Fusionar el PR de Gustavo** (`gustavo/rag` → `carlos/evaluacion`): sin él, la evaluación final mide la búsqueda por palabras y el catálogo viejo.
2. **Etiquetado ciego** de Gustavo y Jesús, y la conciliación de Carlos: sin él no se pueden convertir los casos externos ni reportar el acuerdo.
3. **Corrida final** sobre los 18 casos reservados: los números del PDF salen de ahí, y se corre una sola vez con los prompts congelados.
4. **Fusionar todo a `main`** (PR #2, PR #3 con lo de Gustavo) antes de la entrega del jueves.

## Gustavo · datos, RAG y plataforma web

Código de su área: terminado (RAG, corpus completo, catálogo, maqueta, PDFs y cuestionario en su PR).

- [ ] **Etiquetado ciego**: llenar `eval/etiquetas/gustavo.json` (40 entradas) sin abrir `eval/casos/` ni correr `contra-caso`. Lun 30.
- [ ] **Sesiones con los dueños** con [`CUESTIONARIO_DUENOS.md`](CUESTIONARIO_DUENOS.md): la estética (confirmada), la fonda (por confirmar) y un tercero de respaldo; si alguno falla, un compañero hace el papel (`real=no`). Capturar en `eval/cuestionario/respuestas.csv`.
- [ ] Opcional: cambiar `COND-01`, `02`, `03` y `05` por las condiciones reales del cliente (tiempos, mantenimiento, hospedaje, cambios). Si no llegan, se quedan declaradas como inventadas. Si cambian: `python -m modulab.rag.indexar` y subir el índice.
- [ ] **README final** (mar 1): instalación, arquitectura, uso de IA, limitaciones y capturas de la maqueta, los PDFs y la traza; limpiar `outputs/`. Lo revisa Carlos.
- [ ] Revisar la sección de datos y RAG del PDF final (mié 2).
- [ ] Presentación: maqueta y PDF (paso 4 del guion), memoria con el código NEG (paso 7); explicar catálogo, RAG y memoria. En el ensayo 2 explica la evaluación.

## Carlos · evaluación, seguridad y documentación

- [ ] Revisar y fusionar el PR de Gustavo hacia `carlos/evaluacion`.
- [ ] Revisar si el cambio del catálogo (Catálogo de productos M08 ahora también en restaurante; Inventario M07 también en veterinaria) afecta las etiquetas de algún caso.
- [ ] Conciliar el etiquetado ciego (`python -m eval.etiquetado acuerdo gustavo jesus`), corregir `modulos_esperados` donde se acuerde y reportar el acuerdo.
- [ ] Convertir las fuentes externas en casos (`python -m eval.nuevo_caso --desde externo-NN`); la ficha pide al menos 8 casos de personas ajenas.
- [ ] **Corrida final** de los 18 reservados con `--sin-cache --sin-respaldo --busqueda rag`; comprobar con `python -m modulab.rag.revisar_traza --todas` que todas las búsquedas digan `rag`.
- [ ] Comparación RAG contra corpus completo: la misma corrida con `--busqueda corpus`.
- [ ] Corrida con Groq; líneas base (`reglas`, `prompt_unico`) y oráculo.
- [ ] Los 10 casos de seguridad con modelo real (`--split seguridad`).
- [ ] Confirmar que ninguna tabla ni traza guarda datos de los niños ni de los papás.
- [ ] Análisis de fallas: al menos 3 con su traza (la lista está en el README, *Pendientes del equipo*).
- [ ] Revisar el historial de Git por secretos (lun 30).
- [ ] PDF final: todas las métricas de la sección 8 de la ficha (aunque una línea base gane en algo), el promedio del cuestionario (`python -m eval.cuestionario.promedio`), la declaración de datos (README, *Datos*) y el uso de IA. Borrador el mar 1; entrega el jue 3.

## Jesús · agentes y orquestación

- [ ] Fusionar el PR #2 (`jesus/rebanada-estetica` → `main`) y después el PR #3 con lo de Carlos y Gustavo.
- [ ] Cambio que pidió Carlos en `_resolver`: si la base falla al emitir, no se debe perder la confirmación.
- [ ] Conectar V2 (`validar_configuracion`) y V7 (`validar_folio`) al orquestador, con Carlos.
- [ ] Contradicción vista con Gemini (29-nov): Inventario salió a la vez en "descartados" y en "fuera por presupuesto", y el validador no lo detectó.
- [ ] Decidir la etiqueta final: `v1.0` apunta al 27-nov; después de fusionar hace falta una etiqueta nueva (por ejemplo, `v1.1`) para lo que se entrega.
- [ ] Video de respaldo con la conversación de la demo, 2 tomas (mar 1).
- [ ] Laptop de la demo (dom 6): `.env`, caché precargada, plan B en consola y SQL Server con inicio automático.
- [ ] Revisar la sección de agentes del PDF final (mié 2). En el ensayo 2 explica datos y RAG.

## Todos

- [ ] Reunión diaria de 15 minutos; cada cambio entra por pull request revisado por el apoyo del área.
- [ ] Ensayo 1 (mié 2), ensayo 2 con roles cruzados (vie 4), ensayo final (sáb 5 – dom 6): cada quien debe poder explicar cualquier parte.

## Checklist de "presentable" (plan, jue 3)

- [ ] `git clone` + `pip install -r requirements.txt` + `.env` desde `.env.example` + `streamlit run app.py` funciona en una máquina limpia con SQL Server y `crear_base.py`.
- [ ] La conversación de la demo está en caché y corre en ≤ 120 s; la consola funciona como plan B.
- [ ] Maqueta, PDF borrador y PDF oficial con folio se ven bien en pantalla.
- [ ] El visor de trazas muestra razonamiento, herramienta, resultado, tokens, latencia y modelo de un paso.
- [ ] Tabla y gráfica del agente contra reglas, prompt único y oráculo.
- [ ] Un fallo real elegido y explicado con su traza.
- [ ] Video de respaldo de la demo completa.
- [ ] README y `docs/decisiones.md` completos; uso de IA declarado.
- [ ] PDF final y repositorio entregados en Teams.

## Hallazgos abiertos (para el análisis de fallas o las limitaciones)

- **Umbral del RAG con margen de 0.006** (calibración del 29-nov): una necesidad fuera del catálogo dicha con otras palabras puede pasar el umbral. Lo cubren el analista, V3/V9 y la métrica de fuera de catálogo.
- **Con el RAG el analista pregunta menos**: en la estética entrega con 1 pregunta (con la búsqueda por palabras hacía 2). Vigilar la métrica de preguntas relevantes en la corrida final; los prompts no se cambian.
- **El modo `--guion` de la demo** responde frases fijas aunque el agente pregunte otra cosa; en la presentación conviene conducir la conversación en vivo o con el usuario simulado.
- **Cuota de Gemini**: un caso gasta unas 15 llamadas y la cuota es de 15 por minuto; usar `--rpm` en la evaluación y no correr dos evaluaciones a la vez.
