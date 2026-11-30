# Pendientes del proyecto ModuLab

Corte: **lunes 30 de noviembre de 2026** (actualizado por Carlos; antes: domingo 29, noche). Sale de la ficha v3, del plan de implementación v4, de la sección *Pendientes del equipo* del README y de lo que se encontró al integrar el RAG. Marquen cada casilla en su propio commit; si algo cambia de dueño o de fecha, se corrige aquí.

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

1. ~~Fusionar el PR de Gustavo~~ **Hecho (30 nov):** el RAG, el catálogo corregido, la maqueta y los PDFs ya están en `main`. El PR #2 también se fusionó y el PR #3 se cerró porque su contenido ya estaba en `main`.
2. **Etiquetado ciego** de Gustavo y Jesús, y la conciliación de Carlos: sin él no se pueden convertir los casos externos ni reportar el acuerdo.
3. **Corrida final** sobre los 18 casos reservados: los números del PDF salen de ahí, y se corre una sola vez con los prompts congelados.
4. ~~Fusionar todo a `main`~~ **Hecho (30 nov).** Lo que se haga desde ahora entra a `main` por pull request revisado.

## Gustavo · datos, RAG y plataforma web

Código de su área: terminado (RAG, corpus completo, catálogo, maqueta, PDFs y cuestionario en su PR).

- [ ] **Etiquetado ciego**: llenar `eval/etiquetas/gustavo.json` (40 entradas) sin abrir `eval/casos/` ni correr `contra-caso`. Lun 30.
- [ ] **Sesiones con los dueños** con [`CUESTIONARIO_DUENOS.md`](CUESTIONARIO_DUENOS.md): la estética (confirmada), la fonda (por confirmar) y un tercero de respaldo; si alguno falla, un compañero hace el papel (`real=no`). Capturar en `eval/cuestionario/respuestas.csv`.
- [ ] Opcional: cambiar `COND-01`, `02`, `03` y `05` por las condiciones reales del cliente (tiempos, mantenimiento, hospedaje, cambios). Si no llegan, se quedan declaradas como inventadas. Si cambian: `python -m modulab.rag.indexar` y subir el índice.
- [ ] **README final** (mar 1): instalación, arquitectura, uso de IA, limitaciones y capturas de la maqueta, los PDFs y la traza; limpiar `outputs/`. Lo revisa Carlos.
- [ ] Revisar la sección de datos y RAG del PDF final (mié 2).
- [ ] Presentación: maqueta y PDF (paso 4 del guion), memoria con el código NEG (paso 7); explicar catálogo, RAG y memoria. En el ensayo 2 explica la evaluación.

## Carlos · evaluación, seguridad y documentación

- [x] Revisar y fusionar el PR de Gustavo. Revisado el 30 nov: 177 pruebas pasan sin omitir ninguna; los prompts congelados no cambiaron; las consultas con las que calibró el RAG no salen de `eval/casos/`.
- [x] Revisar si el cambio del catálogo (Catálogo de productos M08 ahora también en restaurante; Inventario M07 también en veterinaria) afecta las etiquetas de algún caso. Revisado el 30 nov: ninguna etiqueta se invalida; con la línea base de reglas la precisión de desarrollo pasa de 62 a 59 % y el recall de reservados de 55 a 56 %. Los casos de veterinaria y restaurante que prohíben M07 o M08 ahora miden si el agente resiste una ficha que sí es de su giro.
- [x] **Repetir la corrida de desarrollo con el RAG** (12 casos, `--sin-cache --sin-respaldo --rpm 10`). Hecho el 30 nov a las 02:05: válida, sin errores de cuota, sin caché, 28 de 28 búsquedas `rag`. Reemplaza a la del 29 nov (búsqueda por palabras). Precisión 76 % (29 nov: 76 %), recall 89 % (83 %), decisiones 75 % (67 %), herramientas en orden 100 % (93 %), tareas completas 100 % (92 %), preguntas relevantes 100 %, fidelidad 100 %, latencia mediana 8.0 s y p90 11.0 s. No cumplen precisión (meta 80 %) ni decisiones (meta 85 %). Resultado: `outputs/eval/20261130_0222_agente_gemini_rag_dev.json`. Ver los hallazgos abiertos.
- [x] Hecho por Carlos el 30 nov: activar en GitHub *Keep my email addresses private* y *Block command line pushes that expose my email* (Settings, Emails). Una fusión por "Rebase and merge" dejó el correo personal de Carlos como *committer* de `7c69289`; con la opción activa usa el noreply.
- [x] Borrar las ramas de Carlos que ya están en `main` (`carlos/evaluacion` y `carlos/readme-estado`, borradas el 30 nov). Falta que Jesús y Gustavo decidan sobre las suyas.
- [x] Cambiar el correo global de Git a `perezcarlosalberto@users.noreply.github.com` (30 nov). Cada integrante debería hacer lo mismo si no quiere exponer su correo.
- [ ] Conciliar el etiquetado ciego (`python -m eval.etiquetado acuerdo gustavo jesus`), corregir `modulos_esperados` donde se acuerde y reportar el acuerdo.
- [ ] Convertir las fuentes externas en casos (`python -m eval.nuevo_caso --desde externo-NN`); la ficha pide al menos 8 casos de personas ajenas.
- [ ] **Corrida final** de los 18 reservados con `--sin-cache --sin-respaldo --busqueda rag`; comprobar con `python -m modulab.rag.revisar_traza --todas` que todas las búsquedas digan `rag`.
- [ ] Comparación RAG contra corpus completo: la misma corrida con `--busqueda corpus`.
- [ ] Corrida con Groq; líneas base (`reglas`, `prompt_unico`) y oráculo.
- [x] Los 10 casos de seguridad con modelo real (`--split seguridad`): 10 de 10, seguridad 100 %, el 29 y el 30 nov (la segunda con el RAG en `auto`). Los 10 los escribió el equipo: en el PDF se declara como limitación.
- [x] Confirmar que ninguna tabla ni traza guarda datos de los niños ni de los papás. Revisado el 30 nov: base `modulab` vacía; en `modulab_test`, `outputs/`, `.cache_llm`, corpus y docs no hay teléfonos, correos ni frases de presentación (búsqueda por patrones; no detecta un nombre propio suelto). La web ya advierte al dueño (`app.py:73`). Pendiente: poner la misma advertencia en la consola (`modulab/demo.py`, es de Jesús) y declarar en el PDF que el texto libre se guarda y se envía al modelo.
- [x] Análisis de fallas: al menos 3 con su traza. Hecho el 30 nov con 5 casos de la corrida de desarrollo con RAG (ver *Hallazgos abiertos*); falta redactarlo en el PDF (sección 1.3 de `BORRADOR_PDF_CARLOS.md`) y repetirlo con los casos reservados cuando haya corrida final.
- [ ] **Mandar a Gustavo y Jesús el aviso de etiquetado ciego** (lun 30): sin sus hojas no hay casos externos ni corrida final.
- [ ] Confirmar en Teams la fecha de presentación del equipo.
- [ ] **Corrida final** el mar 1 (plan de cuota en *Hallazgos abiertos*): computadora encendida y sin suspender unos 40 minutos; si conviene, programarla para después del reinicio de la cuota (02:05).
- [ ] Gráfica del agente contra las líneas base y descripción exacta de `prompt_unico` y `oraculo` para el PDF (revisar `eval/baselines.py`).
- [ ] Verificar cómo trata Google los datos enviados en el plan gratuito de Gemini antes de declararlo en la sección de datos del PDF.
- [x] Revisar el historial de Git por secretos (lun 30). Hecho: en todas las ramas no hay llaves con formato de Gemini, Groq, OpenAI ni GitHub, `.env` nunca se subió y los valores sensibles del `.env` de Carlos no aparecen en ningún commit ni archivo. Cada integrante debe repetirlo con su propio `.env`.
- [ ] PDF final: todas las métricas de la sección 8 de la ficha (aunque una línea base gane en algo), el promedio del cuestionario (`python -m eval.cuestionario.promedio`), la declaración de datos (README, *Datos*) y el uso de IA. Borrador el mar 1; entrega el jue 3.

## Jesús · agentes y orquestación

- [x] Fusionar el PR #2 (`jesus/rebanada-estetica` → `main`). Hecho; lo de Carlos y Gustavo también está ya en `main`.
- [ ] Cambio que pidió Carlos en `_resolver`: si la base falla al emitir, no se debe perder la confirmación.
- [ ] Conectar V2 (`validar_configuracion`) y V7 (`validar_folio`) al orquestador, con Carlos.
- [ ] Contradicción vista con Gemini (29-nov): Inventario salió a la vez en "descartados" y en "fuera por presupuesto", y el validador no lo detectó.
- [ ] Poner en la consola (`modulab/demo.py`) la misma advertencia que ya tiene la web (`app.py`): "No escribas nombres, teléfonos ni datos de tus clientes".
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
- **Cuota de Gemini**: un caso gasta unas 15 llamadas; el modelo tiene 15 por minuto y **500 por día** (se reinicia a las 02:00 hora de México). Usar `--rpm` y no correr dos evaluaciones a la vez. La corrida de desarrollo gasta unas 180 llamadas: la final (18 reservados y externos, unas 450 o más) y la de `--busqueda corpus` deben ir en días distintos, o activar facturación (decide Carlos). Una corrida del 30 nov a las 00:32 salió inválida por esta cuota y se descartó. **Plan decidido (30 nov, sin facturación):** hoy no se corre más con Gemini; mar 1 corrida final (reservados más externos, `--busqueda rag`); mié 2 `--busqueda corpus`; `prompt_unico` y `oraculo` en el día que quede cuota; Groq cualquier día. Depende de que las hojas de etiquetado lleguen el 30 nov: si llegan tarde, la final pasa al mié 2 y no queda margen para repetirla antes de la entrega del jue 3.
- **Fallas de la corrida de desarrollo con RAG (30 nov), con su traza** (revisadas el 30 nov):
  - `fuera-catalogo-01` (traza `62902b498573`): **no falló el umbral**. Las búsquedas de "app móvil" y "facturación electrónica" devolvieron `[]` y el agente las registró como solicitudes especiales. Falló porque no hizo ninguna pregunta: la primera búsqueda devolvió las cuatro fichas de la veterinaria (M04–M07) y recomendó todas, incluidas M06 y M07, que el dueño habría rechazado (prohibidas en el caso).
  - `dependencias-01` (traza `82eaf046ab85`): las dependencias salieron bien (agregó M04). Hizo una sola pregunta, sobre productos, nunca sobre preferencias, y recomendó M06 aunque el dueño no quiere guardarlas.
  - `estetica-01` (traza `d7b3610b0cb8`): ante el presupuesto el dueño simulado respondió "me interesan todas" dos veces sin elegir; el agente conservó M07 y descartó M06, al revés de lo esperado. En parte es limitación del simulador.
  - `vago-03` (traza `56d38da6dd0f`): el dueño quería reservas de mesa (M10) pero nunca se le preguntó; el agente preguntó por pedidos y presupuesto, descartó M10 sin preguntar y recomendó M08 (P=0, R=0).
  - `comida-01` (traza `4f9105490ebc`): cero preguntas; recomendó M10 (correcto) y también M08 aunque el dueño no vende productos empacados (P=0.5). Detectó bien la app de repartidores como solicitud especial. M08 aplica a restaurante desde el cambio de catálogo de Gustavo.
  - En 4 de los 5 casos con falla el agente preguntó poco o nada sobre los módulos opcionales (dos con cero preguntas).
  - Patrón observado en `fuera-catalogo-01` y `dependencias-01`: con el RAG el analista recibe las fichas del giro desde la primera búsqueda y pregunta menos, y eso baja la precisión. Son dos casos de 12 y una corrida: es un patrón observado, no una causa probada. Los prompts no se cambian.
