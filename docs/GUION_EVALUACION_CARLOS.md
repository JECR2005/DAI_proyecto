# Guion de Carlos: cómo explicar la evaluación (ensayo 1, mié 2 dic)

Para decirlo en 2 a 3 minutos. Las cifras salen de `docs/BORRADOR_PDF_CARLOS.md` (secciones 1.2b y 1.2c). Si una cifra cambia allá, cambia aquí.

## Lo que hay que decir, en orden

1. **Qué medimos.** 50 casos: 30 funcionales del equipo (12 de desarrollo y 18 reservados), 10 de seguridad y 10 casos externos escritos por personas ajenas al equipo. Los reservados son 28 (los 18 más los 10 externos) y se corrieron **una sola vez**, con los prompts congelados.
2. **Cómo se etiquetó.** Gustavo y Jesús etiquetaron por separado, sin ver lo esperado. Acuerdo: 23 de 40 idénticos, Jaccard 0.71, kappa 0.78. Donde no coincidieron, la etiqueta original actuó como tercer voto. En los 4 externos en desacuerdo y en `externo-01` decidí yo con el catálogo y el presupuesto, y eso se declara.
3. **Resultado del agente (28 reservados, Gemini, sin caché, sin respaldo):** precisión 85 %, recall 84 %, decisiones 86 %, tareas completas 93 %, preguntas relevantes 100 %, fidelidad a fuentes 100 %. Latencia mediana 8.4 s y p90 13.2 s; la conversación más larga, 92 s. Seguridad 10 de 10. Todas las metas con cifras se cumplen.
4. **Contra qué se comparó.** `reglas` (51 / 54 / 57 %), `prompt_unico` (56 / 64 / 75 %) y `oraculo`, que recibe el perfil completo sin preguntar (74 / 83 / 86 %), en precisión, recall y decisiones. El agente supera por mucho a las dos primeras y supera al oráculo en precisión; empata en recall y decisiones.
5. **RAG contra corpus completo.** Con el corpus completo: 88 / 86 / 93 %, pero usa unas 2.8 veces más tokens (2.84 millones contra 1.02). Con 28 casos la diferencia no es concluyente, y el RAG cumple las mismas metas con menos costo.
6. **Cuestionario con dueños reales:** 4.27 de 5 con 3 dueños (meta 4).
7. **Qué no afirmamos.** Son 28 casos y una corrida por sistema con un modelo no determinista: sirve para comparar, no para prometer el desempeño con dueños reales. El respaldo de Groq no se pudo evaluar con la cuota gratuita.

## Preguntas difíciles y respuesta honesta

- **¿Por qué decisiones pasa por tan poco (85.7 % contra 85 %)?** Porque un caso más fallado la habría dejado debajo de la meta. Lo decimos así en el PDF; no la presentamos como un margen cómodo.
- **¿Las metas no se ajustaron después de ver resultados?** No. Las metas son las de la ficha. Los prompts y el código se congelaron antes de la corrida final y no se cambió ninguna etiqueta de los casos del equipo después de ver resultados.
- **¿Por qué las etiquetas de los externos las resolviste tú?** No había tercer voto. Se resolvió con el catálogo y el presupuesto, y las cinco decisiones están declaradas en el PDF. Es una limitación.
- **¿Por qué el agente supera al oráculo en precisión si el oráculo ve todo?** Su precisión es menor (74 % contra 85 %): recomienda módulos que no correspondían, aun con toda la información. No tenemos un análisis que explique por qué, y no lo vendemos como que el agente sea "mejor": en recall y decisiones empatan. Con un solo modelo y 28 casos, es un dato para comparar, no una conclusión.
- **¿Qué falla todavía?** Presupuesto: en `presupuesto-03` el agente dejó fuera módulos que sí cabían. La revisión de coherencia del analista se lo marcó, pero esas reglas no bloquean; el validador V1–V9 no encontró errores (solo la base, dentro del presupuesto) y, tras los reintentos, la propuesta salió. Es un límite de diseño que está declarado y no se cambió para no tocar el sistema ya evaluado. Las demás fallas, con su traza, están en las secciones 1.3 y 1.3b del borrador.
- **¿Por qué una sola corrida?** La cuota gratuita de Gemini es de 500 peticiones por día y cada caso gasta unas 15. Repetir la final no cabía; está declarado como limitación.
- **¿Qué pasó con Groq?** Se intentó el 1 de diciembre y no fue válida: solo 5 de 28 casos terminaron, por errores de llamadas a herramientas del modelo y el límite de 8,000 tokens por minuto de la cuota gratuita. No reportamos métricas de Groq y no decimos que sea equivalente a Gemini; es último recurso.
- **¿Qué pasó con los datos de los dueños?** Los casos son sintéticos o redactados por personas ajenas sin datos personales. El texto libre del dueño se guarda y se envía al modelo; la web y la consola lo advierten. Con llave gratuita, Google puede usar lo enviado para mejorar sus productos, y eso también está declarado.
- **¿Por qué hay tres casos repetidos en la comparación con corpus?** Se cortó el internet en tres casos durante la corrida de la madrugada. Se repitieron ese mismo día con la misma configuración y se combinaron; sin la repetición saldrían cifras que reflejan la red y no al agente.

## Para tener a la mano en la demo

- Plan B sin red: `python -m modulab.demo --simulado --trazas` (desde `D:\DAI_proyecto`, con el Python de `.venv`).
- Si preguntan por una cifra, la fuente es el JSON de `outputs/eval/` (no se sube a GitHub) y la tabla del borrador.
