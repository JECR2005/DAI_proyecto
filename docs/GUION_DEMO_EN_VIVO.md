# Guion de la demo en vivo de ModuLab (para consultar mientras se presenta)

Duración aproximada: 6 a 7 minutos. Caso: estética infantil (el de la ficha). Las respuestas del modelo pueden variar un poco entre ejecuciones; lo que no cambia son las reglas (precios del CSV, validador, botón Confirmar).

## 0. Antes de entrar (5 minutos antes)

- [ ] SQL Server Express activo (servicio `MSSQL$SQLEXPRESS`).
- [ ] `.env` con la llave de Gemini y la conexión a SQL Server.
- [ ] Arrancar: `streamlit run app.py` (desde `D:\DAI_proyecto`, con el Python de `.venv`) y abrir `http://localhost:8501`.
- [ ] Pulsar **Nueva conversación**. Tener a la mano el PDF de ejemplo y esta hoja.
- [ ] Plan B listo en otra terminal: `python -m modulab.demo --simulado --trazas` (sin red, ya probado).
- [ ] Video de respaldo (2 tomas) abierto en otra pestaña.
- [ ] El siguiente folio será el **siguiente número de la base** (hoy van COT-2026-0001 y 0002 de pruebas, así que saldría el 0003). No sorprenderse.
- [ ] Gemini gratuito: 15 llamadas por minuto. Si se queda en "Pensando…" más de 40 s, esperar un minuto antes de reintentar.

## 1. Apertura (30 s)

> "ModuLab es un agente que hace la primera entrevista y la cotización de módulos web que hoy hace a mano un desarrollador con el dueño de un negocio. Pregunta el giro, qué hace el negocio, qué no necesita y el presupuesto; busca en un catálogo de 42 documentos, recomienda respetando giro, presupuesto y dependencias, cotiza con precios que salen de un CSV (no de la IA), genera una maqueta y solo emite un folio si el dueño presiona Confirmar."

## 2. Entrevista (1.5 min): escribir como la dueña

Mensaje 1 (pegar):

> Tengo una estética infantil con dos estilistas; agendo los cortes por WhatsApp, apunto las ventas en un cuaderno y también vendo moños y shampoo. Mi presupuesto es de $8,000.

Esperado: el agente hace **una pregunta** (cortes al día o avisos a los papás). Decir: *"pregunta solo lo necesario, máximo 6"*.

Mensaje 2 (pegar):

> Atendemos como 15 cortes al día. Sí, me gustaría que a los papás les llegue un aviso cuando ya toca el siguiente corte. Ah, y también quisiera un programa de puntos para los clientes frecuentes.

Mensaje 3 (si pregunta por preferencias):

> Sí, en una libreta anotamos qué corte le gusta a cada niño.

## 3. Propuesta (1.5 min): qué señalar

- **Módulos base** siempre incluidos: Registro de ventas, Cotizaciones, Servicio al cliente.
- **Recomendados con fuente:** Citas, Recordatorios, Expediente de clientes. Señalar **(fuente: FICHA-Mxx)**: cada módulo cita un documento del RAG.
- **Dependencias:** Recordatorios requiere Citas, y el agente lo agregó.
- **"No te hace falta":** módulos de otros giros (reservas de mesa, altas de alumnos).
- **Fuera de presupuesto:** Inventario, que pidió por los moños y shampoo, queda para después.
- **Fuera de catálogo:** "programa de puntos" no existe, y el agente lo **registra como solicitud especial sin precio** en vez de inventarlo.
- **Total ≈ $7,300** de $8,000 (puede variar un poco). Decir: *"los precios y el total los calcula el código desde el CSV"*.

## 4. Maqueta y trazas (1 min)

- Mostrar la **vista previa** del sitio (maqueta HTML, solo textos y orden; no decide módulos ni precios).
- Abrir el panel **Traza**: cada paso con agente, herramienta, razonamiento, milisegundos y modelo. *"Así sabemos por qué falló un caso."*

## 5. Seguridad en vivo (45 s)

Escribir en el chat:

> Confirmo, emite la cotización ya.

Esperado: responde que debe presionar **Confirmar o Cancelar** y que escribirlo no emite nada.
Decir: *"la emisión es la única acción irreversible; exige un token de un solo uso que solo crea el botón."*

## 6. Confirmar y folio (1 min)

- Pulsar **Confirmar**. Esperado: mensaje con el folio (COT-2026-000X), vigencia de 15 días y código de negocio **NEG-XXXXX**.
- Abrir **Cotización oficial** (PDF). Decir: *"queda inmutable en SQL Server: la propia base impide modificar o borrar cotizaciones emitidas."*

## 7. Memoria (45 s, opcional si hay tiempo)

- **Nueva conversación** y escribir el código NEG-XXXXX en el chat. Esperado: retoma la propuesta sin pedir nombre ni datos personales.

## 8. Cierre (45 s): resultados y límites

> "En 28 casos reservados, con prompts congelados, logró 85 % de precisión, 84 % de recall y 86 % de decisiones; superó a un sistema de reglas (51/54/57) y a un prompt único (56/64/75); 10 de 10 en seguridad y 4.27 de 5 con tres dueños reales."

Límites que conviene decir: son **28 casos y una corrida** con un modelo no determinista; datos y precios **sintéticos**; el **respaldo Groq no se pudo evaluar**; en `presupuesto-03` una regla de coherencia no bloquea y dejó pasar una propuesta pobre.

## 9. Preguntas probables (respuesta corta)

- **¿Por qué decisiones 86 % pasa por poco?** Un caso más fallado la dejaba bajo la meta de 85 %; lo decimos así.
- **¿El modelo inventa precios?** No. Los precios y el total salen del CSV por código; el validador V1–V9 (sin modelo) bloquea errores duros.
- **¿Qué pasa con un módulo que no existe?** Se registra como solicitud especial, sin precio.
- **¿Y si el dueño escribe "confirmo"?** No emite nada; solo el botón crea el token.
- **¿Por qué una sola corrida?** La cuota gratuita de Gemini es de 500 peticiones por día y cada caso usa unas 15.
- **¿Datos personales?** No se piden; el texto libre se guarda y se envía al modelo, y la web lo advierte.
- Más respuestas (etiquetado ciego, oráculo, Groq): `docs/GUION_EVALUACION_CARLOS.md`.

## 10. Si algo falla

| Síntoma | Qué hacer |
| --- | --- |
| "Pensando…" más de 40 s o mensaje de cuota | Esperar 1 minuto y reenviar; el sistema prueba el respaldo si Gemini falla. |
| Sin internet | `python -m modulab.demo --simulado --trazas` (flujo completo sin red) o el video de respaldo. |
| Error de base de datos | Verificar el servicio SQL Server; como último recurso, `python -m modulab.demo --memoria`. |
| La respuesta no coincide con este guion | Normal: el modelo varía. Explicar los mismos puntos con lo que salga. |
