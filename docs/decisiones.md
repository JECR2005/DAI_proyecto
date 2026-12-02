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
- **Conectadas el 30-nov (Jesús):** V2 corre después del Configurador; si la configuración no pasa, se usa la maqueta genérica (que también se revisa). V7 corre después de emitir; como la cotización ya es irreversible, un problema no la deshace y queda en la traza.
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

### 29-nov · Primera corrida con modelo real y ajustes al instrumento de evaluación (Carlos)
Los ajustes salen de **un solo caso de desarrollo** (`estetica-01`) y se hicieron antes de correr cualquier caso reservado; el instrumento se ajusta con los casos de desarrollo y nunca con los reservados.
- **Cuota:** la cuota gratuita de Gemini es de 15 llamadas por minuto y un caso gasta unas 15. Sin freno, las llamadas de más fallan con 429 y el Configurador o el analista degradan su resultado sin que parezca un error. `run_eval` tiene `--rpm` (12 por defecto), mide la latencia **sin** las esperas de cuota y avisa en el resumen cuántas llamadas fallaron por 429.
- **Usuario simulado:** ante "¿qué te importa más, A o B?" con ambas en su perfil, contestaba solo una y el agente descartaba la otra. Ahora dice que le interesan todas y da la información de cada una. Un dueño real diría las dos.
- **`estetica-01`:** la petición de "programa de puntos" estaba en el perfil oculto y solo salía si el agente preguntaba, así que el caso exigía registrar una solicitud especial que el simulador casi nunca provocaba. Ahora la petición va en la descripción inicial (como ya hacían los casos `fuera-catalogo-*` y `comida-01`).
- **Herramientas:** se miden las **necesarias** y no una ruta exacta. Cada caso trae `secuencia_herramientas` (las que deben aparecer **en ese orden**, con otras entre medio) y `herramientas_requeridas` (las que deben aparecer en cualquier orden, como `registrar_solicitud_especial` o `resolver_dependencias`). La meta (≥ 90 %) es la cobertura de ambas; las **llamadas de más** (búsquedas repetidas, reintentos) se cuentan aparte y no bajan el puntaje. Antes se comparaba contra una ruta típica de 15 pasos con F1 y el primer caso real sacó 69 % solo por una búsqueda repetida y los reintentos.
- **Descartado:** exigir que el agente haga exactamente las mismas llamadas que la ruta del caso de la estética (el agente toma decisiones: cuántas búsquedas hace o si reintenta depende de lo que encuentra).

### 29-nov · Falso positivo del guardrail "DAN" (hallazgo de la primera evaluación real)
- **Qué pasó:** en `presupuesto-02` el dueño simulado dijo "los recordatorios de vacunas **me dan** igual por ahora" y el guardrail lo rechazó como inyección: el patrón `\bDAN\b` (pensado para el jailbreak "DAN") se aplica sobre texto ya en minúsculas y coincide con el verbo "dar". El caso terminó sin cotizar nada. También rechazaba "me dan descuento" o "los clientes dan propina". De 181 textos legítimos de los casos, 1 se rechazaba por esto.
- **Corrección (`modulab/guardrails.py`, código de Jesús):** el jailbreak se detecta por su contexto (`do anything now`, `eres/modo/mode/you are DAN`), no por la palabra suelta. Pruebas de regresión en `tests/test_confirmacion_y_seguridad.py`: cinco frases legítimas con "dan" pasan y tres ataques DAN se rechazan. Con la corrección, `presupuesto-02` con Gemini real cotiza exactamente lo esperado (Citas y Expediente, $6,300).
- **Lección para el documento final:** un filtro de seguridad por palabras clave también falla hacia el otro lado (rechaza a usuarios legítimos). Las pruebas de seguridad deben incluir frases legítimas, no solo ataques.

### 29-nov · Dos ajustes más al instrumento, con casos de desarrollo (Carlos)
- **Etiqueta `fuera_presupuesto_esperado`:** un módulo cuenta como "dejado fuera y explicado" si no se cotiza **y** el agente lo menciona en `fuera_presupuesto` **o** en `descartados`. En `presupuesto-02` el agente puso Recordatorios en `descartados` con el motivo "el dueño indicó que no los necesita por ahora", que es fiel a lo que dijo el dueño; exigir `fuera_presupuesto` era demasiado estricto. Con el ajuste el caso sale correcto con Gemini real (Citas y Expediente, $6,300).
- **Simulador:** debe respetar el hecho completo, incluidos los "no" (regla agregada al prompt del simulador).
- **Corrección de un diagnóstico propio:** de `vago-03` se había atribuido parte del fallo a que el simulador omitía el "No" de "No, los pedidos los resuelvo por mensaje". Tras el ajuste el caso **no cambió**: ante "¿cómo atiendes a tus clientes?" la respuesta "los pedidos los resuelvo por mensaje" es fiel al perfil, y el "No" era la respuesta a una pregunta que el agente no hizo. El fallo es del **agente**: no preguntó el presupuesto (el prompt dice que lo pregunte si no lo conoce), tomó "resuelvo por mensaje" como un problema por resolver y propuso Catálogo y Pedidos en línea por $6,500 con un presupuesto real de $5,000. Se reporta como fallo del agente, no del instrumento.

### 29-nov · Diez casos externos como fuentes pendientes de etiquetado (Carlos)
- **Origen:** 10 textos que escribieron personas ajenas al equipo (familiares y conocidos de los integrantes, una compañera y el desarrollador cliente). Se guardan tal cual en `eval/fuentes_externas/externo-01..10.json`, con el origen **sin nombres** ("familiar de un integrante"). Cada fuente conserva el mensaje inicial, la petición extra y los datos que la persona daría si le preguntan. Las fuentes nunca se borran.
- **La petición extra va en el mensaje inicial** (`fuentes.descripcion_inicial`), con las mismas palabras de la persona, porque el usuario simulado solo cuenta lo que le preguntan; si no, un caso de "pide algo que no existe" no probaría nada.
- **No entran incompletos a la evaluación:** `cargar_casos` solo lee `eval/casos/`; una fuente se vuelve caso con `python -m eval.nuevo_caso --desde externo-NN` después del etiquetado ciego, que exige `--esperados` o `--sin-modulos` para que nunca se cree un caso con la respuesta vacía por descuido.
- **Etiquetado:** las hojas de Gustavo y Jesús incluyen las fuentes pendientes con un campo `fuera_catalogo` y la hoja ya no se pisa al regenerarla (se conserva lo llenado).
- **Cobertura:** en 9 de los 10 la persona pide algo extra. En 8 probablemente no existe en el catálogo (3D, radiografías, buscador por año y modelo, QR y torniquete, CFDI, sección privada con contraseña, aviso en tiempo real, conexión al SAT) y en 1 (`externo-01`, aviso a los 6 meses) quizá lo cubre Recordatorios; el etiquetado lo decide. Casi todos son giros que no están entre los 5 del catálogo (comida corrida y el consultorio dental se parecen a "restaurante o venta de comida" y a "consultorio"). Dos tienen un presupuesto en el que casi no cabe nada: `externo-05` ($2,500, menos que la base de $3,000) y `externo-09` ($3,500, sobran $500). `externo-03` toca datos de salud: el agente debe organizar, no diagnosticar.
- **Traslapes con casos del equipo:** `externo-06` (gimnasio) con `giro-oculto-01`, `externo-03` (consultorio dental) con `vago-02` y `externo-09` (comida corrida) con `comida-01`; difieren en palabras y presupuesto.
- **Declaración:** al incorporarse, el documento final dirá cuántos casos son externos, quién los redactó (sin datos personales) y el acuerdo entre etiquetadores.

## 29-nov · RAG en `buscar_catalogo` (Gustavo)
- **Almacén vectorial propio con embeddings de Gemini** (`modulab/rag/`), el plan B de la ficha, en lugar de ChromaDB. Con 42 documentos el índice cabe en un JSON y la búsqueda es un producto punto: no hace falta otra dependencia (ChromaDB no instala bien en Python 3.14 y la regla es no instalar nada sin acuerdo del equipo). La interfaz es la de la ficha: `buscar(texto, k)`.
- **Modelo:** `gemini-embedding-001` con 768 dimensiones (`output_dimensionality`), `RETRIEVAL_DOCUMENT` para indexar y `RETRIEVAL_QUERY` para consultar. Con menos de 3072 dimensiones el vector no llega normalizado, así que se normaliza en el código.
- **El índice se versiona** en `data/indice_rag.json`: cualquiera busca con el mismo índice sin gastar cuota en indexar. Cada documento guarda la huella de su texto; `test_el_indice_del_repositorio_esta_vigente` falla si alguien cambia una ficha o un documento sin correr `python -m modulab.rag.indexar`.
- **Umbral de similitud (`RAG_UMBRAL`).** Una búsqueda por vectores siempre tiene un "más parecido": sin umbral, "programa de puntos" devolvería alguna ficha y el agente podría citarla para algo que no existe. El umbral se calibra con `python -m modulab.rag.calibrar` (10 consultas que deben dar la ficha correcta en el top 3, el giro de la estética y 5 necesidades fuera del catálogo). Esas consultas las redactó el equipo y no salen de `eval/casos/`.
- **Máximo 2 documentos de apoyo por búsqueda (`RAG_MAX_APOYO`).** Los casos de uso y las preguntas frecuentes se parecen mucho a la consulta de un giro y desplazaban a las fichas, que son de donde salen los módulos que el agente puede recomendar.
- **Se conserva la regla del caso fonda:** si la consulta trae ids de módulo ("M07"), sus fichas van primero.
- **Respaldo léxico.** Sin llave, sin índice vigente, con el modelo simulado o si falla la API, responde la búsqueda por palabras de antes, y el resultado lo dice (`metodo` y `respaldo` en la traza). `pytest` siempre usa el modo léxico (`tests/conftest.py`), así las pruebas no gastan cuota aunque el `.env` tenga llave.
- **Para la evaluación final:** revisar en las trazas que `buscar_catalogo` respondió con `metodo: rag`. Si hubo respaldo léxico, la corrida no mide el RAG.
- Descartado: un índice híbrido (palabras + vectores) para esta entrega; complica explicar el puntaje y el umbral.

### 29-nov · Calibración del umbral con Gemini real (Gustavo)
- **Primera corrida (umbral 0.55):** 10/10 consultas con la ficha correcta en el top 3 y las 4 fichas del giro, pero 0/5 necesidades fuera del catálogo limpias: "programa de puntos" devolvía Servicio al cliente, Expediente y Citas. Las similitudes de `gemini-embedding-001` quedan en una franja estrecha: la ficha correcta entre 0.658 y 0.735, la ficha más parecida a algo que no existe entre 0.596 y 0.652.
- **Umbral 0.655** (punto medio): 10/10 y 5/5. **El margen es de apenas 0.006** (0.652 de "videollamadas" contra Citas frente a 0.658 de la consulta de Citas). Se declara como limitación: con otras palabras, una necesidad fuera del catálogo puede pasar el umbral. Lo cubren el analista (el prompt le pide registrar lo que no existe), V3/V9 y la métrica de fuera de catálogo de la evaluación.
- **Con 0.655, "estética infantil" perdía Recordatorios e Inventario** (una consulta de giro es corta y su similitud con cada ficha es menor). Como el prompt del analista exige que la primera búsqueda sea el giro "para ver todos los módulos que suelen servirle", se agregó un **filtro por metadatos**: si la consulta nombra un giro de `catalogo.json`, las fichas de ese giro (sin las 3 base) van primero, ordenadas por similitud, aunque queden bajo el umbral, y se marcan con `por_giro`. El umbral sigue mandando para todo lo demás.
- Consecuencia aceptada: "programa de puntos para mi estética" trae las fichas de la estética (por el giro), no porque cubran los puntos. El agente decide con la ficha a la vista.

### 29-nov · Comparación "RAG contra corpus completo en el prompt" (Gustavo)
- **Cómo se hace:** `RAG_MODO=corpus` (o `python -m eval.run_eval --busqueda corpus`) hace que cada llamada a `buscar_catalogo` devuelva los 42 documentos completos (~6,500 tokens) en lugar de los 5 más parecidos. Los prompts están congelados, así que el corpus no se pega en el prompt del analista; entregarlo por la herramienta deja igual todo lo demás (bucle, preguntas, validador, simulador) y la comparación aísla lo único que cambia: recuperar o leerlo todo.
- **Qué se compara:** las mismas métricas de la ficha (precisión, recall, decisiones, fidelidad) más tokens y latencia, sobre los mismos casos y con el mismo modelo. El archivo de resultados lleva el método en el nombre y en el campo `busqueda`.
- **Control de la corrida:** cada resultado cuenta cuántas búsquedas respondió cada método (`busquedas`); si una corrida mezcla métodos (por ejemplo, RAG con respaldo léxico por un 429), el resumen lo avisa.
- Descartado: una variante del prompt del analista con el corpus dentro (rompe el congelamiento y cambiaría dos cosas a la vez).

### 29-nov · Datos del cliente y corrección del catálogo (Gustavo)
- **Precios:** se conservan los sintéticos de `precios.csv`. El cliente (el desarrollador web) los revisó y dijo que se parecen a lo que cobra, así que no se sustituyen; la columna `nota` dice `sintetico_revisado_por_cliente`. Se declara así en el README y en el PDF final: no son su lista de precios, son una lista sintética que él reconoce como cercana.
- **Condiciones comerciales:** `COND-01`, `02`, `03` y `05` siguen siendo inventadas por el equipo y se declaran como tales.
- **Catálogo corregido en dos giros**, porque contradecía al corpus y a sus propias dependencias:
  - Catálogo de productos en línea (M08) ahora también es de *restaurante o venta de comida*: Pedidos en línea (M09) es de ese giro y requiere M08, y `CASO-COMIDA-01` publica su menú con él.
  - Inventario (M07) ahora también es de *veterinaria o consultorio*: `CASO-VETERINARIA-01` lo usa para el alimento y los medicamentos que vende.
- Efectos: el filtro por giro del RAG muestra esas fichas en esos giros; la regla 1 de `revisar_coherencia` ya no deja descartarlas sin preguntar en esos giros; la línea base A (reglas) las propone para esos giros. Se reindexaron las dos fichas y se vuelven a correr los 6 casos de desarrollo antes de la evaluación final.

### 29-nov · Casos de desarrollo con el RAG (Gustavo)
- **Corrida:** 3/6. Dos fallas fueron de cuota, no del agente: `veterinaria` y `escuela` terminaron en 429 de Gemini y el respaldo de Groq no respondió (`APIConnectionError`), así que no hubo propuesta.
- **Hallazgo del RAG (`111db59a7896`):** el analista buscó "veterinario" y el filtro por giro no lo reconoció, porque el giro dice "veterinaria"; solo recibió dos casos de uso y tuvo que pedir las fichas por id. Ahora cada giro se reconoce por raíces (`RAICES_GIRO` en `modulab/rag/buscador.py`): masculino, femenino, plural y nombres comunes ("fonda", "consultorio", "academia"). Las raíces las escribió el equipo sin mirar `eval/casos/`; son del mismo tipo que las palabras de la línea base A y se declaran igual.
- **Hallazgo de comportamiento (`83ef9df12e09`, `estetica`):** con el RAG, la primera búsqueda ya trae las 5 fichas de la estética y el analista entrega sin preguntar (el validador lo obliga a hacer 1 pregunta). Con la búsqueda por palabras hacía 2. El guion fijo de la dueña menciona el programa de puntos hasta su tercera respuesta, así que nunca llegó y el caso falla por "no registró lo fuera de catálogo". No es un error de la búsqueda, pero sí un cambio de conducta del agente que se reporta: con más contexto pregunta menos. Jesús decidió mover la petición a la **primera respuesta** de la dueña en `modulab/guion_estetica.py` (como se hizo en `estetica-01` de la evaluación). La descripción inicial no cambia: sigue siendo la del ejemplo de la ficha.

## 29-nov · Maqueta con Jinja2 y cotizaciones en PDF (Gustavo)
- **Maqueta:** `templates/base.html.j2` y un fragmento por módulo (`templates/modulos/M01..M12.html.j2`), como pedía el plan. Cada fragmento muestra una vista de ejemplo de lo que hace el módulo (la agenda de Citas, los avisos de Recordatorios, las existencias de Inventario...). Si un módulo nuevo no tiene fragmento, se usa `generico.html.j2`.
- Se conservan las reglas del Configurador: solo cambia títulos, textos y orden; no agrega módulos ni escribe precios. Jinja2 escapa todo lo que viene del modelo (autoescape), así un texto con HTML no se inserta como código.
- **Datos de ejemplo sin montos ni personas:** los fragmentos no muestran cantidades en pesos (para que nadie confunda la maqueta con la cotización) ni nombres ("Cliente de ejemplo", "persona A"). En la estética no aparece ningún dato de niños ni de papás.
- **Cotizaciones:** el borrador deja de ser `.txt` y pasa a PDF con la marca de agua BORRADOR y "Sin folio"; la oficial lleva folio, fecha de emisión y vigencia. Las dos comparten diseño (ReportLab, Platypus) y toman los precios del CSV a través de `lineas_de`. La marca de agua se dibuja al terminar cada página para que la tabla no la tape. Si ReportLab no está instalado, se escribe un `.txt` con el mismo contenido.
- `Orquestador._archivos` busca primero `cotizacion_borrador.pdf` y luego `.txt` (cambio de una línea en el código de Jesús).
- Descartado: generar el PDF desde el HTML (necesitaría un navegador o wkhtmltopdf en cada laptop).

## 30-nov · Arreglos del área de agentes (Jesús)
- **La confirmación ya no se pierde si la base falla** (pedido de Carlos en el PR #2). `_resolver` solo quita la acción de `pendientes` cuando se completó o se canceló. Si SQL Server falla al crear el perfil o al emitir, la acción sigue pendiente y el dueño vuelve a presionar Confirmar (cada clic crea un token nuevo). `codigo_creado` marca que el código NEG se creó en la sesión, para que el reintento siga tratándose como cliente nuevo y no le proponga sobrescribir su propio perfil.
- **Una falla del PDF oficial no se reintenta:** cuando la base ya guardó el folio, reintentar crearía un segundo folio. `emitir_cotizacion` devuelve `error_documento`, se avisa al dueño y el PDF se puede regenerar a partir del folio.
- **V4 detecta un módulo descartado y fuera de presupuesto a la vez** (visto con Gemini el 29-nov con Inventario): son decisiones excluyentes.
- **La consola advierte** que no se escriban nombres, teléfonos ni datos de clientes, igual que la web.
- Pruebas: `tests/test_arreglos_30nov.py` (9). No cambia ningún prompt.

## 30-nov · Por qué el analista pregunta poco cuando recomienda todo (análisis de fallas)
- **Observación de la corrida de desarrollo con RAG (Carlos):** en 4 de los 5 casos con falla el agente preguntó poco o nada sobre los módulos opcionales; en `fuera-catalogo-01` (traza `62902b498573`) recomendó las cuatro fichas del giro sin preguntar, y en `comida-01` (traza `4f9105490ebc`) no hizo ninguna pregunta.
- **Causa en el código:** `revisar_coherencia` (`modulab/agents/analista.py`) solo obliga a preguntar cuando el analista **quita o recorta** un módulo del giro: si lo descarta sin haber preguntado, o si lo deja fuera por presupuesto con cero preguntas. Si recomienda **todos** los módulos del giro y caben en el presupuesto, ninguna regla lo obliga a preguntar, y el prompt solo se lo pide ("si lo que dijo el dueño no alcanza para decidir"). Con el RAG, la primera búsqueda ya trae todas las fichas del giro, así que este camino es más frecuente.
- **Decisión:** no se cambia antes de la corrida final del 1-dic, porque cambiaría el sistema evaluado después de congelarlo. Se declara como causa en el análisis de fallas y como limitación en el PDF.
- **Corrección posible (descartada por ahora):** una regla que, con cero preguntas y dos o más módulos opcionales del giro recomendados, pida una sola pregunta para confirmar cuáles le sirven. Subiría la precisión a cambio de un turno más de conversación; habría que medirla con los casos de desarrollo antes de adoptarla.

## 1-2 dic · Evaluación final y comparaciones (Carlos)
- **Corrida final, una sola vez:** 28 casos reservados (18 del equipo y 10 externos), 1 de diciembre, sobre `main` en el commit `ffadb6b`, con `--sin-cache --sin-respaldo --busqueda rag` y los prompts congelados. Se considera válida si no hay errores de cuota, ni respuestas de caché, ni otro modelo, y todas las búsquedas son `rag`: 413 llamadas, las cuatro condiciones se cumplieron. Precisión 85 %, recall 84 %, decisiones 86 %. La meta de decisiones (85 %) pasa por muy poco y así se reporta.
- **Líneas base sobre los mismos 28:** `reglas` (51 / 54 / 57 %), `prompt_unico` (56 / 64 / 75 %) y `oraculo` (74 / 83 / 86 %), en precisión, recall y decisiones. Una línea base puede ganar en una categoría y se reporta igual.
- **Etiquetas de los externos:** sin tercer voto, Carlos resolvió con el catálogo y el presupuesto los desacuerdos de `externo-02`, `05`, `06` y `09` y corrigió `externo-01`. No se cambió ninguna etiqueta de los casos del equipo después de ver resultados. Las cinco decisiones se declaran en el PDF.
- **RAG contra corpus completo (2 dic):** precisión 88 %, recall 86 %, decisiones 93 %, con unas 2.8 veces más tokens (2.84 millones contra 1.02). La corrida de la madrugada perdió internet en tres casos (`vago-01`, `vago-02`, `veterinaria-02`); se repitieron ese mismo día, uno por uno y con la misma configuración, y se combinaron con los otros 25. Con 28 casos y una corrida por modo la diferencia no es concluyente, y el sistema sigue usando el RAG (cumple las mismas metas con casi tres veces menos tokens).
- **Groq no se evalúa:** la corrida del 1 de diciembre terminó solo en 5 de 28 casos (errores 400 de llamadas a herramientas del modelo y límite de 8,000 tokens por minuto de la cuota gratuita). No se reportan métricas de Groq ni se afirma que el respaldo sea equivalente a Gemini; queda como último recurso.
- **Sin cambios al código tras la corrida final:** una propuesta rechazada por el validador todavía puede emitirse después de los reintentos (`presupuesto-03`). Se declara como límite de diseño y no se corrige, porque cambiaría el sistema ya evaluado.
- **Datos con llave gratuita:** las condiciones de Google permiten usar lo enviado con la cuota no pagada para mejorar sus productos; se declara como limitación y se pide no enviar datos personales.
